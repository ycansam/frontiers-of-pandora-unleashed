"""Malla del soldado RDA (.mmb de Snowdrop, LOD0): vertices, triangulos y pesos de piel. Lector propio; disposicion de la cabecera contrastada
con mmb_loader.py de PandoraPaint (_descargas/, solo leido). Pesos medidos aqui: paso 16 = 4 pesos u8 + 4 indices u8; paso 24 = 8 + 8 (suman 255)."""
from __future__ import annotations
import struct, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as DR  # noqa: E402
ARTE = ROOT / "work" / "originals" / "blue" / "baked" / "characterart"
RDA = ARTE / "gear" / "npc" / "rda" / "trooper"
# (fichero, mallas que se usan, color). Guantes y casco van en Accesories; la cara es otra malla y no se carga.
PIEZAS = [(RDA / "upperbody/g_rda_tro_upperbody_02/g_rda_tro_upperbody_02_m.mmb", ("Body_mesh", "Vest_Mesh", "Accesories"), (112, 122, 100)),
          (RDA / "lowerbody/g_rda_tro_lowerbody_02/g_rda_tro_lowerbody_02_m.mmb", ("g_rda_tro_lowerbody_02",), (90, 96, 84))]
# colores por dedo (los mismos que las capsulas) para distinguirlos en la malla
COLOR_DEDO = {"Thumb": (230, 140, 40), "Index": (60, 160, 70), "Middle": (150, 80, 170), "Ring": (210, 60, 130), "Pinky": (40, 150, 170)}
COLOR_GUANTE = (150, 120, 96)


def _colorear(nombres, m, tri, base):
    """Color por triangulo: el del hueso de mas peso si es mano o dedo; si no, el de la pieza."""
    col = np.tile(base, (len(tri), 1))
    principal = m["hueso"][np.arange(len(m["v"])), m["w"].argmax(1)]
    for i, b in enumerate(principal[tri[:, 0]]):
        n = nombres[b]
        if "_finger" in n: col[i] = COLOR_DEDO.get(n.split("finger")[1].split("_")[0].replace("Base", ""), COLOR_GUANTE)
        elif n in ("L_hand", "R_hand"): col[i] = COLOR_GUANTE
    return col


def leer(path: Path) -> dict:
    """-> {huesos: nombres, mallas: {nombre: {v n x 3, w n x 8, hueso n x 8, tri m x 3, inv {hueso: 4x4 fila}}}}."""
    d = path.read_bytes()
    if d[:3] != b"MMB" or d[3] not in (15, 16, 17): raise ValueError(f"{path.name}: version .mmb no soportada")
    ver = d[3]; huesos = [n[0] for n in DR.leer_mmb(path)]; p = 16
    for _ in huesos: p += 2 + struct.unpack_from("<H", d, p)[0] + 66
    nm = struct.unpack_from("<I", d, p)[0]; p += 4; mallas = {}
    for _ in range(nm):
        ln = struct.unpack_from("<H", d, p)[0]; nombre = d[p + 2:p + 2 + ln].decode("latin-1").rstrip("\0"); p += 2 + ln + 49
        p += 2 + 4 * d[p]
        ni = struct.unpack_from("<H", d, p)[0]; p += 2
        infl = [(np.frombuffer(d, "<f4", 16, p + 66 * i).reshape(4, 4), struct.unpack_from("<H", d, p + 66 * i + 64)[0]) for i in range(ni)]; p += 66 * ni
        if ni: p += 2                                                       # hueso raiz
        tipo_lod = d[p]; nl = d[p + 1]; p += 6; lods = []
        for _ in range(nl):
            lods.append(struct.unpack_from("<8I", d, p)); p += 36 + (28 if tipo_lod == 2 else 0)
        p += 1 + 4 * d[p]                                                   # hashes de UV
        if ver >= 16:
            p += 1 + 4 * d[p] + 4; p += 1 + 4 * d[p]                        # colores, desconocido, divisores
        else:
            p += 4; p += 1 + 4 * d[p]
        paso = struct.unpack_from("<H", d, p)[0]; p += 4 + (20 if ver == 17 else 16)
        if not ni or paso not in (16, 24): continue
        nv, ntri, tam_a, off_v, _, off_t, _, _ = lods[0]
        ext = b"".join(d[l[6]:l[6] + l[7]] for l in reversed(lods))
        r = np.frombuffer(ext, np.uint8, nv * paso, off_v).reshape(nv, paso)
        q = np.frombuffer(r[:, :8].tobytes(), "<i2").reshape(nv, 4).astype(float); v = q[:, :3] / 32767.0 * q[:, 3:4]
        k = (paso - 8) // 2; w = np.zeros((nv, 8)); s = np.zeros((nv, 8), int); w[:, :k] = r[:, 8:8 + k] / 255.0; s[:, :k] = r[:, 8 + k:8 + 2 * k]
        s = np.where(w > 0, s, 0)
        ancho = "<u4" if tam_a == off_t // 4 else "<u2"
        tri = np.frombuffer(ext, ancho, ntri, off_t).astype(int).reshape(-1, 3)
        slot_hueso = np.array([b for _, b in infl]); inv = {int(b): m.astype(float) for m, b in infl}
        mallas[nombre] = {"v": v, "w": w, "hueso": slot_hueso[s], "tri": tri, "inv": inv}
    return {"huesos": huesos, "mallas": mallas}


