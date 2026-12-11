"""Proyeccion ortografica con Pillow (orden del pintor) de capsulas, malla y arma. Snowdrop es de mano izquierda: se dibuja con x -> -x."""
from __future__ import annotations
import numpy as np
from PIL import Image, ImageDraw
import cuerpo as CU
import malla as MA
import dunia_retarget as DR

W, H = 300, 430
VISTAS = {"frente": (0.0, 0.0), "lado": (-90.0, 0.0), "manos": (-30.0, 20.0)}     # (guinada, picado) en grados
LUZ = np.array([0.35, 0.6, 0.72]); LUZ /= np.linalg.norm(LUZ)
ESPEJO = np.array([-1.0, 1.0, 1.0])
_G = DR._fk(DR.S_REST_R, DR.S_POS, DR.SPAR)[0]
CABEZA = _G[DR.SI["C_head"]].T @ np.array([0.0, 0.07, 0.02])        # centro de la cara respecto a C_head (la cara no se carga)


def camara(guinada, picado):
    g, p = np.radians([guinada, picado])
    Ry = np.array([[np.cos(g), 0, np.sin(g)], [0, 1, 0], [-np.sin(g), 0, np.cos(g)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    return Rx @ Ry


def color_segmento(nombre):
    base = (200, 90, 70) if nombre.startswith("L_") else ((70, 110, 190) if nombre.startswith("R_") else (130, 130, 130))
    if "finger" in nombre:
        base = {"Thumb": (230, 140, 40), "Index": (60, 160, 70), "Middle": (150, 80, 170), "Ring": (210, 60, 130), "Pinky": (40, 150, 170)}[nombre.split("finger")[1].split("_")[0]]
    return base


def piezas_capsulas(J):
    for a, b, rad in CU.SEGMENTOS:
        yield ("linea", J[a], J[b], rad, color_segmento(CU.JUNTAS[b]))


def piezas_malla(m, M):
    V = MA.deformar(m, M); tri = m["tri"]; A, B, C = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    yield ("malla", np.stack([A, B, C], 1), m["color"])


def piezas_arma(Mw):
    """Caja a lo largo del eje Z local de C_weaponMain (fusil esquematico)."""
    R, p = Mw[:, :3], Mw[:, 3]
    caja = np.array([[x, y, z] for x in (-.025, .025) for y in (-.05, .05) for z in (-.22, .55)])
    V = p + caja @ R.T
    caras = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    tris = np.array([V[[c[0], c[i], c[i + 1]]] for c in caras for i in (1, 2)])
    yield ("malla", tris, np.tile((60, 60, 66), (len(tris), 1)))


def panel(piezas, vista, centro, medio_alto, titulo, suelo=True):
    S = 2; w, h = W * S, H * S; img = Image.new("RGB", (w, h), (244, 244, 240)); d = ImageDraw.Draw(img)
    R = camara(*VISTAS[vista]); k = h / (2 * medio_alto); c = R @ (centro * ESPEJO)

    def proy(P):
        q = (P * ESPEJO) @ R.T - c
        return np.stack([w / 2 + q[..., 0] * k, h / 2 - q[..., 1] * k, q[..., 2]], -1)

    if suelo:
        for u in np.arange(-1.5, 1.51, 0.25):
            for a, b in (((u, 0, -1.5), (u, 0, 1.5)), ((-1.5, 0, u), (1.5, 0, u))):
                pa, pb = proy(np.array(a, float)), proy(np.array(b, float))
                d.line([tuple(pa[:2]), tuple(pb[:2])], fill=(212, 212, 206), width=1)
    orden = []
    for pz in piezas:
        if pz[0] == "linea":
            _, a, b, rad, col = pz; pa, pb = proy(a), proy(b)
            orden.append(((pa[2] + pb[2]) / 2 + rad, "l", pa, pb, rad * k, col))
        else:
            _, tris, col = pz; P = proy(tris)
            q = (tris * ESPEJO) @ R.T
            nrm = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1)[:, None], 1e-12)
            luz = 0.35 + 0.65 * np.abs(nrm @ LUZ)
            cols = (col * luz[:, None]).clip(0, 255).astype(int); z = P[:, :, 2].mean(1)
            orden += [(z[i], "t", P[i, :, :2], tuple(cols[i])) for i in range(len(tris))]
    for it in sorted(orden, key=lambda x: x[0]):
        if it[1] == "t":
            d.polygon([tuple(p) for p in it[2]], fill=it[3])
        else:
            _, _, pa, pb, r, col = it; borde = tuple(int(x * 0.55) for x in col)
            for extra, f in ((1.5, borde), (0, col)):
                rr = r + extra
                d.line([tuple(pa[:2]), tuple(pb[:2])], fill=f, width=max(1, int(2 * rr)))
                for p in (pa, pb): d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=f)
    d.text((8, 8), titulo, fill=(0, 0, 0), font_size=22)
    img = img.resize((W, H), Image.LANCZOS)
    ImageDraw.Draw(img).line([(0, 0), (0, H)], fill=(120, 120, 120))
    return img


def _centro_manos(J):
    pts = np.array([J[CU.J[f"{l}_{n}"]] for l in "LR" for n in ("hand", "fingerMiddle_tip")])
    centro = (pts.max(0) + pts.min(0)) / 2
    medio = max(0.17, float(np.abs(pts - centro).max()) * 1.25 + 0.05)
    return centro, medio


def hoja(r, indices, m=None):
    """Una fila por instante. m: malla (None = capsulas)."""
    img = Image.new("RGB", (W * 6, H * len(indices)), (255, 255, 255))
    for fila, i in enumerate(indices):
        if m:
            M = MA.matrices_piel(m, __import__("simulacion").esqueleto(), r["G"][i:i + 1], r["P"][i:i + 1])[0]
            cabeza = r["J"][i][CU.J["C_head"]] + r["G"][i][__import__("simulacion").esqueleto().indice["C_head"]] @ CABEZA
            nuestro = list(piezas_malla(m, M)) + [("linea", cabeza, cabeza, 0.085, (196, 150, 124)), ("linea", r["J"][i][CU.J["C_neck_01"]], cabeza, 0.05, (196, 150, 124))]
        else:
            nuestro = list(piezas_capsulas(r["J"][i]))
        if r["arma"] is not None: nuestro += list(piezas_arma(r["arma"][i]))
        otro, Jo = ("ORIGINAL", r["Jref"]) if r.get("Jref") is not None else ("Dunia", r["Jd"])
        dun = list(piezas_capsulas(Jo[i]))
        t = f"t={i / 60:.2f} {r['estados'][i]}"
        for bloque, (nom, piezas, J) in enumerate((("RDA", nuestro, r["J"][i]), (otro, dun, Jo[i]))):
            for v, vista in enumerate(VISTAS):
                if vista == "manos":
                    c, medio = _centro_manos(J)
                    pz = piezas if m and nom == "RDA" else list(piezas_capsulas(J))
                    p = panel(pz, vista, c, medio, f"{nom} manos", suelo=False)
                else:
                    p = panel(piezas, vista, np.array([0.0, 0.92, 0.0]), 1.05, f"{nom} {vista} {t if v == 0 else ''}")
                img.paste(p, ((bloque * 3 + v) * W, fila * H))
        ImageDraw.Draw(img).line([(W * 3, 0), (W * 3, img.height)], fill=(0, 0, 0), width=3)
    return img
