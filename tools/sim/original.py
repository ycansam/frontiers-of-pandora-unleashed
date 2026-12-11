"""La secuencia ORIGINAL de cada transicion, construida solo con los .mab de Avatar: The Game (nada del motor ni de sus flujos):
reposo -> clip de transicion entero a 1x -> ciclo destino (entra en el fotograma que mas se parece al final del clip). La velocidad del
propio clip (perfil de avance) es la entrada que se le da al motor. Los clips se orientan por su rumbo de avance (dunia_retarget)."""
from __future__ import annotations
import math, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as DR  # noqa: E402
import rda_motor_flujos as F  # noqa: E402  (solo medidas sobre los .mab: avance de los ciclos, examen de sentido y altura por FK)
import rda_pelvis_fk as PF  # noqa: E402
HZ = 60
HUESOS = F.HUESOS
ARRIBA = np.array([n in F.UP for n in HUESOS])
_H = {n: i for i, n in enumerate(HUESOS)}
SEGMENTOS = [(f"{l}_{a}", f"{l}_{b}") for l in "LR" for a, b in (("upperLeg", "lowerLeg"), ("lowerLeg", "foot"), ("foot", "toeBase"))]
SEG_COLUMNA = [("C_spine_01", "C_spine_03"), ("C_spine_03", "C_spine_04"), ("C_spine_04", "C_neck_01")]
_cache = {}


def _media(angs):
    return math.degrees(math.atan2(sum(math.sin(math.radians(a)) for a in angs), sum(math.cos(math.radians(a)) for a in angs)))


class Clip:
    def __init__(self, fps, q, y):
        self.fps, self.q, self.y = fps, q, y            # q: N x huesos x 4; y: N alturas de pelvis
        self.n = len(q); self.dur = (self.n - 1) / fps

    def pose(self, u):
        i = int(min(max(u, 0), self.n - 2)); f = min(max(u - i, 0.0), 1.0); a, b = self.q[i], self.q[i + 1]
        b = b * np.where((a * b).sum(1) < 0, -1, 1)[:, None]; x = a + (b - a) * f
        return x / np.linalg.norm(x, axis=1)[:, None], self.y[i] * (1 - f) + self.y[i + 1] * f


def _crudo(ruta, bucle):
    k = (ruta, bucle)
    if k not in _cache:
        fps, N, q = DR.clip_personaje(ruta, HUESOS, bucle); _cache[k] = (fps, N, q)
    fps, N, q = _cache[k]; return fps, N, dict(q)


def _clip(fps, q, N):
    y = PF.alturas_pelvis(HUESOS, [q[n] for n in HUESOS], N, False)
    return Clip(fps, np.array([[q[n][s] for n in HUESOS] for s in range(N)], float), np.array(y, float))


def reposo() -> Clip:
    if "reposo" not in _cache:
        fps, N, q = _crudo("idle/corp_idle_+000_lowbody_stdissue_safe.mab", True)
        _, M, up = _crudo("idle/corp_idle_+000_upbody_safemid_stdissue.mab", True)
        giro = -_media(DR.rumbo_cadera(q["C_pelvis"]))          # parado: caderas de frente
        q["C_pelvis"] = [DR.girar_y(x, giro) for x in q["C_pelvis"]]
        for n in HUESOS:
            if n in F.UP: q[n] = [up[n][min(int(round(s * (M - 1) / (N - 1))), M - 1)] for s in range(N)]
        _cache["reposo"] = _clip(fps, q, N)
    return _cache["reposo"]


def ciclo(marcha, ang=0) -> Clip:
    """Ciclo de una marcha en el rumbo ang: piernas del .mab de ese angulo y tren superior stdissue; .v = velocidad natural."""
    k = ("ciclo", marcha, ang)
    if k not in _cache:
        full = f"sprint/corp_sprint_+000_stdissue.mab" if marcha == "sprint" else f"{marcha}/corp_{marcha}_+000_upbody_safemid_stdissue.mab"
        low = full if ang == 0 else f"{marcha}/lrgwep/corp_{marcha}_{'+' if ang > 0 else '-'}{abs(ang):03d}_lowbody_lrgwep.mab"
        fps, N, q = _crudo(low, True); d = DR.avance_apoyo({n: q[n] for n in DR.SN_PIERNAS})
        giro = DR.envolver(ang - DR.tercio(d, "todo")); q["C_pelvis"] = [DR.girar_y(x, giro) for x in q["C_pelvis"]]
        _, M, up = _crudo(full, True)
        for n in HUESOS:
            if n in F.UP: q[n] = [up[n][int(round(s * (M - 1) / (N - 1))) % (M - 1)] for s in range(N)]
        c = _clip(fps, q, N)
        pp = F.pos_pies({"q": q, "N": N}); ds = F.rellenar(F.avances(pp, list(c.y), ang, True)[0], True)
        c.v = sum(ds) / c.dur; _cache[k] = c
    return _cache[k]


