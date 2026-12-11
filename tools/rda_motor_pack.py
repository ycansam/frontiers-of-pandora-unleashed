"""Paquete del motor de pose Dunia (Fase 0): TODOS los clips llevan los huesos Dunia como rotacion CONST (valor inicial = fotograma 0 del flujo de reposo)
y la DLL (runtime/dll/rda_motor.c) los reescribe. Conserva segmentos (acl13_trans); nunca encode_raw.
  python -I tools/rda_poses.py && python -I tools/rda_motor_pack.py
Salida: work/rda_motor.bin (RDAC), work/rda_motor.idx, work/rda_motor_huesos.txt, work/rda_motor_cobertura.csv.
.idx: b"RDPM", u32 nclips; por clip: u8 espejo, u8 0, u16 n; n x {u16 hueso (linea de rda_motor_huesos.txt), u8 tipo (0 rot, 1 tra), u8 nfloats (3|4),
u32 offset relativo al inicio del bloque ACL}. Traslacion de C_pelvis: X/Z originales muestra a muestra (el juego descuenta el avance del clip),
Y = altura de la pelvis RDA en reposo (alturas_pelvis); pista animada -> raw conservando segmentos, const -> solo Y, default -> sin tocar.
Sin entradas tipo 1: la Y queda fija en el paquete."""
from __future__ import annotations
import csv, json, os, struct, sys
import numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A, acl13, acl13_trans as T  # noqa: E402
import rda_v1_chequeo as C  # noqa: E402
from rda_dinamico import offsets  # noqa: E402
import rda_poses as P  # noqa: E402
import rda_portadores as RP  # noqa: E402
import rda_pelvis_fk as PF  # noqa: E402
import rda_animdatas as AD  # noqa: E402
import dunia_retarget as DR  # noqa: E402
from creationkit import bv2  # noqa: E402
REPOSO = "blue/baked/snowdrop/animation/tppl_ar_st_idle_01.anim"
OBJ = set(DR.MAPA.values()) | set(DR.RELLENO_TORSO) | set(DR.RELLENO_BRAZOS)
EXCL = P.EXCL


def espejos() -> dict:
    data = AD.SRC.read_bytes(); doc = bv2.parse(data); S = bv2.strings(data); tail = bytes(doc.tail); out = {}
    for toks in AD.entries(tail, S):
        i = AD.clip_idx(tail, toks[0])
        if i is None or i >= len(S) or not S[i].lower().endswith(".anim"): continue
        k = S[i].lower().rsplit("/", 1)[-1]; out[k] = out.get(k, 0) or int(tail[toks[5]] == 0x1c)
    return out


