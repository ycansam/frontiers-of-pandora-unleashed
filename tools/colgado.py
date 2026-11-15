"""Registrador externo de cuelgues de carga (solo lectura/consulta; no lanza ni cierra el juego).
Uso: python -I tools\\colgado.py {faltan|ahora|vigilar} [-h]
Solo biblioteca estandar; OpenProcess/OpenThread con permisos de consulta y lectura."""
import argparse, bisect, csv, ctypes, ctypes.wintypes as w, io, json, os, re, struct, subprocess, sys, time
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from creationkit import config as _config  # noqa: E402

CFG = _config.load()
GAME, WORK = CFG.game, CFG.work
LOG = GAME / "modloader_log.txt"
FUNCS = _config.ROOT / "runtime" / "funciones.json"
SYS32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
nt = ctypes.WinDLL("ntdll")
k32.OpenProcess.restype = w.HANDLE
k32.OpenThread.restype = w.HANDLE
k32.CreateToolhelp32Snapshot.restype = w.HANDLE
k32.CloseHandle.argtypes = [w.HANDLE]
k32.VirtualQueryEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
k32.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.GetThreadContext.argtypes = [w.HANDLE, ctypes.c_void_p]
k32.GetThreadDescription.argtypes = [w.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
k32.LocalFree.argtypes = [ctypes.c_void_p]
k32.SuspendThread.argtypes = [w.HANDLE]
k32.ResumeThread.argtypes = [w.HANDLE]
k32.Module32FirstW.argtypes = k32.Module32NextW.argtypes = [w.HANDLE, ctypes.c_void_p]
k32.Thread32First.argtypes = k32.Thread32Next.argtypes = [w.HANDLE, ctypes.c_void_p]
k32.GetThreadTimes.argtypes = [w.HANDLE] + [ctypes.c_void_p] * 4
nt.NtQueryInformationThread.argtypes = [w.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]


class MBI(ctypes.Structure):
    _fields_ = [("Base", ctypes.c_void_p), ("AllocBase", ctypes.c_void_p), ("AllocProt", w.DWORD), ("pad", w.DWORD),
                ("Size", ctypes.c_size_t), ("State", w.DWORD), ("Protect", w.DWORD), ("Type", w.DWORD), ("pad2", w.DWORD)]


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", w.DWORD), ("th32ModuleID", w.DWORD), ("th32ProcessID", w.DWORD), ("GlblcntUsage", w.DWORD),
                ("ProccntUsage", w.DWORD), ("modBaseAddr", ctypes.c_void_p), ("modBaseSize", w.DWORD),
                ("hModule", w.HANDLE), ("szModule", w.WCHAR * 256), ("szExePath", w.WCHAR * 260)]


class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ThreadID", w.DWORD), ("th32OwnerProcessID", w.DWORD),
                ("tpBasePri", w.LONG), ("tpDeltaPri", w.LONG), ("dwFlags", w.DWORD)]


# ---------- utilidades de sistema ----------
def find_pid(proc):
    r = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {proc}", "/FO", "CSV", "/NH"], capture_output=True, text=True)
    for row in csv.reader(io.StringIO(r.stdout)):
        if len(row) > 1 and row[0].lower() == proc.lower():
            return int(row[1])
    return None


def snapshot_items(flags, pid, struct_cls, first, nxt):
    snap = k32.CreateToolhelp32Snapshot(flags, pid)
    out = []
    if not snap or snap == w.HANDLE(-1).value:
        return out
    e = struct_cls()
    e.dwSize = ctypes.sizeof(e)
    ok = first(snap, ctypes.byref(e))
    while ok:
        out.append(struct_cls.from_buffer_copy(e))
        ok = nxt(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    return out


def list_modules(pid):
    mods = snapshot_items(0x18, pid, MODULEENTRY32W, k32.Module32FirstW, k32.Module32NextW)
    return sorted(((m.szModule, m.modBaseAddr or 0, m.modBaseSize, m.szExePath) for m in mods), key=lambda x: x[1])


def list_threads(pid):
    ts = snapshot_items(0x4, 0, THREADENTRY32, k32.Thread32First, k32.Thread32Next)
    return [t.th32ThreadID for t in ts if t.th32OwnerProcessID == pid]


def thread_states(pid):
    cmd = f"(Get-Process -Id {pid}).Threads | Select Id,ThreadState,WaitReason | ConvertTo-Csv -NoTypeInformation"
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True)
    out = {}
    for row in csv.DictReader(io.StringIO(r.stdout)):
        out[int(row["Id"])] = (row["ThreadState"], row["WaitReason"])
    return out