def transicion(ruta, tipo, var, destino, origen=0, completo=False):
    """Clip de transicion orientado y su perfil de velocidad (m/s por intervalo)."""
    k = ("tr", ruta, destino)
    if k not in _cache:
        ok, g0, g1, txt = F.examinar(ruta, tipo, var, destino, origen)
        if not ok: raise ValueError(f"{ruta}: {txt}")
        fps, N, q = _crudo(ruta, False)
        giro = DR.mezcla_rumbo(N, g0, g1, *F.TRAMO_GIRO[tipo]); q["C_pelvis"] = [DR.girar_y(x, g) for x, g in zip(q["C_pelvis"], giro)]
        c = _clip(fps, q, N)
        modo = {"tr_start": "arranque", "tr_stop": "parada", "turn": "cambio"}[tipo]
        c.vel = [d * fps for d in DR.perfil_avance(DR.avance_apoyo({n: q[n] for n in DR.SN_PIERNAS}), destino, fps, modo)]
        _cache[k] = c
    c = _cache[k]; c.completo = completo
    return c


def salto(nombre) -> Clip:
    k = ("salto", nombre)
    if k not in _cache:
        fps, N, q = _crudo(f"jump/corp_jump_{nombre}_stdissue.mab", False)
        giro = -_media(DR.rumbo_cadera(q["C_pelvis"])); q["C_pelvis"] = [DR.girar_y(x, giro) for x in q["C_pelvis"]]
        c = _clip(fps, q, N); c.completo = True; _cache[k] = c
    return _cache[k]


def direcciones(q, y=None):
    """-> (n x segmentos x 3) direcciones en el mundo de piernas y columna."""
    n = len(q); M = _q2m(q); G = {}
    def global_(nombre):
        i = DR.SI[nombre]
        if i not in G:
            p = DR.SPAR[i]; R = M[:, _H[nombre]] if nombre in _H else np.broadcast_to(DR.S_REST_R[i], (n, 3, 3))
            G[i] = R if p < 0 else global_(DR.SN[p]) @ R
        return G[i]
    def vector(a, b):                                   # del hueso a a su descendiente b
        cadena = []; i = DR.SI[b]
        while i != DR.SI[a]: cadena.append(i); i = DR.SPAR[i]
        v = np.zeros((n, 3))
        for i in reversed(cadena): v = v + global_(DR.SN[DR.SPAR[i]]) @ DR.S_POS[i]
        return v / np.linalg.norm(v, axis=1)[:, None]
    return np.stack([vector(a, b) for a, b in SEGMENTOS + SEG_COLUMNA], 1)


def _q2m(q):
    q = np.where((np.linalg.norm(q, axis=-1) > 1e-6)[..., None], q, np.array([0, 0, 0, 1.0]))
    q = q / np.linalg.norm(q, axis=-1, keepdims=True); x, y, z, w = np.moveaxis(q, -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                     2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3))


def angulo_dir(a, b):
    return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))


def fotograma_entrada(cic: Clip, pose) -> float:
    """Fotograma del ciclo con la pose (piernas y columna) mas cercana a `pose`."""
    us = np.linspace(0, cic.n - 1, 129)[:-1]; d = direcciones(np.array([cic.pose(u)[0] for u in us])); r = direcciones(pose[None])
    return float(us[int(np.argmin(angulo_dir(d, r).mean(1)))])


# ---------------------------------------------------------------- escenarios
class Referencia:
    """Fotogramas a HZ: entrada del motor (v aire sube apuntar pitch angulo giro), pose original y que segmentos comparar."""

    def __init__(self):
        self.ent, self.q, self.y, self.seg, self.cortes = [], [], [], [], []

    def anade(self, pose, y, v, angulo=0.0, aire=0, sube=0, columna=True):
        self.ent.append([v, aire, sube, 0, 0, angulo, 0]); self.q.append(pose); self.y.append(y)
        self.seg.append([True] * len(SEGMENTOS) + [columna] * len(SEG_COLUMNA))

    def corte(self):
        self.cortes.append(len(self.ent))

    def parado(self, seg):
        r = reposo()
        for i in range(int(round(seg * HZ))):
            self.anade(*r.pose((len(self.ent) / HZ * r.fps) % (r.n - 1)), 0.0)

    def marcha(self, cic: Clip, seg, u0, angulo=0.0, v=None, hacia_atras=False):
        """Ciclo a su velocidad; hacia_atras = el tramo ACABA en el fotograma u0."""
        self.corte(); n = int(round(seg * HZ))
        for i in range(n):
            u = u0 + (i - n if hacia_atras else i) * cic.fps / HZ
            self.anade(*cic.pose(u % (cic.n - 1)), cic.v if v is None else v, angulo)

    def clip(self, c: Clip, angulo=0.0, v=None, seg=None, aire=0, sube_hasta=0.0):
        self.corte(); n = int(round((c.dur if seg is None else seg) * HZ))
        for i in range(n):
            t = i / HZ; vv = v if v is not None else float(np.interp(t * c.fps - 0.5, range(len(c.vel)), c.vel))
            self.anade(*c.pose(t * c.fps), vv, angulo, aire, int(aire and t < sube_hasta), columna=c.completo)

    def listo(self, t0, dur, destino, ciclos):
        self.ent = np.array(self.ent, np.float32); self.q = np.array(self.q); self.y = np.array(self.y); self.seg = np.array(self.seg)
        self.t0, self.dur, self.destino, self.ciclos = t0, dur, destino, ciclos
        return self