NOMBRE = os.environ.get("RDA_PACK_NOMBRE", "rda_motor")          # tools/rda_soldado_pack.py cambia entrada y salida
def main() -> None:
    hs, fl = RP.leer_poses(); mapa = json.loads(P.OUT_JSON.read_text(encoding="utf8"))
    f = mapa["clips"][REPOSO]; q0 = {}
    for k, h in enumerate(hs):
        q = fl[f][2][k * 4:k * 4 + 4]
        if q[3] > 0.0 and h in OBJ and not EXCL.search(h): q0[h] = P.q_pos(q)
    huesos = [h for h in hs if h in q0]; hid = {h: i for i, h in enumerate(huesos)}
    (ROOT / "work" / "rda_motor_huesos.txt").write_text("\n".join(huesos) + "\n", encoding="utf8")
    nombres_f = list(q0); yrep = PF.alturas_pelvis(nombres_f, [[q0[n]] for n in nombres_f], 1, False)
    if not yrep: raise SystemExit("sin altura de reposo de la pelvis: faltan huesos de pierna en la pose")
    yrep = yrep[0]
    # arma en la mano derecha (C_weaponMain cuelga de C_spine_04): valor inicial = FK de la pose de reposo + agarre medido en los clips de fusil.
    # La DLL lo recalcula cada fotograma (rda_motor.c, mismas constantes). Con el arma donde esta la mano, el IK de manos deja de tirar.
    R = np.eye(3); pa = np.zeros(3)
    for h, tr in (("R_shoulder", (0.02379, 0.06197, -0.01676)), ("R_upperArm", (0.14164, 0, 0)), ("R_lowerArm", (0.29961, 0, 0)), ("R_hand", (0.27651, 0, 0))):
        pa = pa + R @ np.array(tr); R = R @ DR.q2m(q0[h])
    arma_p = tuple(float(x) for x in pa + R @ np.array((0.136, 0.011, -0.075)))
    arma_q = tuple(float(x) for x in DR.m2q(R @ DR.q2m((-0.549, 0.4195, -0.560, 0.457))))
    if arma_q[3] < 0: arma_q = tuple(-x for x in arma_q)
    mir = espejos(); blob = bytearray(); idx = bytearray(); n = 0; fallos = []; mal = []; filas = []; tot_ent = 0; conv = 0
    pel = {"anim": 0, "const": 0, "default": 0}; pel_xz = 0.0; pel_y = 0.0; pel_m = 0
    for ruta, off, data in C.paquete(Path(os.environ.get("RDA_PACK_IN") or ROOT / "work" / "rda_clips_humanos.bin")):
        blk = data[off:]; ents = []; esp = mir.get(ruta.lower().rsplit("/", 1)[-1], 0); falta = []
        try:
            clip = A.parse(data); b0 = clip.parts[0].acl; blq = bytes(clip.data)[b0:b0 + struct.unpack_from("<I", bytes(clip.data), b0)[0]]
            dec = acl13.decode(clip); nm = dec["nombres"]; N = dec["muestras"]; D = T.parse(blq, clip)
            falta = sorted(h for h in huesos if h not in nm); esp_v = {}
            for b, h in enumerate(nm):
                if h not in hid: continue
                q = (0.0, 0.0, 0.0, 1.0) if "_add" in ruta.lower() else q0[h]     # aditivos: neutros (se suman encima; con la pose completa la duplicaban)
                v = (*T._saneado(q), q[3]) if D.rfmt != 0 else q
                t = dec["tipo_rot"][b]; esp_v[b] = q
                if t == "anim": T.a_const(D, [(b, 0)], v)
                elif t == "default": T.default_a_const(D, [(b, 0)], v)
                else: T.fijar_consts(D, {(b, 0): v})
            pb_ = nm.index("C_pelvis") if "C_pelvis" in nm else None
            tp = dec["tipo_tra"][pb_] if pb_ is not None else None
            if tp == "anim":                       # X/Z originales (el juego descuenta el avance del clip); solo cambia la Y
                tra = list(dec["tra"]); tra[pb_] = [(v[0], yrep, v[2]) for v in dec["tra"][pb_]]
                T.a_raw(D, [(pb_, 1)], {"rot": dec["rot"], "tra": tra})
            elif tp == "const":
                v = struct.unpack("<3f", D.consts[(pb_, 1)]); T.fijar_consts(D, {(pb_, 1): (v[0], yrep, v[2])})
            bw = nm.index("C_weaponMain") if "C_weaponMain" in nm and "_add" not in ruta.lower() else None
            if bw is not None:
                va = (*T._saneado(arma_q), arma_q[3]) if D.rfmt != 0 else arma_q
                if dec["tipo_rot"][bw] == "anim": T.a_const(D, [(bw, 0)], va)
                elif dec["tipo_rot"][bw] == "default": T.default_a_const(D, [(bw, 0)], va)
                else: T.fijar_consts(D, {(bw, 0): va})
                if dec["tipo_tra"][bw] == "anim": T.a_const(D, [(bw, 1)], arma_p)
                elif dec["tipo_tra"][bw] == "default": T.default_a_const(D, [(bw, 1)], arma_p)
                else: T.fijar_consts(D, {(bw, 1): arma_p})
            nb = T.build(D); o = offsets(nb); nf = 3 if o["rfmt"] != 0 else 4; dec2 = acl13.redecode(clip, nb); bien = True
            if struct.unpack_from("<I", nb, 8)[0] != 0xac10ac10 or dec2["huesos"] != dec["huesos"] or dec2["muestras"] != N or dec2["segmentos"] != dec["segmentos"]:
                mal.append((ruta, "-", "cabecera")); bien = False
            for b, q in esp_v.items():
                at = o["rot"].get(b)
                if at is None or dec2["tipo_rot"][b] != "const": mal.append((ruta, nm[b], "tipo")); bien = False; continue
                got = struct.unpack_from(f"<{nf}f", nb, at); ex = (*T._saneado(q),) if nf == 3 else q
                if max(abs(got[i] - ex[i]) for i in range(nf)) > 1e-6 or acl13.ang(dec2["rot"][b][0], q) > 0.05: mal.append((ruta, nm[b], "valor")); bien = False; continue
                ents.append((hid[nm[b]], 0, nf, at))
            if bw is not None:
                ar, at_ = o["rot"].get(bw), o["tra"].get(bw)
                if ar is None or at_ is None or acl13.ang(dec2["rot"][bw][0], arma_q) > 0.05 or max(abs(x - y) for x, y in zip(dec2["tra"][bw][0], arma_p)) > 1e-5:
                    mal.append((ruta, "C_weaponMain", "arma")); bien = False
                else:
                    ents.append((0, 2, nf, ar)); ents.append((0, 3, 3, at_))
            for b in range(len(nm)):
                if b == bw: continue
                if b not in esp_v and (dec2["tipo_rot"][b] != dec["tipo_rot"][b] or dec2["rot"][b] != dec["rot"][b]): mal.append((ruta, nm[b], "rot ajena")); bien = False
                if b == pb_ and tp != "default": continue
                if dec2["tipo_tra"][b] != dec["tipo_tra"][b] or dec2["tra"][b] != dec["tra"][b]: mal.append((ruta, nm[b], "tra ajena")); bien = False
            if tp is not None:
                pel[tp] += 1
                if tp != "default":
                    a0, a1 = dec["tra"][pb_], dec2["tra"][pb_]
                    exz = max(max(abs(a[0] - b[0]), abs(a[2] - b[2])) for a, b in zip(a0, a1)); ey = max(abs(b[1] - yrep) for b in a1)
                    pel_xz = max(pel_xz, exz); pel_y = max(pel_y, ey); pel_m += len(a1)
                    if len(a0) != N or len(a1) != N or dec2["tipo_tra"][pb_] != tp or not exz < 1e-5 or not ey < 1e-5: mal.append((ruta, "C_pelvis", "tra pelvis")); bien = False
            if bien and ents and "_add" in ruta.lower(): blk = nb; conv += 1; ents = []
            elif bien and ents: blk = nb; conv += 1; tot_ent += len(ents)
            else: ents = []
        except Exception as e:
            fallos.append((ruta, repr(e)[:80])); ents = []
        filas.append((ruta.rsplit("/", 1)[-1], len(ents), ";".join(falta), int("_add" in ruta.lower()), esp))
        idx += struct.pack("<BBH", esp, 0, len(ents)) + b"".join(struct.pack("<HBBI", k, t, nf, at) for k, t, nf, at in ents)
        pb = ruta.encode("latin-1"); base = 8 + len(blob) + 2 + len(pb) + 8; pad = (-base) % 16
        payload = bytes(pad) + blk
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
    (ROOT / "work" / f"{NOMBRE}.bin").write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
    (ROOT / "work" / f"{NOMBRE}.idx").write_bytes(b"RDPM" + struct.pack("<I", n) + bytes(idx))
    with open(ROOT / "work" / f"{NOMBRE}_cobertura.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh); w.writerow(["clip", "entradas", "huesos_dunia_que_faltan_en_NAME", "es_add", "IsMirror"]); w.writerows(filas)
    print(f"{n} clips; {conv} convertidos, {tot_ent} entradas; huesos motor {len(huesos)}; fallos de codificacion {len(fallos)}; "
          f"fallos de validacion {len(mal)}")
    print(f"pelvis: Y={yrep:.5f}; clips anim/const/default {pel['anim']}/{pel['const']}/{pel['default']}; {pel_m} muestras; error max X/Z {pel_xz:.2e}, Y {pel_y:.2e}")
    for x in fallos[:10]: print("  fallo", x)
    for x in mal[:10]: print("  validacion", x)
    faltan = {}
    for r in filas:
        for h in filter(None, r[2].split(";")): faltan[h] = faltan.get(h, 0) + 1
    print("huesos que faltan en NAME (n clips):", faltan)
    print("espejo=1:", sum(1 for r in filas if r[4] == 1), "es_add:", sum(r[3] for r in filas), "sin entradas:", sum(1 for r in filas if r[1] == 0))
    mal2 = 0; d = (ROOT / "work" / f"{NOMBRE}.bin").read_bytes(); p = 8
    for _ in range(n):
        lr = struct.unpack_from("<H", d, p)[0]; p += 2 + lr; o2, ln = struct.unpack_from("<II", d, p)
        if (p + 8 + o2) % 16 or struct.unpack_from("<I", d, p + 8 + o2 + 8)[0] != 0xac10ac10: mal2 += 1
        p += 8 + ln
    print(f"verificacion del paquete: firma/alineacion mal en {mal2}")


if __name__ == "__main__":
    main()
