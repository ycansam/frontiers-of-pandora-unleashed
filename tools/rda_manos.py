"""Manos RDA en los clips Na'vi humanizados (V1): congela la rotacion de los dedos comunes en la pose de un clip RDA. Solo escribe dentro del ACL
(constantes y rangos: con extension 0 el valor es el minimo), asi que el bloque conserva el tamano que exige la DLL."""
from __future__ import annotations
import math, re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402
ORIG, CLIPS = ROOT / "work" / "originals", "blue/baked/snowdrop/animation/"
POSES = {"relajada": "rda_un_st_cas_walk_01", "agarre": "rda_rif_st_com_idleaim_01"}
ARMA = re.compile(r"_(ar|stg|rl|mg|sg|hg|pr|multi)(_|\.|$)")
SIN_TOCAR = re.compile(r"_(bow|sling|spr|knife)(_|\.|$)")
DEDO = re.compile(r"^[LR]_finger(Thumb|Index|Middle|Pinky)(Base)?_0[1-3]$")


def rot_n(clip) -> int:
    """Componentes guardadas por rotacion: 4 (cuaternion completo) o 3 (w omitida)."""
    return 4 if clip.data[clip.parts[0].acl + 20] == 0 else 3


def quat(clip, tr):
    n = rot_n(clip)
    if tr.kind == "default":
        return (0.0, 0.0, 0.0, 1.0)
    if tr.kind == "const":
        v = struct.unpack_from(f"<{n}f", clip.data, tr.offset)
    elif tr.offset >= 0:
        mn, ex = struct.unpack_from(f"<{n}f", clip.data, tr.offset), struct.unpack_from(f"<{n}f", clip.data, tr.offset + 4 * n)
        v = [m + e / 2 for m, e in zip(mn, ex)]
    else:
        return None
    if n == 3:
        v = (*v, math.sqrt(max(0.0, 1 - sum(c * c for c in v))))
    s = math.sqrt(sum(c * c for c in v)) or 1.0
    q = [c / s for c in v]
    return tuple(-c for c in q) if q[3] < 0 else tuple(q)


def pose(nombre: str) -> dict:
    c = A.parse((ORIG / CLIPS / f"{nombre}.anim").read_bytes()); p = c.parts[0]
    out = {}
    for n, t in zip(p.names, p.rot):
        if DEDO.match(n):
            q = quat(c, t)
            if q:
                out[n] = q
    return out


def aplicar(clip, base: str, poses: dict) -> dict:
    st = dict.fromkeys(("const", "rango", "sin_rango", "defecto", "sin_pose"), 0)
    if SIN_TOCAR.search(base.lower()):
        return st
    n, p = rot_n(clip), poses["agarre" if ARMA.search(base.lower()) else "relajada"]
    for name, t in zip(clip.parts[0].names, clip.parts[0].rot):
        if not DEDO.match(name):
            continue
        if name not in p:
            st["sin_pose"] += 1
            continue
        q = p[name][:n]
        if t.kind == "const":
            struct.pack_into(f"<{n}f", clip.data, t.offset, *q); st["const"] += 1
        elif t.kind == "anim" and t.offset >= 0:
            struct.pack_into(f"<{n}f", clip.data, t.offset, *q); struct.pack_into(f"<{n}f", clip.data, t.offset + 4 * n, *[0.0] * n); st["rango"] += 1
        else:
            st["sin_rango" if t.kind == "anim" else "defecto"] += 1
    return st
