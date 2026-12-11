"""Prueba de viabilidad del bloque ACL dinamico: un clip (tppl_ar_st_idle_01) con TODAS las pistas const; la DLL reescribe la rotacion de C_head cada fotograma.
  python -I tools/rda_dinamico.py   -> work/rda_dinamico.bin + work/rda_dinamico.json
Offset de una constante (relativo al inicio del bloque ACL): 16 (cabecera de bloque) + cdat (u16 en ClipHeader+28, base del dato de constantes)
+ suma de los tamanos de las constantes anteriores en el orden de encode_raw: por hueso rot (16 B si rfmt==0, 12 B si no; 3 floats sin W),
tra (12 B) y, si has_scale y la pista de escala no es default y es const, 12 B de escala; solo cuentan las pistas const."""
from __future__ import annotations
import json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A, acl13  # noqa: E402
import rda_v1_chequeo as C  # noqa: E402
CLIP = "blue/baked/snowdrop/animation/tppl_ar_st_idle_01.anim"
HUESO = "C_head"


def offsets(blk: bytes) -> dict:
    H = 16; nb, _ns, rfmt, tfmt, sfmt, crr, srr, has_scale = struct.unpack_from("<HHBBBBBB", blk, H)
    ssi, sh, dflt, cons, cdat, crng = struct.unpack_from("<6H", blk, H + 20); K = 3 if has_scale else 2
    bit = lambda base, i: bool(struct.unpack_from("<I", blk, H + base + 4 * (i // 32))[0] & (1 << (31 - i % 32)))
    pos = H + cdat; rot, tra = {}, {}; rc = 16 if rfmt == 0 else 12
    for b in range(nb):
        for t in (0, 1):
            i = b * K + t
            if not bit(dflt, i) and bit(cons, i):
                (rot if t == 0 else tra)[b] = pos; pos += rc if t == 0 else 12
        if has_scale:
            i = b * K + 2
            if not bit(dflt, i) and bit(cons, i): pos += 12
    return {"rot": rot, "tra": tra, "rfmt": rfmt, "fin": pos}


def main() -> None:
    blob = bytearray(); n = 0; info = None
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        blk = data[off:]
        if ruta.lower() == CLIP:
            clip = A.parse(data); dec = acl13.decode(clip); nm = dec["nombres"]
            tr_ = ["default" if t == "default" else "const" for t in dec["tipo_rot"]]
            tt_ = ["default" if t == "default" else "const" for t in dec["tipo_tra"]]
            hb = nm.index(HUESO); tr_[hb] = "const"
            blk = acl13.encode_raw(clip, dec, None, None, tr_, tt_)
            o = offsets(blk)
            info = {"clip": ruta, "hueso": HUESO, "huesos": len(nm), "rfmt": o["rfmt"], "rot_floats": 4 if o["rfmt"] == 0 else 3,
                    "offset_head_rot": o["rot"][hb], "tamano_bloque": len(blk), "fin_constantes": o["fin"],
                    "rot": {nm[b]: v for b, v in o["rot"].items()}, "tra": {nm[b]: v for b, v in o["tra"].items()},
                    "nota": "offsets relativos al inicio del bloque ACL (obj+0x80); la DLL escribe 3 floats (x,y,z) si rfmt!=0, w se deriva"}
            q = struct.unpack_from("<3f", blk, o["rot"][hb]); info["head_rot_inicial"] = q
        pb = ruta.encode("latin-1"); base = 8 + len(blob) + 2 + len(pb) + 8; pad = (-base) % 16
        payload = bytes(pad) + blk
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
    if info is None: sys.exit("clip no encontrado: " + CLIP)
    (ROOT / "work" / "rda_dinamico.bin").write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
    (ROOT / "work" / "rda_dinamico.json").write_text(json.dumps(info, indent=1), encoding="utf8")
    print(n, "clips;", {k: info[k] for k in ("clip", "rfmt", "offset_head_rot", "tamano_bloque", "head_rot_inicial")})


if __name__ == "__main__":
    main()
