"""Medidas (solo lectura) de la mano RDA: animsys instalado, jerarquia de dedos en clips Na'vi, mapeo del pulgar, pistas twist/driver/expand, offsets de arma,
y error de la pose humana (flujos del motor) frente a Dunia: muneca, nudillos, puntas, dedos, palma, manos.
  python -I tools/rda_manos_medir.py [V1 V2 V3 V4 V5 V6 M]      (sin argumentos: todo)"""
from __future__ import annotations
import glob, json, math, struct, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as DR  # noqa: E402
import animclip as A, acl13  # noqa: E402
from creationkit import bv2  # noqa: E402
ANIM = ROOT / "work/originals/blue/baked/snowdrop/animation"
OUT = ROOT / "mods/rda_animsys/out/baked_animsys/blue/animation/rda_jugador_animsystem.manimsysbin"
SI, SN, DI, C = DR.SI, DR.SN, DR.DI, DR.modelo()["C"]
unit = lambda v: v / (np.linalg.norm(v) or 1.0)
ang = lambda a, b: math.degrees(math.acos(max(-1, min(1, float(unit(a) @ unit(b))))))


def prnt(data):
    at = data.find(b"PRNT"); n = struct.unpack_from("<I", data, 36)[0]
    return list(struct.unpack_from(f"<{n}H", data, at + 4))


def v1():
    print("== V1 animsys instalado:", OUT.relative_to(ROOT))
    d = OUT.read_bytes(); S = bv2.strings(d)
    hits = [s for s in S if "skelsuit_human_master" in s.lower() or "skeleton_master" in s.lower()]
    print("  cadenas de maestro en el animsys:", hits)
    print("  'vh_skelSuit_human_master_Skeleton' presente:", any("vh_skelsuit_human_master_skeleton" in s.lower() for s in S))
    mj = json.loads((ROOT / "mods/rda_animsys/mod.json").read_text(encoding="utf8"))
    print("  mod.json: clave files =", mj.get("files"))
    rep = [o for p in mj["patches"] for o in p["ops"] if "master" in json.dumps(o).lower()]
    print("  mod.json: replace del maestro Player_Third_Person_Skeleton_Master ->", rep or "NO")
    return S


def v2(S):
    print("== V2 huesos del dedo anular/ThumbBase en el esqueleto/Bones del animsys")
    from animsys_skel import Bones
    B = Bones(OUT.read_bytes()); B.align(A.skeleton((ROOT / "work/originals/blue/baked/characterart/player/body/male/p_body_01_m/p_body_01_m.mmb").read_bytes()))
    nb = set(n for n in B.names if n)
    for n in ("L_fingerRing_01", "L_fingerRingBase_01", "L_fingerThumbBase_01", "L_fingerThumb_01", "L_fingerMiddle_01"):
        print(f"  {n:24s} en Bones: {n in nb!s:5}  en cadenas: {n in S}")
    print("  huesos del bloque:", len(nb), "; con 'Ring':", sorted(n for n in nb if "Ring" in n)[:6])


def v3():
    print("== V3 padres en PRNT de tppl_ar_st_idle_01.anim")
    d = (ANIM / "tppl_ar_st_idle_01.anim").read_bytes(); c = A.parse(d); nm = c.parts[0].names; pr = prnt(d)
    for n in ("L_fingerThumb_01", "L_fingerThumb_02", "L_fingerIndex_01", "L_fingerMiddle_01", "L_fingerPinky_01", "L_fingerRing_01", "L_fingerThumbBase_01"):
        if n in nm:
            p = pr[nm.index(n)]; print(f"  {n:20s} padre = {nm[p] if p < len(nm) else p}")
        else: print(f"  {n:20s} (no existe en el clip)")


def marco_mano(P, h, i, m, p):
    """Marco de mano a partir de 4 puntos: eje a = muneca->Middle; b = Index-Pinky ortogonalizado; c = a x b."""
    a = unit(P[m] - P[h]); b = P[i] - P[p]; b = unit(b - (b @ a) * a); return np.stack([a, b, np.cross(a, b)], 1)


