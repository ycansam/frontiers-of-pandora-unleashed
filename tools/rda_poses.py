"""Flujos de pose RDA (Avatar: The Game) para los clips portadores (familias estaticas) -> work/rda_poses.bin ("RDPS") + work/rda_poses_clips.json.
  python -I tools/rda_poses.py
RDPS: u32 version=1, u32 nhuesos + nombres (u16 len + bytes), u32 nflujos; por flujo: nombre (u16+bytes), float fps, u32 nframes,
nframes x nhuesos x 4 float (xyzw, w>=0; w=0 -> sin dato, la DLL no escribe ese hueso). Los flujos sin bucle llevan el fotograma 0 repetido al final.
Respeta los huesos de la regla de la familia (todo|arriba). Flujo por (lowbody, upbody, huesos, modo, giro)."""
from __future__ import annotations
import csv, json, re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rda_trasplante as T  # noqa: E402
import rda_v1_chequeo as C  # noqa: E402
import dunia_retarget as DR  # noqa: E402
FAMILIAS = ("reposo", "reposo arma", "apuntar", "fidget")
LOCO = re.compile(r"walk|jog|run|sprint|strafe|jump|fall|land|slide|dodge|roll|climb|swim|glide|dive|lope|mount|vault|mantle|turn_360|surface")
EXCL = re.compile(r"^(CameraMarker|C_weaponMain|L_handWeapon|R_handWeapon)$|weaponAttachment")
HUESOS_FAMILIA = {"reposo": "todo", "reposo arma": "todo", "apuntar": "todo", "fidget": "todo"}  # piernas y pelvis (solo rotacion) incluidas
FLUJO_DE = {"fidget": "reposo"}                                                                          # fidget comparte flujo (y fase) con reposo
PIERNAS = re.compile(r"^C_pelvis$|_(upperLeg|lowerLeg|foot|toeBase)$")
OUT_BIN = ROOT / "work" / "rda_poses.bin"; OUT_JSON = ROOT / "work" / "rda_poses_clips.json"


def portador(ruta, filas):
    """-> (familia, clave de flujo) o None"""
    nombre = ruta.rsplit("/", 1)[-1].lower(); f = filas.get(ruta.lower())
    if not f or f["familia"] not in FAMILIAS or "_add" in nombre or LOCO.search(nombre): return None
    fam = f["familia"]; base = nombre.rsplit(".", 1)[0]
    s = T.elegir(REGLAS, fam, base, ruta)
    if s is None: return None
    if fam in FLUJO_DE:
        s = T.elegir(REGLAS, FLUJO_DE[fam], base, ruta)
        if s is None: return None
    low, up, hu, modo, giro = s
    return fam, (low, up, HUESOS_FAMILIA.get(fam, hu), modo, giro)


def q_pos(q):
    return tuple(-c for c in q) if q[3] < 0 else tuple(q)


def main() -> None:
    global REGLAS
    REGLAS = T.leer_reglas()
    filas = {r["clip_navi"].lower(): r for r in csv.DictReader(open(ROOT / "work" / "rda_anim_tabla.csv", encoding="utf8"))}
    claves = {}; por_clip = {}; fam_flujos = {}; fam_clips = {}
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        p = portador(ruta, filas)
        if not p: continue
        fam, (low, up, hu, modo, giro) = p; k = (low, up, hu, modo, giro)
        if k not in claves: claves[k] = len(claves)
        por_clip[ruta.lower()] = claves[k]; fam_flujos.setdefault(fam, set()).add(claves[k]); fam_clips[fam] = fam_clips.get(fam, 0) + 1
    flujos = []
    for k in claves:
        low, up, hu, modo, giro = k
        fu = DR.fuente(low, up or None, hu, bucle=(modo == "ciclo"), rumbo=(giro != "angulo"))
        flujos.append((k, fu))
    huesos = []
    for k, fu in flujos:
        for n in fu["nombres"]:
            if n not in huesos and not EXCL.search(n): huesos.append(n)
    out = bytearray(struct.pack("<II", 1, len(huesos)))
    for n in huesos: b = n.encode("latin-1"); out += struct.pack("<H", len(b)) + b
    out += struct.pack("<I", len(flujos))
    for k, fu in flujos:
        nom = "|".join(k).encode("latin-1"); idx = {n: i for i, n in enumerate(fu["nombres"])}; N = fu["muestras"]
        extra = 0 if fu["bucle"] else 1
        out += struct.pack("<H", len(nom)) + nom + struct.pack("<fI", float(fu["frecuencia"]), N + extra)
        for s in range(N + extra):
            for n in huesos:
                j = idx.get(n)
                q = q_pos(fu["rot"][j][s % N]) if j is not None else (0.0, 0.0, 0.0, 0.0)
                out += struct.pack("<4f", *q)
    OUT_BIN.write_bytes(bytes(out)); OUT_JSON.write_text(json.dumps({"huesos": huesos, "clips": por_clip}), encoding="utf8")
    print(f"{len(huesos)} huesos, {len(flujos)} flujos, {len(por_clip)} clips portadores, {len(out)/1e6:.2f} MB")
    for fam in FAMILIAS: print(f"  {fam}: {fam_clips.get(fam, 0)} clips, {len(fam_flujos.get(fam, ()))} flujos")
    for i, (k, fu) in enumerate(flujos): print(f"  flujo {i}: {fu['muestras']} muestras @ {fu['frecuencia']:.1f} Hz, {fu['huesos']} huesos, {k[2]}/{k[3]} {k[0].rsplit('/',1)[-1]} + {k[1].rsplit('/',1)[-1]}")


if __name__ == "__main__":
    main()
