"""Lectura (solo lectura) de la memoria de afop.exe: buscar texto, punteros, volcados y matrices.
Uso: python -I memplayer.py [--proc afop.exe] {buscar|refs|leer|matrices} ...
Solo PROCESS_VM_READ|QUERY_INFORMATION; sin depurador, suspension ni escritura."""
import ctypes, ctypes.wintypes as w, sys, subprocess, re, os, time, argparse, struct
try:
    import numpy as np
except ImportError:
    np = None
k = ctypes.WinDLL('kernel32', use_last_error=True); k.OpenProcess.restype = w.HANDLE
class MBI(ctypes.Structure):
    _fields_ = [('Base', ctypes.c_void_p), ('AllocBase', ctypes.c_void_p), ('AllocProt', w.DWORD), ('pad', w.DWORD),
                ('Size', ctypes.c_size_t), ('State', w.DWORD), ('Protect', w.DWORD), ('Type', w.DWORD), ('pad2', w.DWORD)]
MB = 1 << 20
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = []; ORDEN = ''; T0 = time.time()

def emit(s='', screen=True):
    OUT.append(s)
    if screen: print(s)

def get_pid(name):
    r = subprocess.run(['powershell', '-NoProfile', '-Command', f"$p=Get-Process {name.replace('.exe','')} -ErrorAction Stop|select -first 1; $p.Id"],
                       capture_output=True, text=True)
    try: return int(r.stdout.split()[0])
    except Exception: sys.exit('proceso no encontrado: ' + name)

def abrir(name):
    h = k.OpenProcess(0x0010 | 0x0400, False, get_pid(name))
    if not h: sys.exit(f'OpenProcess fallo {ctypes.get_last_error()}')
    return h

def regiones(h):
    """(base, size, protect) de regiones COMMIT, privadas o mapeadas, sin NOACCESS/GUARD."""
    addr = 0; m = MBI()
    while k.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m)):
        if m.State == 0x1000 and m.Type in (0x20000, 0x40000) and not (m.Protect & 0x101):
            yield m.Base, m.Size, m.Protect
        nxt = (m.Base or 0) + m.Size
        if nxt <= addr: break
        addr = nxt

def leer_mem(h, addr, size):
    buf = ctypes.create_string_buffer(size); n = ctypes.c_size_t()
    k.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(n))
    return buf.raw[:n.value]

def trozos(h, base, size, overlap, chunk=64 * MB):
    """Rinde (direccion, bytes, step, ultimo). Solo vale lo que empieza en offset < step (o en el ultimo)."""
    step = chunk - overlap; off = 0
    while off < size:
        ln = min(chunk, size - off)
        data = leer_mem(h, base + off, ln)
        last = off + ln >= size
        if data: yield base + off, data, step, last
        if last: break
        off += step

def prot_s(p):
    return f'0x{p:X}'

def cmd_buscar(h, a):
    pats = [('A', re.compile(re.escape(a.texto.encode()), re.I)),
            ('W', re.compile(re.escape(a.texto.encode('utf-16le')), re.I))]
    cnt = 0; ov = 16 + 2 * len(a.texto)
    for base, size, prot in regiones(h):
        for addr, data, step, last in trozos(h, base, size, ov):
            for tag, rx in pats:
                for m in rx.finditer(data):
                    if m.start() >= step and not last: continue
                    s = max(0, m.start() - 16); ctx = data[s:s + 64]
                    txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in ctx)
                    emit(f'{tag} 0x{addr + m.start():X} region=0x{base:X} size=0x{size:X} prot={prot_s(prot)} ctx(-{m.start()-s}): {txt}')
                    emit('    ' + ctx.hex(' '), screen=False)
                    cnt += 1
                    if cnt >= a.max: return emit(f'-- limite {a.max}')
    emit(f'-- {cnt} coincidencias')

def cmd_refs(h, a):
    d = int(a.dir, 0); lo = d - int(a.margen, 0); cnt = 0
    for base, size, prot in regiones(h):
        for addr, data, step, last in trozos(h, base, size, 16):
            n8 = len(data) // 8
            if np is not None:
                q = np.frombuffer(data, dtype='<u8', count=n8)
                idx = np.flatnonzero((q >= lo) & (q <= d))
                vals = q[idx].tolist(); idx = idx.tolist()
            else:
                import array
                q = array.array('Q'); q.frombytes(data[:n8 * 8])
                idx = [i for i, v in enumerate(q) if lo <= v <= d]; vals = [q[i] for i in idx]
            for i, v in zip(idx, vals):
                if i * 8 >= step and not last: continue
                emit(f'0x{addr + i * 8:X} -> 0x{v:X} (dir-{d - v:#x}) region=0x{base:X} prot={prot_s(prot)}')
                cnt += 1
    emit(f'-- {cnt} referencias')