# ---------- memoria ----------
def read_mem(h, addr, size):
    buf = ctypes.create_string_buffer(size)
    n = ctypes.c_size_t()
    k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(n))
    return buf.raw[:n.value]


def region_end(h, addr):
    m = MBI()
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m)):
        return addr
    if m.State != 0x1000 or (m.Protect & 0x101):
        return addr
    return (m.Base or 0) + m.Size


def read_stack(h, rsp, limit=0x4000):
    size = min(limit, region_end(h, rsp) - rsp)
    return read_mem(h, rsp, size) if size > 0 else b""


# ---------- PE: exports ----------
def _sections(d, opt, osz, nsec):
    secs = []
    for i in range(nsec):
        vs, va, _, raw = struct.unpack_from("<IIII", d, opt + osz + i * 40 + 8)
        secs.append((va, max(vs, 1), raw))
    return secs


def _rva_to_off(secs, rva):
    for va, vs, raw in secs:
        if va <= rva < va + vs:
            return rva - va + raw
    return None


def parse_exports(path):
    """Analizador PE minimo: lista ordenada (rva, nombre) de exports con nombre."""
    try:
        d = Path(path).read_bytes()
        pe = struct.unpack_from("<I", d, 0x3C)[0]
        nsec, osz = struct.unpack_from("<H", d, pe + 6)[0], struct.unpack_from("<H", d, pe + 20)[0]
        opt = pe + 24
        ddir = opt + (0x70 if struct.unpack_from("<H", d, opt)[0] == 0x20B else 0x60)
        erva, esz = struct.unpack_from("<II", d, ddir)
        if not erva:
            return []
        secs = _sections(d, opt, osz, nsec)
        eo = _rva_to_off(secs, erva)
        nnames, afun, anam, aord = struct.unpack_from("<IIII", d, eo + 24)
        fo, no, oo = (_rva_to_off(secs, x) for x in (afun, anam, aord))
        out = []
        for i in range(nnames):
            nrva = struct.unpack_from("<I", d, no + i * 4)[0]
            frva = struct.unpack_from("<I", d, fo + struct.unpack_from("<H", d, oo + i * 2)[0] * 4)[0]
            if erva <= frva < erva + esz:
                continue  # reenvio
            so = _rva_to_off(secs, nrva)
            out.append((frva, d[so:d.index(b"\0", so)].decode("ascii", "replace")))
        return sorted(out)
    except Exception:
        return []


# ---------- modulos y nombres ----------
class Modules:
    def __init__(self, mods, main_name):
        self.mods, self.main = mods, main_name.lower()
        self.bases = [m[1] for m in mods]
        self.exports = {}
        self.funcs = self._load_funcs()

    @staticmethod
    def _load_funcs():
        try:
            data = json.loads(FUNCS.read_text(encoding="utf-8"))["funciones"]
            return sorted((int(f["rva"], 16), f["nombre"]) for f in data)
        except Exception:
            return []

    def find(self, addr):
        i = bisect.bisect_right(self.bases, addr) - 1
        if i >= 0 and addr < self.mods[i][1] + self.mods[i][2]:
            return self.mods[i]
        return None

    def main_base(self):
        return next((m[1] for m in self.mods if m[0].lower() == self.main), 0)

    def func_name(self, rva):
        return next((n for r, n in self.funcs if r <= rva < r + 0x400), None)

    def export_name(self, path, rva):
        key = path.lower()
        if key not in self.exports:
            exps = parse_exports(path)
            self.exports[key] = (exps, [e[0] for e in exps])
        exps, rvas = self.exports[key]
        i = bisect.bisect_right(rvas, rva) - 1
        if i < 0:
            return None
        i = bisect.bisect_left(rvas, rvas[i])  # alias con mismo RVA (Nt/Zw): el primero
        return f"{exps[i][1]}+0x{rva - exps[i][0]:x}"

    def is_main(self, addr):
        m = self.find(addr)
        return bool(m) and m[0].lower() == self.main

    def describe(self, addr):
        m = self.find(addr)
        if not m:
            return f"0x{addr:x}"
        name, base, _, path = m
        rva = addr - base
        if name.lower() == self.main:
            fn = self.func_name(rva)
            return f"{Path(name).stem}+0x{rva:x}" + (f" ({fn})" if fn else "")
        if Path(path).parent.exists() and Path(path).parent.samefile(SYS32):
            ex = self.export_name(path, rva)
            if ex:
                return f"{name}!{ex}"
        return f"{name}+0x{rva:x}"


