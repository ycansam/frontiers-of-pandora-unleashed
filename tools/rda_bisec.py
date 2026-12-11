"""Paquetes de biseccion H1a (segmento unico) / H1b (pistas raiz en raw) para clips de locomocion. Uso: python -I tools/rda_bisec.py
  P1 work/rda_bis_loco_raw.bin   : encode_raw sin cambios (1 segmento, todo br18)
  P2 work/rda_bis_loco_seg.bin   : acl13_trans, todas las pistas animadas a raw, segmentos conservados
  P3 work/rda_bis_loco_raiz.bin  : como P2 pero pistas raiz copiadas bit a bit
Clips fuera de locomocion: bloque V1 original (data[off:]). Formato RDAC con relleno a 16 B respecto al inicio del archivo."""
from __future__ import annotations
import re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A, acl13, acl13_trans as T, rda_v1_chequeo as C  # noqa: E402
LOCO = re.compile(r"walk|jog|run|sprint|strafe|turn|start|stop|move")
RAIZ = ("C_pelvis", "Marker", "C_weaponAttachmentWorld", "CameraMarker", "Do_Not_Delete")
SALIDAS = {"P1": "rda_bis_loco_raw.bin", "P2": "rda_bis_loco_seg.bin", "P3": "rda_bis_loco_raiz.bin"}


def es_loco(ruta):
    n = ruta.rsplit("/", 1)[-1].lower()
    return bool(LOCO.search(n)) and "_add" not in n


def bloque_original(clip):
    d = bytes(clip.data); b = clip.parts[0].acl
    return d[b:b + struct.unpack_from("<I", d, b)[0]]


def nuevo(modo, clip, dec):
    if modo == "P1":
        return acl13.encode_raw(clip, dec)
    D = T.parse(bloque_original(clip), clip)
    nm = dec["nombres"]; raiz = {(nm.index(n), t) for n in RAIZ if n in nm for t in (0, 1)}
    pistas = [p for p in D.anim if modo == "P2" or p not in raiz]
    T.a_raw(D, pistas, dec)
    return T.build(D)


def valida(clip, dec, blk):
    r = acl13.redecode(clip, blk); mt = mr = 0.0
    for b in range(dec["huesos"]):
        for i in range(dec["muestras"]):
            mr = max(mr, acl13.ang(dec["rot"][b][i], r["rot"][b][i]))
            mt = max(mt, max(abs(x - y) for x, y in zip(dec["tra"][b][i], r["tra"][b][i])))
    return mt, mr


def main():
    clips = list(C.paquete(ROOT / "work" / "rda_clips_humanos.bin"))
    cache = {}
    for modo, fich in SALIDAS.items():
        blob = bytearray(); n = nloco = malos = 0; peor = [0.0, 0.0]; nseg = []
        for ruta, off, data in clips:
            blk = data[off:]
            if es_loco(ruta):
                if ruta not in cache:
                    c = A.parse(data); cache[ruta] = (c, acl13.decode(c))
                c, dec = cache[ruta]
                blk = nuevo(modo, c, dec); nloco += 1
                mt, mr = valida(c, dec, blk); peor = [max(peor[0], mt), max(peor[1], mr)]
                if mt > 1e-5 or mr > 0.05:
                    malos += 1
                    if malos <= 5: print("  fuera de tolerancia", ruta.rsplit("/", 1)[-1], f"tra {mt:.2e} rot {mr:.4f} deg")
                nseg.append(acl13.redecode(c, blk)["segmentos"])
            pb = ruta.encode("latin-1"); base = 8 + len(blob) + 2 + len(pb) + 8; pad = (-base) % 16; payload = bytes(pad) + blk
            blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
        (ROOT / "work" / fich).write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
        print(f"{modo} {fich}: {n} clips, {nloco} locomocion, {len(blob) / 1e6:.2f} MB, fuera de tolerancia {malos}, "
              f"peor tra {peor[0]:.2e} rot {peor[1]:.4f} deg, segmentos/clip med {sorted(nseg)[len(nseg) // 2]} max {max(nseg)}")


if __name__ == "__main__":
    main()
