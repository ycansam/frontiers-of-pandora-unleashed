"""Análisis rápido del exe sobre el volcado work/afop_mem.bin (RVA = desplazamiento). Sin Ghidra.
  build                  crea el índice de referencias (una vez, ~6 s)
  str  texto ...         dónde está la cadena y quién la carga (lea/mov rip)
  to   rva ...           quién referencia esa dirección (lea/mov rip, call, jmp)
  ptr  rva ...           punteros de datos que apuntan a esa RVA (tablas, vtables)
  fn   rva               inicio probable de la función que contiene rva y quién la llama
  dis  rva [bytes]       desensamblado (objdump); por defecto 0x80 bytes
  vt   rva [n]           lee n punteros (8 B) como RVA: tablas virtuales
  hex  rva [n]           bytes en bruto (formato de 'expect' de kit rt)
  sig  rva [n]           bytes + comprobación de que es seguro parchear (relleno cc tras ret)
"""
import re
import subprocess
import struct
import sys
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parent.parent / "work"
DUMP, INDEX = WORK / "afop_mem.bin", WORK / "afop_xref.npz"
BASE = 0x7FF76A000000  # base de imagen del volcado
CODE_END = 0x5000000


def build() -> None:
    a = np.fromfile(DUMP, dtype=np.uint8, count=CODE_END)
    n = len(a) - 8

    def le32(at):
        v = np.zeros(len(at), dtype=np.int64)
        for i in range(4):
            v |= a[at + i].astype(np.int64) << (8 * i)
        return np.where(v >= 2**31, v - 2**32, v)

    rex = (a[:n] & 0xF8) == 0x48
    op = np.isin(a[1:n + 1], (0x8D, 0x8B, 0x89, 0x3B, 0x39, 0x03, 0x2B))
    rip = (a[2:n + 2] & 0xC7) == 0x05
    p = np.where(rex & op & rip)[0]
    e = np.where((a[:n] == 0xE8) | (a[:n] == 0xE9))[0]
    s = np.concatenate([p, e])
    t = np.concatenate([p + 7 + le32(p + 3), e + 5 + le32(e + 1)])
    keep = (t >= 0) & (t < DUMP.stat().st_size)
    s, t = s[keep], t[keep]
    order = np.argsort(t, kind="stable")
    np.savez(INDEX, src=s[order].astype(np.uint32), dst=t[order].astype(np.uint32))
    print(f"índice: {len(s)} referencias -> {INDEX}")


def refs_to(target: int) -> list[int]:
    z = np.load(INDEX)
    lo, hi = np.searchsorted(z["dst"], [target, target + 1])
    return [int(x) for x in z["src"][lo:hi]]


def read(rva: int, n: int) -> bytes:
    with open(DUMP, "rb") as f:
        f.seek(rva)
        return f.read(n)


def func_start(rva: int) -> int:
    """Retrocede hasta el relleno cc/int3 que precede a la función (aprox.)."""
    chunk = read(rva - 0x2000, 0x2000)
    i = len(chunk) - 1
    while i > 0:
        if chunk[i] != 0xCC and chunk[i - 1] == 0xCC and chunk[i - 2] == 0xCC:
            return rva - 0x2000 + i
        i -= 1
    return rva


def fmt(rva: int, n: int) -> str:
    return " ".join(f"{b:02x}" for b in read(rva, n))


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd, args = sys.argv[1], sys.argv[2:]
    num = lambda s: int(s, 16) if s.lower().startswith("0x") else int(s)
    if cmd == "build":
        build()
    elif cmd == "str":
        data = DUMP.read_bytes()
        for text in args:
            for m in list(re.finditer(re.escape(text.encode()), data))[:8]:
                print(f"{text!r} en {hex(m.start())} <- {[hex(x) for x in refs_to(m.start())]}")
    elif cmd == "to":
        for t in args:
            print(t, "<-", [hex(x) for x in refs_to(num(t))])
    elif cmd == "node":  # nodo de guion/IA por nombre: cadena -> descriptor -> fábrica -> vtable del nodo -> Execute (slot 12)
        data = DUMP.read_bytes()
        for name in args:
            at = data.find(name.encode() + b"\0")
            if at < 0:
                print(name, "no está")
                continue
            for ref in refs_to(at):
                code = read(ref - 0x40, 0x40)
                leas = [i for i in range(len(code) - 7) if code[i] == 0x48 and code[i + 1] == 0x8D and code[i + 2] == 0x05]
                if not leas:
                    continue
                i = leas[0]
                desc = ref - 0x40 + i + 7 + struct.unpack_from("<i", code, i + 3)[0]
                slots = struct.unpack("<14Q", read(desc, 112))
                fact = slots[10] - BASE
                fc = read(fact, 0x140)
                cl = [j for j in range(len(fc) - 7) if fc[j] == 0x48 and fc[j + 1] == 0x8D and fc[j + 2] == 0x05]
                cv = [t for t in (fact + j + 7 + struct.unpack_from("<i", fc, j + 3)[0] for j in cl)
                      if 0x5600000 <= t < 0x7000000][:1]  # la vtable del nodo está en datos de solo lectura
                for v in cv:
                    ex = struct.unpack("<14Q", read(v, 112))
                    print(f"{name}: ref {hex(ref)} descriptor {hex(desc)} fábrica {hex(fact)} vtable-nodo {hex(v)} "
                          f"slots: " + " ".join(hex(x - BASE) if BASE <= x < BASE + 0x10000000 else "-" for x in ex[10:14]))
    elif cmd == "ptr":  # punteros (8 B alineados) que apuntan a esa RVA: tablas de datos y vtables
        q = np.memmap(DUMP, dtype=np.uint64, mode="r")
        for t in args:
            hits = np.where(q == np.uint64(BASE + num(t)))[0]
            print(t, "<-", [hex(int(i) * 8) for i in hits[:20]])
    elif cmd == "fn":
        start = func_start(num(args[0]))
        print(f"función en {hex(start)}; llamada desde {[hex(x) for x in refs_to(start)]}")
    elif cmd == "dis":
        start, size = num(args[0]), num(args[1]) if len(args) > 1 else 0x80
        out = subprocess.run(["objdump", "-D", "-b", "binary", "-m", "i386:x86-64", "-M", "intel",
                              f"--start-address={start:#x}", f"--stop-address={start + size:#x}", str(DUMP)],
                             capture_output=True, text=True).stdout
        for line in out.splitlines()[7:]:
            print(re.sub(r"\s+", " ", line.strip())[:110])
    elif cmd == "vt":
        n = num(args[1]) if len(args) > 1 else 10
        for i, q in enumerate(struct.unpack(f"<{n}Q", read(num(args[0]), 8 * n))):
            print(i, hex(q - BASE) if BASE <= q < BASE + 0x10000000 else hex(q))
    elif cmd == "hex":
        print(fmt(num(args[0]), num(args[1]) if len(args) > 1 else 32))
    elif cmd == "sig":
        rva, n = num(args[0]), num(args[1]) if len(args) > 1 else 32
        data = read(rva, n)
        print(fmt(rva, n))
        pad = len(data) - len(data.rstrip(b"\xcc"))
        print(f"relleno cc al final: {pad} B (el parche puede usar los bytes hasta el ret + ese relleno)")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