# ---------- hilos ----------
def thread_name(th):
    p = ctypes.c_void_p()
    try:
        if k32.GetThreadDescription(th, ctypes.byref(p)) >= 0 and p.value:
            s = ctypes.wstring_at(p.value)
            k32.LocalFree(p)
            return s
    except Exception:
        pass
    return ""


def cpu_ms(th):
    ft = [w.FILETIME() for _ in range(4)]
    if not k32.GetThreadTimes(th, *[ctypes.byref(f) for f in ft]):
        return 0
    val = lambda f: (f.dwHighDateTime << 32) | f.dwLowDateTime
    return (val(ft[2]) + val(ft[3])) // 10000


def start_address(th):
    out = ctypes.c_void_p()
    nt.NtQueryInformationThread(th, 9, ctypes.byref(out), ctypes.sizeof(out), None)
    return out.value or 0


def get_context(th):
    raw = ctypes.create_string_buffer(1232 + 16)
    addr = (ctypes.addressof(raw) + 15) & ~15
    ctypes.c_uint32.from_address(addr + 0x30).value = 0x10000B
    if not k32.GetThreadContext(th, ctypes.c_void_p(addr)):
        return None
    return ctypes.c_uint64.from_address(addr + 0x98).value, ctypes.c_uint64.from_address(addr + 0xF8).value


def sample_all(handles, n, interval, suspend):
    """Rondas: cada ronda toma una muestra de todos los hilos; el intervalo va entre rondas."""
    samples = {t: [] for t in handles}
    for _ in range(n):
        for tid, th in handles.items():
            if suspend:
                k32.SuspendThread(th)
            c = get_context(th)
            if suspend:
                k32.ResumeThread(th)
            if c:
                samples[tid].append(c)
        time.sleep(interval)
    return samples


# ---------- pila ----------
def is_call_before(h, addr):
    b = read_mem(h, addr - 8, 8)
    if len(b) < 8:
        return False
    if b[3] == 0xE8:
        return True
    return any(b[8 - k] == 0xFF and ((b[9 - k] >> 3) & 7) == 2 for k in (2, 3, 6, 7))  # incluye prefijo 41


def find_frames(h, stack, mods, limit=40):
    frames = []
    for i in range(0, len(stack) - 7, 8):
        q = struct.unpack_from("<Q", stack, i)[0]
        if 0x10000 <= q <= 0x7FFFFFFFFFFF and mods.find(q) and is_call_before(h, q):
            frames.append(q)
            if len(frames) >= limit:
                break
    return frames


PATH_RE = re.compile(rb"[\x20-\x7e]{8,260}")


def stack_paths(h, stack):
    found = []
    for i in range(0, len(stack) - 7, 8):
        q = struct.unpack_from("<Q", stack, i)[0]
        if not 0x10000 <= q <= 0x7FFFFFFFFFFF:
            continue
        m = PATH_RE.match(read_mem(h, q, 264))
        if m:
            s = m.group(0).decode("ascii")
            if ("/" in s or "\\" in s) and "." in s and s not in found:
                found.append(s)
    return found


# ---------- captura ----------
def open_threads(tids, suspend):
    access = 0x0008 | 0x0040 | 0x0800 | (0x0002 if suspend else 0)
    return {t: h for t in tids if (h := k32.OpenThread(access, False, t))}


def analyse_thread(tid, th, samples, cpu0, hproc, mods, states):
    st, wr = states.get(tid, ("?", "?"))
    info = {"tid": tid, "estado": st, "espera": wr, "name": "", "inicio": "?", "cpu": 0, "kind": "?",
            "frames": [], "paths": [], "rips": None, "afop": False}
    if not th:
        info["name"] = f"(OpenThread fallo)"
        return info
    info["name"] = thread_name(th)
    sa = start_address(th)
    info["inicio"] = mods.describe(sa) if sa else "?"
    info["cpu"] = cpu_ms(th) - cpu0
    if samples:
        blocked = len(set(samples)) == 1
        info["kind"] = "bloqueado" if blocked else "activo"
        stack = read_stack(hproc, samples[-1][0])
        fr = [samples[-1][1]] + find_frames(hproc, stack, mods)  # RIP actual como primer marco
        info["frames"] = [mods.describe(a) for a in fr]
        info["afop"] = any(mods.is_main(a) for a in fr)
        if blocked:
            info["paths"] = stack_paths(hproc, stack)
        else:
            info["rips"] = Counter(mods.describe(s[1]) for s in samples).most_common()
    return info


def format_thread(t):
    head = (f'== hilo {t["tid"]} "{t["name"]}" inicio={t["inicio"]} estado={t["estado"]} '
            f'espera={t["espera"]} cpu={t["cpu"]}ms [{t["kind"]}]')
    lines = [head] + [f"   {f}" for f in t["frames"]]
    lines += [f"   ruta en pila: {p}" for p in t["paths"]]
    if t["rips"]:
        lines += [f"   RIP {r} x {c} veces" for r, c in t["rips"]]
    return "\n".join(lines)


