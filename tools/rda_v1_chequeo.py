"""Comprobaciones estaticas del jugador RDA V1. Uso: python -I tools/rda_v1_chequeo.py [medir]
  medir  -> dedos comunes/solo Na'vi/solo humano, poses de mano disponibles y si el maestro guarda rotaciones absolutas
  (sin argumento) -> estadisticas del paquete work/rda_clips_humanos.bin frente a los clips originales"""
from __future__ import annotations
import collections, json, math, re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402
import gen_jugador_rda as G  # noqa: E402
import rda_manos as H  # noqa: E402
BIN = ROOT / "work" / "rda_clips_humanos.bin"
BRAZO = re.compile(r"^(C_pelvis|C_weapon\w+|[LR]_(shoulder|upperArm|lowerArm|hand|handWeapon|weaponAttachmentHand))$")


def paquete(path=BIN):
    d = path.read_bytes(); n, p = struct.unpack_from("<I", d, 4)[0], 8
    for _ in range(n):
        lr = struct.unpack_from("<H", d, p)[0]; ruta = d[p + 2:p + 2 + lr].decode("latin-1"); p += 2 + lr
        off, ln = struct.unpack_from("<II", d, p); yield ruta, off, d[p + 8:p + 8 + ln]; p += 8 + ln


def medir():
    rn, rh = (G.ORIG / G.NAVI_MMB).read_bytes(), (G.ORIG / G.HUMAN_MMB).read_bytes()
    dn, dh = {n for n in A.skeleton(rn) if H.DEDO.match(n)}, {n for n in A.skeleton(rh) if H.DEDO.match(n)}
    print("comunes", len(dn & dh), "\nsolo Na'vi", sorted(dn - dh), "\nsolo humano", sorted(dh - dn))
    for f, c in H.POSES.items():
        p = H.pose(c); print(f, c, len(p), "faltan", sorted((dn & dh) - set(p)))


def main():
    if sys.argv[1:2] == ["medir"]:
        return medir()
    rep, rat, malos, dedos = collections.Counter(), [], collections.defaultdict(list), collections.Counter()
    for ruta, off, data in paquete():
        base = ruta.rsplit("/", 1)[-1].lower()
        try:
            c, o = A.parse(data), A.parse((G.ORIG / H.CLIPS / base).read_bytes())
        except Exception:
            rep["error"] += 1; continue
        p, po = c.parts[0], o.parts[0]; rep["clips"] += 1
        rep["acl_distinto"] += struct.unpack_from("<I", c.data, p.acl)[0] != struct.unpack_from("<I", o.data, po.acl)[0]
        for nm, t, t0 in zip(p.names, p.tra, po.tra):
            if BRAZO.match(nm) and t.kind == "anim" and t.offset < 0:
                malos[nm].append(base)
            if nm == "C_pelvis" and t.kind == "anim" and t.offset >= 0 and t0.kind == "anim" and t0.offset >= 0:
                a, b = struct.unpack_from("<6f", c.data, t.offset), struct.unpack_from("<6f", o.data, t0.offset)
                rat += [x / y for x, y in zip(a, b) if abs(y) > 0.05]
        n = H.rot_n(c)
        for nm, r in zip(p.names, p.rot):
            if H.DEDO.match(nm):
                if r.kind == "anim" and r.offset >= 0:
                    dedos["congelado" if not any(struct.unpack_from(f"<{n}f", c.data, r.offset + 4 * n)) else "animado"] += 1
                else:
                    dedos["anim_sin_rango" if r.kind == "anim" else r.kind] += 1
    rat.sort()
    print(json.dumps({**rep, "pelvis_ratio_min_med_max": [round(rat[i], 4) for i in (0, len(rat) // 2, -1)] if rat else None,
                      "dedos": dedos, "pistas_sin_escalar": {k: len(v) for k, v in malos.items()}}, indent=1))
    for k, v in malos.items():
        print(" ", k, v[:6])


if __name__ == "__main__":
    main()