def cmd_leer(h, a):
    d = int(a.dir, 0); n = int(a.n, 0)
    if a.f32:
        data = leer_mem(h, d, n * 4)
        for i in range(0, len(data) // 4, 4):
            v = struct.unpack_from(f'<{min(4, len(data)//4 - i)}f', data, i * 4)
            emit(f'0x{d + i * 4:X}: ' + ' '.join(f'{x:12.5f}' for x in v))
    elif a.q:
        data = leer_mem(h, d, n * 8)
        for i in range(0, len(data) // 8, 2):
            v = struct.unpack_from(f'<{min(2, len(data)//8 - i)}Q', data, i * 8)
            emit(f'0x{d + i * 8:X}: ' + ' '.join(f'{x:016X}' for x in v))
    else:
        data = leer_mem(h, d, n)
        for i in range(0, len(data), 16):
            c = data[i:i + 16]
            emit(f'0x{d + i:X}: {c.hex(" "):<47}  ' + ''.join(chr(x) if 32 <= x < 127 else '.' for x in c))
    if not data: emit('(sin datos legibles)')

OBJETIVOS = (424, 192, 211, 169)

def tramos_region(a, base, buf, minlen):
    """Devuelve lista de dicts de tramos para una region (buf alineado a 16)."""
    n = len(buf) // 16
    if n < 3: return []
    A = np.frombuffer(buf, dtype='<f4', count=n * 4).reshape(n, 4)
    with np.errstate(all='ignore'):
        X = A[:, :3]
        nr = np.sqrt((X * X).sum(1))
        v = np.isfinite(nr) & (np.abs(nr - 1) < 0.02)
        cand = np.flatnonzero(v[:-2] & v[1:-1] & v[2:])
        if not len(cand): return []
        x0, x1, x2 = X[cand], X[cand + 1], X[cand + 2]
        ok = ((np.abs((x0 * x1).sum(1)) < 0.02) & (np.abs((x0 * x2).sum(1)) < 0.02) & (np.abs((x1 * x2).sum(1)) < 0.02))
    S = cand[ok]
    res = []
    if len(S) < minlen // 2: return res
    for s in (3, 4):
        r = S % s; q = S // s
        for rr in range(s):
            qq = q[r == rr]
            if len(qq) < minlen // 2: continue
            cuts = np.flatnonzero(np.diff(qq) > 5) + 1
            for seg in np.split(qq, cuts):
                if not len(seg): continue
                length = int(seg[-1] - seg[0] + 1)
                if length < minlen: continue
                first = int(seg[0]) * s + rr
                res.append(analizar(a, base, A, first, s, length))
    return res

def analizar(a, base, A, first, s, length):
    blk = A[first:first + length * s].reshape(length, s, 4)
    with np.errstate(all='ignore'):
        fin = np.isfinite(blk).all(axis=(1, 2))
        big = (np.abs(blk) > 100).any(axis=(1, 2))
        nn = np.sqrt((blk[:, :3, :3] ** 2).sum(2))
        nbad = ~((nn >= 0.5) & (nn <= 2)).all(1)
        bad = ~fin | big | nbad
        if s == 3: tr = np.abs(blk[:, :3, 3])
        else: tr = np.abs(blk[:, 3, :3])
        tr = np.where(np.isfinite(tr), tr, 0)
    return dict(addr=base + first * 16, paso=s, length=length, nbad=int(bad.sum()),
                trmax=float(tr.max()) if tr.size else 0.0, bad=np.flatnonzero(bad).tolist())

def cmd_matrices(h, a):
    if np is None: sys.exit('matrices requiere numpy')
    tramos = []; leido = 0; salt = 0
    for base, size, prot in regiones(h):
        if size > a.max_region_mb * MB or size < 48 * 16: salt += size > a.max_region_mb * MB; continue
        data = leer_mem(h, base, size)
        leido += len(data)
        tramos += tramos_region(a, base, data[:len(data) // 16 * 16], a.min)
        del data
    emit(f'-- leidos {leido // MB} MB, regiones grandes saltadas: {salt}, tramos: {len(tramos)}', screen=False)
    tramos.sort(key=lambda t: t['addr'])
    cand = 0; conmala = []
    for t in tramos:
        mark = any(abs(t['length'] - o) <= 2 for o in OBJETIVOS)
        t['mark'] = mark
        b = t['bad']
        emit(f"{'*' if mark else ' '} 0x{t['addr']:X} paso={t['paso']} len={t['length']} malas={t['nbad']} trmax={t['trmax']:.2f} idx_malas={b[:40]}{'...' if len(b) > 40 else ''}", screen=mark)
        if mark:
            cand += 1
            if t['nbad']: conmala.append(t)
    emit(f'RESUMEN: {len(tramos)} tramos (min {a.min}); {cand} marcados (424/192/211/169 +-2); con malas: {len(conmala)}')
    for t in conmala: emit(f"  marcado con malas: 0x{t['addr']:X} len={t['length']} paso={t['paso']} malas={t['nbad']}")

def main():
    global ORDEN
    p = argparse.ArgumentParser(description='Lectura de memoria de afop.exe (solo lectura).')
    p.add_argument('--proc', default='afop.exe')
    sp = p.add_subparsers(dest='orden', required=True)
    s = sp.add_parser('buscar'); s.add_argument('texto'); s.add_argument('--max', type=int, default=50)
    s = sp.add_parser('refs'); s.add_argument('dir'); s.add_argument('--margen', default='0x100')
    s = sp.add_parser('leer'); s.add_argument('dir'); s.add_argument('n')
    g = s.add_mutually_exclusive_group(); g.add_argument('--f32', action='store_true'); g.add_argument('--q', action='store_true')
    s = sp.add_parser('matrices'); s.add_argument('--min', type=int, default=100); s.add_argument('--max-region-mb', type=int, default=512)
    a = p.parse_args(); ORDEN = a.orden
    h = abrir(a.proc)
    {'buscar': cmd_buscar, 'refs': cmd_refs, 'leer': cmd_leer, 'matrices': cmd_matrices}[a.orden](h, a)
    emit(f'-- duracion {time.time() - T0:.1f} s', screen=True)
    os.makedirs(os.path.join(ROOT, 'work'), exist_ok=True)
    fn = os.path.join(ROOT, 'work', f"memplayer_{a.orden}_{time.strftime('%Y%m%d_%H%M%S')}.txt")
    open(fn, 'w', encoding='utf-8').write('\n'.join(OUT) + '\n')
    print('salida:', fn)

if __name__ == '__main__':
    main()