def tail_log(n=40):
    try:
        return LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    except OSError:
        return ["(sin modloader_log.txt)"]


def cmd_ahora(args):
    pid = find_pid(args.proc)
    if not pid:
        print(f"No hay proceso {args.proc}")
        return 1
    hproc = k32.OpenProcess(0x0010 | 0x0400, False, pid)
    if not hproc:
        print(f"OpenProcess fallo {ctypes.get_last_error()}")
        return 1
    mods = Modules(list_modules(pid), args.proc)
    tids = list_threads(pid)
    states = thread_states(pid)
    handles = open_threads(tids, args.suspender)
    cpu0 = {t: cpu_ms(h) for t, h in handles.items()}
    samples = sample_all(handles, args.muestras, args.intervalo, args.suspender)
    infos = [analyse_thread(t, handles.get(t), samples.get(t, []), cpu0.get(t, 0), hproc, mods, states) for t in tids]
    for h in handles.values():
        k32.CloseHandle(h)
    infos.sort(key=lambda t: (t["kind"] != "bloqueado", not t["afop"], t["tid"]))
    now = datetime.now()
    tag = f"{args.etiqueta}_" if getattr(args, "etiqueta", "") else ""
    out = WORK / f"colgado_{tag}{now:%Y%m%d_%H%M%S}.txt"
    lines = [f"pid={pid} base={args.proc}@0x{mods.main_base():x} hora={now:%Y-%m-%d %H:%M:%S} hilos={len(tids)}", ""]
    lines += [format_thread(t) + "\n" for t in infos]
    lines += ["== cola modloader_log.txt (40)"] + tail_log()
    out.write_text("\n".join(lines), encoding="utf-8")
    k32.CloseHandle(hproc)
    print(f"Captura: {out}")
    return 0


# ---------- marcas / serie / comparar ----------
MARCAS = ["p_body_01_m_rig", "player_third_person_animsystem", r"gear/p_body_01_f\.mgraphobject",
          r"(p_head_\d+_[fm]|hmn_head_\d+_[fm])\.mdna", r"(player_third_person|human)_reflex\.mreflex",
          "player_first_person_reflex", r"g_res_waist_base_01_f_reflex|rnf_songcord_01\.mreflex"]


def cmd_marcas(args):
    lines = Path(args.log).read_text(encoding="utf-8", errors="replace").splitlines()
    rows = [(int(m.group(1)), m.group(3)) for m in map(LOG_RE.match, lines) if m]
    fp = next((t for t, p in rows if re.search("player_first_person_animsystem", p, re.I)), None)
    seen = []
    for pat in MARCAS:
        rx, hit = re.compile(pat, re.I), None
        for t, p in rows:
            if rx.search(p):
                if pat == MARCAS[4] and fp is not None and t > fp + 15000:
                    break
                hit = t
                break
        print(f"{pat}: " + (f"t={hit}" if hit is not None else "NO"))
        if hit is not None:
            seen.append((hit, pat))
    print("baked_maps layers: %d" % sum(bool(re.search(r"baked_maps/.+/layers/", p)) for _, p in rows))
    if any("first_person_reflex" in pat for _, pat in seen):
        print("LISTO")
    else:
        last = max(seen)[1] if seen else "(nada)"
        names = {MARCAS[4]: "human_reflex" if any("human_reflex" in p.lower() for _, p in rows) else "reflex_tercera"}
        print("ATASCADO tras " + names.get(last, last))
    return 0


def log_has(text):
    try:
        return text.lower() in LOG.read_text(encoding="utf-8", errors="replace").lower()
    except OSError:
        return False


def cmd_serie(args):
    print(f"Esperando '{args.desde}' en el log...")
    while not log_has(args.desde):
        time.sleep(1)
    end = time.time() + args.durante
    while time.time() < end:
        cmd_ahora(argparse.Namespace(proc="afop.exe", muestras=20, intervalo=0.1, suspender=False, etiqueta=args.etiqueta))
        time.sleep(max(0, args.cada - 2))
    return 0


def _blocks(path):
    out, cur = {}, None
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("== hilo"):
            m = re.match(r'== hilo \d+ "(.*?)" inicio=(\S+)', line)
            cur = (m.group(1), m.group(2)) if m else None
            if cur:
                out.setdefault(cur, []).append([])
        elif line.startswith("== cola"):
            cur = None
        elif cur and line.startswith("   ") and "afop" in line.lower() and not line.startswith("   RIP"):
            out[cur][-1].append(line.strip())
    return {k: sorted(tuple(x) for x in v) for k, v in out.items()}