def cargar() -> dict:
    """Une las piezas del soldado. -> {v, w, p (indice de paleta n x 8), tri, color (m x 3), paleta [(hueso, inversa)], extra (huesos propios)}."""
    paleta = []; indice = {}; V = []; W = []; Pa = []; T = []; Col = []; extra = []; base = 0
    for path, usar, color in PIEZAS:
        if not path.exists(): continue
        f = leer(path); nodos = DR.leer_mmb(path); nombres = f["huesos"]
        extra += [(n[0], n[1], n[2], nombres[n[3]] if n[3] >= 0 else None) for n in nodos]
        for nm in usar:
            m = f["mallas"].get(nm)
            if m is None: continue
            Col.append(_colorear(nombres, m, m["tri"], color))
            usados, tri = np.unique(m["tri"], return_inverse=True); tri = tri.reshape(-1, 3)
            lut = np.zeros(len(nombres), int)
            for b, inv in m["inv"].items():
                clave = (nombres[b], inv.round(4).tobytes())
                if clave not in indice: indice[clave] = len(paleta); paleta.append((nombres[b], inv))
                lut[b] = indice[clave]
            V.append(m["v"][usados]); W.append(m["w"][usados]); Pa.append(lut[m["hueso"][usados]])
            T.append(tri + base); base += len(usados)
    if not V: raise ValueError("no hay ninguna malla extraida")
    v, w, p = np.concatenate(V), np.concatenate(W), np.concatenate(Pa)
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    usados, p = np.unique(np.where(w > 0, p, p[:, :1]), return_inverse=True)
    return {"v": v, "w": w, "p": p.reshape(len(v), 8), "tri": np.concatenate(T), "color": np.concatenate(Col), "paleta": [paleta[i] for i in usados], "extra": extra}


def matrices_piel(malla: dict, esq, G: np.ndarray, P: np.ndarray) -> np.ndarray:
    """-> n x paleta x 3 x 4 (columna): posado = M[:, :3] @ v_reposo + M[:, 3]."""
    out = np.empty((len(G), len(malla["paleta"]), 3, 4))
    for k, (nombre, inv) in enumerate(malla["paleta"]):
        i = esq.indice[nombre]
        out[:, k, :, :3] = G[:, i] @ inv[:3, :3].T; out[:, k, :, 3] = P[:, i] + G[:, i] @ inv[3, :3]
    return out


def deformar(malla: dict, M: np.ndarray) -> np.ndarray:
    """M: paleta x 3 x 4 de un fotograma -> vertices posados."""
    Mv = np.einsum("vk,vkij->vij", malla["w"], M[malla["p"]])
    return np.einsum("vij,vj->vi", Mv[:, :, :3], malla["v"]) + Mv[:, :, 3]