def v4():
    print("== V4 pulgar: origen en el marco de la mano, normalizado por |muneca->Middle01| (marco: a=Middle, b=Index-Pinky)")
    M = DR.modelo(); res = {}
    for s in "LR":
        pd = {n: C @ M["pd"][DI[f"{s} {n}"]] for n in ("Hand", "Index01", "Middle01", "Pinky01", "Thumb01", "Thumb02", "Thumb03", "Ring01")}
        ph = {n: M["ps"][SI[f"{s}_{n}"]] for n in ("hand", "fingerIndex_01", "fingerMiddle_01", "fingerPinky_01", "fingerThumbBase_01", "fingerThumb_01", "fingerThumb_02", "fingerThumb_target", "fingerIndexBase_01", "fingerRing_01", "fingerMiddleBase_01")}
        Fd = marco_mano(pd, "Hand", "Index01", "Middle01", "Pinky01"); Fh = marco_mano(ph, "hand", "fingerIndex_01", "fingerMiddle_01", "fingerPinky_01")
        ld = np.linalg.norm(pd["Middle01"] - pd["Hand"]); lh = np.linalg.norm(ph["fingerMiddle_01"] - ph["hand"])
        print(f" [{s}] |mano->Middle01| Dunia {ld*100:.2f} cm, humano {lh*100:.2f} cm (x{lh/ld:.3f})")
        co = lambda P, F, n, l, o: (F.T @ (P[n] - P[o])) / l
        tab = [("Dunia Thumb01", co(pd, Fd, "Thumb01", ld, "Hand")), ("Dunia Thumb02", co(pd, Fd, "Thumb02", ld, "Hand")), ("Dunia Thumb03", co(pd, Fd, "Thumb03", ld, "Hand")),
               ("humano ThumbBase_01", co(ph, Fh, "fingerThumbBase_01", lh, "hand")), ("humano Thumb_01", co(ph, Fh, "fingerThumb_01", lh, "hand")),
               ("humano Thumb_02", co(ph, Fh, "fingerThumb_02", lh, "hand")), ("humano Thumb_target", co(ph, Fh, "fingerThumb_target", lh, "hand")),
               ("Dunia Index01", co(pd, Fd, "Index01", ld, "Hand")), ("humano IndexBase_01", co(ph, Fh, "fingerIndexBase_01", lh, "hand")), ("humano Index_01", co(ph, Fh, "fingerIndex_01", lh, "hand"))]
        for n, v in tab: print(f"    {n:22s} a={v[0]:+.3f} b={v[1]:+.3f} c={v[2]:+.3f}")
        dp = lambda P, a, b: np.linalg.norm(P[b] - P[a])
        sd = {n: np.linalg.norm(DR.D_POS[DI[f"{s} {n}"]]) for n in ("Thumb01", "Thumb02", "Thumb03")}
        sh = {n: np.linalg.norm(DR.S_POS[SI[f"{s}_{n}"]]) for n in ("fingerThumbBase_01", "fingerThumb_01", "fingerThumb_02", "fingerThumb_target")}
        print("    |D_POS| Thumb01/02/03 (cm, norm. Middle01): " + " ".join(f"{k}={v*100:.2f}({v/ld:.3f})" for k, v in sd.items()))
        print("    |S_POS| ThumbBase/Thumb_01/_02/target:      " + " ".join(f"{k.replace('finger','')}={v*100:.2f}({v/lh:.3f})" for k, v in sh.items()))
        d0 = [t[1] for t in tab[:3]]; h0 = [t[1] for t in tab[3:7]]
        errA = [np.linalg.norm(d0[0] - h0[1]), np.linalg.norm(d0[1] - h0[2])]
        errB = [np.linalg.norm(d0[0] - h0[0]), np.linalg.norm(d0[1] - h0[1]), np.linalg.norm(d0[2] - h0[2])]
        print(f"    mapeo actual (T01->T_01, T02->T_02): dist. coord. norm. {errA[0]:.3f}, {errA[1]:.3f} | alternativo (T01->Base, T02->T_01, T03->T_02): {errB[0]:.3f}, {errB[1]:.3f}, {errB[2]:.3f}")
        res[s] = (errA, errB)
    return res