def cmd_comparar(args):
    a, b = _blocks(args.a), _blocks(args.b)
    n = 0
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            n += 1
            print(f'== "{k[0]}" inicio={k[1]}')
            for tag, d in (("A", a), ("B", b)):
                for fr in d.get(k, [()]):
                    print(f"  {tag}: " + (" < ".join(fr[:4]) or "(sin marcos afop)"))
    print(f"{n} grupos distintos")
    return 0


# ---------- faltan ----------
LOG_RE = re.compile(r"^\[t=(\d+)\]\s+(\[OVERRIDE\]\s+)?(.+?)\s*$")


def parse_log():
    rows = []
    for line in LOG.read_text(encoding="utf-8", errors="replace").splitlines():
        m = LOG_RE.match(line)
        if m:
            rows.append((int(m.group(1)), bool(m.group(2)), m.group(3)))
    return rows


def norm(p):
    return p.lower().replace("\\", "/")


def cmd_faltan(args):
    rows = parse_log()
    with open(CFG.index_file, encoding="utf-8-sig", errors="replace") as f:
        assets = {norm(line.strip()) for line in f}
    missing, seen = [], set()
    for t, ov, p in rows:
        n = norm(p)
        if not ov and n not in assets and n not in seen:
            seen.add(n)
            missing.append((t, p))
    out = WORK / "colgado_faltan.txt"
    lines = [f"peticiones={len(rows)} sin_override_ni_en_assets={len(missing)}", "",
             "== rutas sin [OVERRIDE] que no estan en assets.txt"]
    lines += [f"[t={t}] {p}" for t, p in missing]
    lines += ["", "== 40 ultimas peticiones"] + [f"[t={t}] {'[OVERRIDE] ' if ov else ''}{p}" for t, ov, p in rows[-40:]]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{out}: {len(missing)} candidatas de {len(rows)} peticiones")
    return 0


# ---------- vigilar ----------
def log_size():
    return LOG.stat().st_size if LOG.exists() else 0


def cmd_vigilar(args):
    print(f"Esperando afop.exe (quieto={args.quieto}s, max={args.max}). Ctrl+C para salir.")
    taken, last_size, last_growth = 0, -1, time.time()
    while taken < args.max:
        if not find_pid("afop.exe"):
            last_size = -1
            time.sleep(3)
            continue
        size = log_size()
        if size != last_size:
            last_size, last_growth = size, time.time()
        elif time.time() - last_growth >= args.quieto:
            cmd_ahora(argparse.Namespace(proc="afop.exe", muestras=20, intervalo=0.1, suspender=False))
            taken += 1
            time.sleep(30)
            last_size, last_growth = log_size(), time.time() - args.quieto
            continue
        time.sleep(2)
    print("Capturas completadas.")
    return 0


def build_parser():
    p = argparse.ArgumentParser(description="Registrador externo de cuelgues de carga")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("faltan", help="rutas pedidas que no estan en assets.txt").set_defaults(fn=cmd_faltan)
    a = sub.add_parser("ahora", help="una captura de hilos/pilas")
    a.add_argument("--proc", default="afop.exe")
    a.add_argument("--muestras", type=int, default=20)
    a.add_argument("--intervalo", type=float, default=0.1)
    a.add_argument("--suspender", action="store_true")
    a.add_argument("--etiqueta", default="")
    a.set_defaults(fn=cmd_ahora)
    m = sub.add_parser("marcas", help="marcadores de carga en el log")
    m.add_argument("--log", default=str(LOG))
    m.set_defaults(fn=cmd_marcas)
    se = sub.add_parser("serie", help="capturas periodicas desde que aparece un texto en el log")
    se.add_argument("--cada", type=int, default=10)
    se.add_argument("--durante", type=int, default=60)
    se.add_argument("--desde", default="player_third_person_animsystem")
    se.add_argument("--etiqueta", default="serie")
    se.set_defaults(fn=cmd_serie)
    c = sub.add_parser("comparar", help="hilos con marcos de afop distintos entre dos capturas")
    c.add_argument("a")
    c.add_argument("b")
    c.set_defaults(fn=cmd_comparar)
    v = sub.add_parser("vigilar", help="captura automatica si el log se queda quieto")
    v.add_argument("--quieto", type=int, default=20)
    v.add_argument("--max", type=int, default=3)
    v.set_defaults(fn=cmd_vigilar)
    return p


def main():
    args = build_parser().parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
