"""Comprueba acl13.decode sobre el paquete V1: variante actual (br18 sin rango de segmento) frente a rango18=True. Mide coherencia (norma xyz>1, saltos, pelvis)."""
import sys, math
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A, acl13, rda_v1_chequeo as C

def medir(dec):
    mj = 0.0; nv = 0; ty = 0.0
    for b in range(dec["huesos"]):
        r = dec["rot"][b]
        for q in r:
            if q[0] ** 2 + q[1] ** 2 + q[2] ** 2 > 1.0005: nv += 1
        for i in range(1, len(r)): mj = max(mj, acl13.ang(r[i - 1], r[i]))
    for n, b in zip(dec["nombres"], range(dec["huesos"])):
        if n == "C_pelvis":
            ty = max(abs(t[1]) for t in dec["tra"][b])
    return mj, nv, ty

tot = difieren = 0; mal = {False: [], True: []}
for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
    try:
        clip = A.parse(data); a = acl13.decode(clip); b = acl13.decode(clip, True)
    except Exception as e:
        print("fallo", ruta, e); continue
    tot += 1; ma, mb = medir(a), medir(b)
    if ma != mb: difieren += 1
    for v, m in ((False, ma), (True, mb)):
        if m[0] > 60 or m[1] > 0 or m[2] > 4: mal[v].append((ruta.rsplit("/", 1)[-1], round(m[0]), m[1], round(m[2], 2)))
print("clips", tot, "difieren entre variantes", difieren)
for v in (False, True):
    print("rango18 =", v, "clips incoherentes:", len(mal[v])); [print("  ", x) for x in mal[v][:12]]