TW = ("twist", "driver", "expand")


def v5():
    print("== V5 pistas twist/driver/expand (tipo_rot) y rango")
    for f in ("tppl_ar_st_idle_01", "tppl_ar_st_jog_h0_01", "tppl_ar_st_sprint_01"):
        p = ANIM / f"{f}.anim"
        if not p.exists(): print("  falta", f); continue
        dec = acl13.decode(A.parse(p.read_bytes())); cnt = {}; rg = []
        for b, n in enumerate(dec["nombres"]):
            if not any(k in n for k in TW): continue
            t = dec["tipo_rot"][b]; cnt[t] = cnt.get(t, 0) + 1
            if t == "anim":
                q0 = DR.q2m(dec["rot"][b][0]); mx = max(DR.ang_m(q0, DR.q2m(q)) for q in dec["rot"][b]); rg.append((mx, n))
        print(f"  {f}: {len(dec['nombres'])} pistas, {sum(cnt.values())} twist/driver/expand -> {cnt}")
        if rg: rg.sort(reverse=True); print(f"    rango rot anim: max {rg[0][0]:.2f} grados ({rg[0][1]}); {len(rg)} pistas; >1 grado: {sum(1 for r in rg if r[0] > 1)}; ej. {[(n, round(a, 1)) for a, n in rg[:5]]}")


def fk_clip(dec, s):
    nm = {n: i for i, n in enumerate(dec["nombres"])}; n = len(SN); G = [None] * n; P = [None] * n
    def go(i):
        if G[i] is not None: return
        k = nm.get(SN[i]); R = DR.q2m(dec["rot"][k][s]) if k is not None else DR.S_REST_R[i]; t = np.array(dec["tra"][k][s]) if k is not None else DR.S_POS[i]
        p = DR.SPAR[i]
        if p < 0: G[i] = R; P[i] = t; return
        go(p); G[i] = G[p] @ R; P[i] = P[p] + G[p] @ t
    for i in range(n): go(i)
    return G, P


def v6():
    print("== V6 FK de clips tppl_ar_*: desviacion tipica del offset relativo (cm, grados)")
    pares = [("R_hand", "C_weaponMain"), ("L_hand", "L_weaponAttachmentHand"), ("R_hand", "R_handWeapon")]; acc = {p: [] for p in pares}
    for f in sorted(glob.glob(str(ANIM / "tppl_ar_*.anim"))):
        try: dec = acl13.decode(A.parse(Path(f).read_bytes()))
        except Exception as e: continue
        N = dec["muestras"]; idx = sorted(set(np.linspace(0, N - 1, min(N, 24)).astype(int)))
        rel = {p: [] for p in pares}
        for s in idx:
            G, P = fk_clip(dec, s)
            for a, b in pares: rel[(a, b)].append((G[SI[a]].T @ G[SI[b]], G[SI[a]].T @ (P[SI[b]] - P[SI[a]])))
        row = []
        for p in pares:
            Rs = [r for r, _ in rel[p]]; ts = np.array([t for _, t in rel[p]]); sd = float(np.sqrt(ts.var(0).sum())) * 100
            Rm = sum(Rs) / len(Rs); u, _, vt = np.linalg.svd(Rm); Rm = u @ vt; ds = [DR.ang_m(Rm, r) for r in Rs]; sg = math.sqrt(sum(d * d for d in ds) / len(ds))
            acc[p].append((sd, sg, float(np.linalg.norm(ts.mean(0))) * 100)); row.append(f"{sd:5.2f}cm {sg:5.1f}deg")
        print(f"  {Path(f).stem:34s} N={N:3d} | " + " | ".join(row))
    for p in pares:
        a = np.array(acc[p]); print(f"  RESUMEN {p[0]}->{p[1]}: desv. pos mediana {np.median(a[:,0]):.2f} cm (max {a[:,0].max():.2f}), desv. rot mediana {np.median(a[:,1]):.1f} grados (max {a[:,1].max():.1f}), |offset medio| {np.median(a[:,2]):.1f} cm; clips {len(a)}")


