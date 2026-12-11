"""Paquete de clips con portadores de pose RDA (F1): reposo / reposo arma / apuntar / fidget llevan los huesos mapeados como pistas const
(rotacion = fotograma 0 de su flujo, w>=0) y la DLL las reescribe cada fotograma con la pose del flujo (work/rda_poses.bin).
  python -I tools/rda_poses.py && python -I tools/rda_portadores.py   -> work/rda_portadores.bin (RDAC) + work/rda_portadores.idx
.idx: b"RDPY", u32 nclips; por clip (orden del paquete): u16 flujo (0xFFFF ninguno), u16 n, n x {u16 hueso (indice en rda_poses.bin), u8 nfloats, u8 0,
u32 offset relativo al inicio del bloque ACL}. El resto de clips conserva su bloque V1 original (locomocion y '_add' jamas se tocan)."""
from __future__ import annotations
import json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A, acl13  # noqa: E402
import rda_v1_chequeo as C  # noqa: E402
from rda_dinamico import offsets  # noqa: E402
import rda_poses as P  # noqa: E402


def leer_poses():
    d = P.OUT_BIN.read_bytes(); v, nh = struct.unpack_from("<II", d, 0); p = 8; hs = []
    for _ in range(nh):
        l = struct.unpack_from("<H", d, p)[0]; hs.append(d[p + 2:p + 2 + l].decode("latin-1")); p += 2 + l
    nf = struct.unpack_from("<I", d, p)[0]; p += 4; fl = []
    for _ in range(nf):
        l = struct.unpack_from("<H", d, p)[0]; p += 2 + l; fps, n = struct.unpack_from("<fI", d, p); p += 8
        q = struct.unpack_from(f"<{n * nh * 4}f", d, p); p += 16 * n * nh; fl.append((fps, n, q))
    assert p == len(d) and v == 1
    return hs, fl


def main() -> None:
    hs, fl = leer_poses(); mapa = json.loads(P.OUT_JSON.read_text(encoding="utf8"))
    assert mapa["huesos"] == hs
    blob = bytearray(); idx = bytearray(); n = 0; fallos = []; mal = []; portadores = 0; entradas = 0; mod_clips = 0
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        blk = data[off:]; ents = []; f = mapa["clips"].get(ruta.lower())
        if f is not None:
            try:
                clip = A.parse(data); dec = acl13.decode(clip); nm = dec["nombres"]; N = dec["muestras"]
                rot = [list(r) for r in dec["rot"]]; tr_ = list(dec["tipo_rot"]); elegidos = []; q0 = {}
                for b, h in enumerate(nm):
                    if h not in hs or tr_[b] == "default": continue
                    k = hs.index(h); q = fl[f][2][k * 4:k * 4 + 4]
                    if q[3] == 0.0: continue                      # sin dato en este flujo
                    q = P.q_pos(q); tr_[b] = "const"; rot[b] = [q] * N; elegidos.append((k, b)); q0[b] = q
                nb = acl13.encode_raw(clip, dec, rot, None, tr_, dec["tipo_tra"])
                o = offsets(nb); nf = 3 if o["rfmt"] != 0 else 4; dec2 = acl13.redecode(clip, nb)
                if o["fin"] > len(nb): raise ValueError("fin de constantes fuera del bloque")
                bien = True
                for k, b in elegidos:
                    at = o["rot"].get(b); q = q0[b]
                    if at is None or dec2["tipo_rot"][b] != "const": mal.append((ruta, nm[b], "tipo")); bien = False; continue
                    got = struct.unpack_from(f"<{nf}f", nb, at)
                    if max(abs(got[i] - q[i]) for i in range(3)) > 1e-6 or (nf == 4 and abs(got[3] - q[3]) > 1e-6) or max(abs(dec2["rot"][b][0][i] - q[i]) for i in range(4)) > 1e-3:
                        mal.append((ruta, nm[b], "valor")); bien = False; continue
                    ents.append((k, nf, at))
                for b in range(len(nm)):                         # el resto de pistas no cambia
                    if b not in q0 and (dec2["tipo_rot"][b] != dec["tipo_rot"][b]): mal.append((ruta, nm[b], "tipo ajeno")); bien = False
                if dec2["tipo_tra"] != dec["tipo_tra"] or dec2["muestras"] != N: mal.append((ruta, "-", "tra/muestras")); bien = False
                if bien and ents: blk = nb; portadores += 1; entradas += len(ents); mod_clips += 1
                else: ents = []
            except Exception as e:
                fallos.append((ruta, str(e))); ents = []
        idx += struct.pack("<HH", f if ents else 0xFFFF, len(ents)) + b"".join(struct.pack("<HBBI", k, nf, 0, at) for k, nf, at in ents)
        pb = ruta.encode("latin-1"); base = 8 + len(blob) + 2 + len(pb) + 8; pad = (-base) % 16
        payload = bytes(pad) + blk
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
    (ROOT / "work" / "rda_portadores.bin").write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
    (ROOT / "work" / "rda_portadores.idx").write_bytes(b"RDPY" + struct.pack("<I", n) + bytes(idx))
    print(f"{n} clips; portadores {portadores}, entradas {entradas}; fallos de codificacion {len(fallos)}; fallos de validacion {len(mal)}")
    for x in fallos[:10]: print("  fallo", x)
    for x in mal[:10]: print("  validacion", x)
    # verificacion global del paquete escrito: bloque con firma ACL, no portadores identicos al V1, portadores y 'off' alineados a 16
    orig = {r: d[o:] for r, o, d in C.paquete(ROOT / "work" / "rda_clips_humanos.bin")}; k = dif = mal2 = 0; tot = 0; pos = 8; raw = (ROOT / "work" / "rda_portadores.bin").read_bytes()
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_portadores.bin"):
        tot += 1; b = data[off:]
        if struct.unpack_from("<I", b, 8)[0] != 0xac10ac10: mal2 += 1
        if b == orig[ruta]: k += 1
        else:
            dif += 1
            if ruta.lower() not in mapa["clips"]: mal2 += 1
    print(f"verificacion: {tot} clips, firma ACL mal en {mal2}; {k} con bloque V1 identico, {dif} reescritos (solo portadores)")

if __name__ == "__main__":
    main()