_ST = "idle/corp_idle_tr_{}_+000_stdissue_safe.mab"


def _arranque(ruta, var, ang, completo):
    marcha = ("walk", "run", "sprint")[var]; c = transicion(ruta, "tr_start", var, ang, 0, completo); cic = ciclo(marcha, ang)
    r = Referencia(); r.parado(0.5); r.clip(c, ang)
    r.marcha(cic, 1.5, fotograma_entrada(cic, c.q[-1]) + cic.fps / HZ, ang)
    return r.listo(0.5, c.dur, "LOCO", [cic])


def _parada(ruta, var, ang, completo, previo):
    marcha = ("walk", "run")[var]; c = transicion(ruta, "tr_stop", var, ang, ang, completo); cic = ciclo(marcha, ang)
    r = Referencia(); r.marcha(cic, previo, fotograma_entrada(cic, c.q[0]), ang, hacia_atras=True)
    t0 = len(r.ent) / HZ; r.clip(c, ang); r.parado(1.0)
    return r.listo(t0, c.dur, "REPOSO", [cic])


def _cambio(previo):
    ruta = "run/medwep/corp_run_+090_tr_run_-090_cbtshotgun.mab"; c = transicion(ruta, "turn", 3, -90, 90)
    a, b = ciclo("run", 90), ciclo("run", -90); v = 0.5 * (a.v + b.v)
    r = Referencia(); r.marcha(a, previo, fotograma_entrada(a, c.q[0]), 90, hacia_atras=True)
    t0 = len(r.ent) / HZ; r.clip(c, -90, v=v); r.marcha(b, 1.5, fotograma_entrada(b, c.q[-1]), -90)
    return r.listo(t0, c.dur, "LOCO", [a, b])


def _salto(previo, aire=0.9, sube=0.85):
    cic = ciclo("run", 0); mid, land = salto("middle_mobile"), salto("land_mobile")
    r = Referencia(); r.marcha(cic, previo, fotograma_entrada(cic, mid.q[0]), hacia_atras=True)
    t0 = len(r.ent) / HZ; r.clip(mid, v=cic.v, seg=aire, aire=1, sube_hasta=sube); r.clip(land, v=cic.v)
    r.marcha(cic, 1.2, fotograma_entrada(cic, land.q[-1]))
    return r.listo(t0, aire + land.dur, "LOCO", [cic, mid, land])


_RUTAS = {
    "arr_walk": lambda p: _arranque(_ST.format("walk"), 0, 0, True),
    "arr_run": lambda p: _arranque(_ST.format("run"), 1, 0, True),
    "arr_sprint": lambda p: _arranque(_ST.format("sprint"), 2, 0, True),
    "arr_run_180": lambda p: _arranque("idle/lrgwep/corp_idle_tr_run_-180_lrgwep.mab", 1, -180, False),
    "arr_walk_90": lambda p: _arranque("idle/lrgwep/corp_idle_tr_walk_+090_lrgwep.mab", 0, 90, False),
    "par_walk": lambda p: _parada("idle/corp_walkslow_tr_idle_+000_stdissue_safe.mab", 0, 0, True, p),
    "par_run": lambda p: _parada("idle/corp_run_tr_idle_+000_stdissue_safe.mab", 1, 0, True, p),
    "par_run_atras": lambda p: _parada("idle/medwep/corp_run_-187_5_tr_idle_-115_cbtshotgun.mab", 1, -180, False, p),
    "rev_run_90": _cambio,
    "salto_mobile": _salto,
}
NOMBRES = list(_RUTAS)
CON_CICLO_PREVIO = ("par_walk", "par_run", "par_run_atras", "rev_run_90", "salto_mobile")   # su instante se sincroniza con el paso del motor


def referencia(nombre: str, previo: float = 3.0) -> Referencia:
    return _RUTAS[nombre](previo)


def sincronizar(nombre: str, motor_q) -> float:
    """Duracion del ciclo previo (3,0 a 4,2 s) que hace que la transicion empiece cuando el paso del motor coincide con el del clip.
    motor_q(ent) -> poses del motor (n x huesos x 4, en el orden de HUESOS). Solo elige el instante de la orden: no toca la referencia."""
    if nombre not in CON_CICLO_PREVIO: return 3.0
    largo = referencia(nombre, 6.0); i0 = int(round(largo.t0 * HZ)); n_antes = int(0.25 * HZ)
    ent = largo.ent[:i0].copy(); q = motor_q(ent); mejor = None
    base = referencia(nombre, 3.0); j0 = int(round(base.t0 * HZ)); obj = direcciones(base.q[j0 - n_antes:j0])[:, :len(SEGMENTOS)]
    dm = direcciones(q)[:, :len(SEGMENTOS)]
    for i in range(int(3.0 * HZ), int(4.2 * HZ)):
        e = float(angulo_dir(dm[i - n_antes:i], obj).mean())
        if mejor is None or e < mejor[0]: mejor = (e, i / HZ)
    return mejor[1]