FLUJOS = [("idle aimmid stdissue", "idle/corp_idle_+000_lowbody_stdissue_safe.mab", "idle/corp_idle_+000_upbody_aimmid_stdissue.mab"),
          ("idle safemid stdissue", "idle/corp_idle_+000_lowbody_stdissue_safe.mab", "idle/corp_idle_+000_upbody_safemid_stdissue.mab"),
          ("idle nowep", "idle/corp_idle_+000_lowbody_nowep.mab", None)]
DEDOS = ("Index", "Middle", "Ring", "Pinky")


def medir_flujo(low, up, k_forzada=None, mapa_pulgar="actual"):
    fu = DR.fuente(low, up, "todo"); freq, N, rotd = DR.muestrear(low, up); out = []
    kk = None
    for s in sorted({0, N // 2}):
        Ph = DR.posiciones_snowdrop(fu, s); Pd = DR.posiciones_dunia(rotd, s); pel = Pd[DI["Pelvis"]]
        pd = lambda n: C @ (Pd[DI[n]] - pel)
        r = {}
        for sd in "LR":
            sh = sd
            arm_d = np.linalg.norm(pd(f"{sd} Forearm") - pd(f"{sd} UpperArm")) + np.linalg.norm(pd(f"{sd} Hand") - pd(f"{sd} Forearm"))
            arm_h = np.linalg.norm(DR.S_POS[SI[f"{sh}_lowerArm"]]) + np.linalg.norm(DR.S_POS[SI[f"{sh}_hand"]]); k = arm_h / arm_d if k_forzada is None else k_forzada; r["k"] = k
            h = lambda n: Ph[f"{sh}_{n}"]
            for esc, kf in (("sin", 1.0), ("esc", k)):
                wr_d = kf * (pd(f"{sd} Hand") - pd(f"{sd} UpperArm")); wr_h = h("hand") - h("upperArm"); r[(sd, esc, "muneca")] = np.linalg.norm(wr_d - wr_h) * 100
                for j, fn in enumerate(DEDOS):
                    kd = kf * (pd(f"{sd} {fn}01") - pd(f"{sd} Hand")); kh = h(f"finger{fn}_01") - h("hand"); r[(sd, esc, f"nudillo {fn}")] = np.linalg.norm(kd - kh) * 100
                    td = kf * (pd(f"{sd} {fn}03") - pd(f"{sd} Hand")); th = h(f"finger{fn}_03") - h("hand"); r[(sd, esc, f"punta {fn}")] = np.linalg.norm(td - th) * 100
                tm = {"actual": (("Thumb01", "fingerThumb_01"), ("Thumb02", "fingerThumb_02")), "alt": (("Thumb02", "fingerThumb_01"), ("Thumb03", "fingerThumb_02"))}[mapa_pulgar]
                for dn, hn in tm:
                    tdv = kf * (pd(f"{sd} {dn}") - pd(f"{sd} Hand")); thv = h(hn) - h("hand"); r[(sd, esc, f"pulgar {dn}")] = np.linalg.norm(tdv - thv) * 100
            for fn in DEDOS:                                          # angulos de segmento (independientes de escala)
                for a, b, an, bn in (("01", "02", "01", "02"), ("02", "03", "02", "03")):
                    vd = pd(f"{sd} {fn}{b}") - pd(f"{sd} {fn}{a}"); vh = h(f"finger{fn}_{bn}") - h(f"finger{fn}_{an}"); r[(sd, "ang", f"seg {fn}{a}-{b}")] = ang(vd, vh)
            tm2 = (("Thumb01", "Thumb02", "fingerThumb_01", "fingerThumb_02"),) if mapa_pulgar == "actual" else (("Thumb02", "Thumb03", "fingerThumb_01", "fingerThumb_02"),)
            for a, b, an, bn in tm2: r[(sd, "ang", "seg pulgar")] = ang(pd(f"{sd} {b}") - pd(f"{sd} {a}"), h(bn) - h(an))
            nd = np.cross(pd(f"{sd} Index01") - pd(f"{sd} Pinky01"), pd(f"{sd} Middle01") - pd(f"{sd} Hand")); nh = np.cross(h("fingerIndex_01") - h("fingerPinky_01"), h("fingerMiddle_01") - h("hand"))
            r[(sd, "ang", "normal palma")] = ang(nd, nh)
            r[(sd, "ang", "mano->Middle01")] = ang(pd(f"{sd} Middle01") - pd(f"{sd} Hand"), h("fingerMiddle_01") - h("hand"))
        dd = np.linalg.norm(pd("L Hand") - pd("R Hand")); dh = np.linalg.norm(Ph["L_hand"] - Ph["R_hand"]); k = r["k"]
        r[("x", "sin", "dist manos")] = abs(dd - dh) * 100; r[("x", "esc", "dist manos")] = abs(k * dd - dh) * 100; r["dist"] = (dd * 100, dh * 100)
        out.append(r)
    return out


def medidas(mapa_pulgar="actual", titulo=""):
    print(f"== M medidas offline FK humana vs Dunia (pulgar: {mapa_pulgar}) {titulo}")
    for nom, lo, up in FLUJOS:
        rs = medir_flujo(lo, up, mapa_pulgar=mapa_pulgar); keys = [k for k in rs[0] if isinstance(k, tuple)]
        avg = {k: float(np.mean([r[k] for r in rs])) for k in keys}
        print(f" -- {nom}  (k={rs[0]['k']:.3f}; dist manos Dunia/humano {rs[0]['dist'][0]:.1f}/{rs[0]['dist'][1]:.1f} cm)")
        def fila(lab, ks, umbral, un):
            vals = [avg[k] for k in ks if k in avg]
            if vals: print(f"    {lab:34s} media {np.mean(vals):6.2f}{un}  max {max(vals):6.2f}{un}  umbral {umbral}{un}  {'OK' if max(vals) < umbral else 'FUERA'}")
        for esc in ("sin", "esc"):
            for sd in "LR":
                lab = f"[{sd} {esc}]"
                fila(f"{lab} muneca vs hombro", [(sd, esc, "muneca")], 2, "cm")
                fila(f"{lab} nudillos (4)", [(sd, esc, f"nudillo {f}") for f in DEDOS], 2, "cm")
                fila(f"{lab} puntas dedos (4)", [(sd, esc, f"punta {f}") for f in DEDOS], 2, "cm")
                fila(f"{lab} pulgar", [k for k in avg if k[0] == sd and k[1] == esc and "pulgar" in k[2]], 2, "cm")
            fila(f"[{esc}] distancia entre manos", [("x", esc, "dist manos")], 3, "cm")
        for sd in "LR":
            fila(f"[{sd}] segmentos de dedo (8)", [(sd, "ang", f"seg {f}{a}-{b}") for f in DEDOS for a, b in (("01", "02"), ("02", "03"))], 5, "deg")
            fila(f"[{sd}] segmento pulgar", [(sd, "ang", "seg pulgar")], 5, "deg")
            fila(f"[{sd}] normal de palma", [(sd, "ang", "normal palma")], 8, "deg")
            fila(f"[{sd}] direccion mano->Middle01", [(sd, "ang", "mano->Middle01")], 5, "deg")


if __name__ == "__main__":
    ar = [a.upper() for a in sys.argv[1:] if not a.startswith("--")] or ["V1", "V2", "V3", "V4", "V5", "V6", "M"]
    S = v1() if "V1" in ar else None
    if "V2" in ar: v2(S or bv2.strings(OUT.read_bytes()))
    if "V3" in ar: v3()
    if "V4" in ar: v4()
    if "V5" in ar: v5()
    if "V6" in ar: v6()
    if "M" in ar:
        medidas("actual")
        if "--alt" in sys.argv: medidas("alt")
