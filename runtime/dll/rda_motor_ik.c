/* IK propio del motor de pose RDA (lo incluye rda_motor_core.c). Trabaja sobre la pose final y no realimenta la inercia.
   - Mano izquierda: Avatar: The Game no usa IK, la mano viene en el clip; con los brazos mas largos de Frontiers se separaria del arma.
     Se la coloca respecto a la derecha como quedaria con las longitudes de hueso de Dunia.
   - Pies: el pie apoyado se queda fijo en el mundo (anti-deslizamiento) usando el movimiento real del personaje (MotorEntrada.mov).
   Cuaterniones xyzw; G_hijo = G_padre * q; P_hijo = P_padre + G_padre . t. Personaje: X derecha, Y arriba, Z delante. */
#include "rda_motor_ik_tabla.h"
#ifndef MK_ALCANCE
#define MK_ALCANCE 0.985f        /* fraccion de la extremidad estirada que no se pasa (salvo que el clip ya la pase) */
#endif
#ifndef MK_H_APOYO
#define MK_H_APOYO 0.045f        /* m sobre la altura de reposo: se fija */
#define MK_H_SUELTA 0.075f
#endif
#ifndef MK_DIST_SUELTA
#define MK_DIST_SUELTA 0.12f     /* m entre el pie fijado y el animado: se suelta */
#endif
#ifndef MK_VIDA_SUELTA
#define MK_VIDA_SUELTA 0.07f     /* s */
#endif
#define MK_V_FIJA 3.5f           /* m/s: por encima no se fija (no quita patinaje y da tirones) */
#define MK_V_SUELTA 4.5f
static int mk_idx[MK_N];

static void mk_preparar(void) {
    for (int k = 0; k < MK_N; k++) {
        mk_idx[k] = -1;
        for (int i = 0; i < mc_nh; i++) if (!strcmp(mc_nom[i], MK_H[k].nombre)) { mk_idx[k] = i; break; }
    }
}
static void mk_local(const McPose *P, int k, float *q) {
    int h = mk_idx[k];
    if (h >= 0 && P->q[4 * h + 3] > 0.0f) memcpy(q, P->q + 4 * h, 16); else memcpy(q, MK_H[k].q, 16);
}
/* FK de la tabla: G global y O origen. escala != 0 usa las longitudes de Dunia. */
static void mk_fk(const McPose *P, float G[MK_N][4], float O[MK_N][3], int escala) {
    for (int k = 0; k < MK_N; k++) {
        float q[4]; mk_local(P, k, q); int p = MK_H[k].padre;
        if (p < 0) { O[k][0] = MK_H[k].t[0]; O[k][1] = P->y; O[k][2] = MK_H[k].t[2]; memcpy(G[k], q, 16); continue; }
        float s = escala ? MK_H[k].k : 1.0f, t[3] = {MK_H[k].t[0] * s, MK_H[k].t[1] * s, MK_H[k].t[2] * s}, r[3];
        mc_qrot(G[p], t, r); for (int c = 0; c < 3; c++) O[k][c] = O[p][c] + r[c];
        mc_qmul(G[p], q, G[k]);
    }
}
static float mk_dot(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static void mk_cruz(const float *a, const float *b, float *o) { float r[3] = {a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]}; memcpy(o, r, 12); }
static float mk_norm(float *a) { float n = sqrtf(mk_dot(a, a)); if (n > 1e-7f) for (int c = 0; c < 3; c++) a[c] /= n; return n; }
static void mk_eje(const float *n, float ang, float *q) { float s = sinf(0.5f * ang); q[0] = n[0] * s; q[1] = n[1] * s; q[2] = n[2] * s; q[3] = cosf(0.5f * ang); }
static float mk_acos(float x) { return acosf(x > 1.0f ? 1.0f : (x < -1.0f ? -1.0f : x)); }
static void mk_conj_mul(const float *a, const float *b, float *o) { float i[4] = {-a[0], -a[1], -a[2], a[3]}; mc_qmul(i, b, o); }

/* Dos huesos raiz(a) -> medio(b) -> punta(c) hacia el objetivo t con peso w. La punta conserva su orientacion global. `reserva`: eje de
   flexion si la extremidad esta recta. */
static void mk_dos(McPose *P, int ka, int kb, int kc, float G[MK_N][4], float O[MK_N][3], const float *t, const float *reserva, float w) {
    int ha = mk_idx[ka], hb = mk_idx[kb], hc = mk_idx[kc]; if (ha < 0 || hb < 0 || hc < 0 || !(w > 0.001f)) return;
    const float *a = O[ka], *b = O[kb], *c = O[kc];
    float ab[3], cb[3], at[3], obj[3], n[3];
    for (int i = 0; i < 3; i++) { obj[i] = c[i] + (t[i] - c[i]) * w; ab[i] = a[i] - b[i]; cb[i] = c[i] - b[i]; at[i] = obj[i] - a[i]; }
    float l1 = sqrtf(mk_dot(ab, ab)), l2 = sqrtf(mk_dot(cb, cb)), d = sqrtf(mk_dot(at, at));
    if (!(l1 > 1e-4f && l2 > 1e-4f && d > 1e-4f)) return;
    float ac0[3] = {c[0] - a[0], c[1] - a[1], c[2] - a[2]}, lim = MK_ALCANCE * (l1 + l2), d0 = sqrtf(mk_dot(ac0, ac0));
    if (d0 > lim) lim = d0;                                       /* el clip ya va mas estirado: no se encoge */
    if (d > lim) d = lim;
    if (d < fabsf(l1 - l2) + 0.01f) d = fabsf(l1 - l2) + 0.01f;
    float ba[3] = {-ab[0], -ab[1], -ab[2]}; mk_cruz(ba, cb, n);
    if (mk_norm(n) < 1e-3f * l1 * l2) { memcpy(n, reserva, 12); mk_norm(n); }
    float beta0 = mk_acos(mk_dot(ab, cb) / (l1 * l2)), beta1 = mk_acos((l1 * l1 + l2 * l2 - d * d) / (2.0f * l1 * l2));
    float r1[4]; mk_eje(n, beta0 - beta1, r1);                     /* flexion del medio */
    float cb2[3]; mc_qrot(r1, cb, cb2);
    float ac2[3]; for (int i = 0; i < 3; i++) ac2[i] = b[i] + cb2[i] - a[i];
    float dir[3]; memcpy(dir, at, 12); mk_norm(ac2); mk_norm(dir);
    float eje[3]; mk_cruz(ac2, dir, eje); float s = mk_norm(eje);
    float r2[4] = {0, 0, 0, 1}; if (s > 1e-6f) mk_eje(eje, atan2f(s, mk_dot(ac2, dir)), r2);   /* la extremidad entera hacia el objetivo */
    float Ga[4], Gb[4], tmp[4];
    mc_qmul(r2, G[ka], Ga);
    mc_qmul(r1, G[kb], tmp); mc_qmul(r2, tmp, Gb);
    mk_conj_mul(G[MK_H[ka].padre], Ga, P->q + 4 * ha);
    mk_conj_mul(Ga, Gb, P->q + 4 * hb);
    mk_conj_mul(Gb, G[kc], P->q + 4 * hc);
    int h3[3] = {ha, hb, hc};
    for (int i = 0; i < 3; i++) { float *q = P->q + 4 * h3[i]; if (q[3] < 0) for (int j = 0; j < 4; j++) q[j] = -q[j]; if (!(q[3] > 0)) q[3] = 1e-6f; }
}

/* Agacharse (Avatar: The Game no tiene clips): sobre la pose de pie, baja la cadera, inclina el tronco y dobla las piernas sin mover los pies. */
#define MK_AGACHE_Y 0.34f        /* m que baja la cadera */
#define MK_AGACHE_TRONCO 0.45f   /* rad que se inclina la base de la columna; el pecho recupera un tercio */
static void mk_girar_x(McPose *P, int k, float G[MK_N][4], float ang) {     /* gira el hueso k alrededor del eje derecha del personaje */
    int h = mk_idx[k]; if (h < 0) return;
    static const float x[3] = {1, 0, 0}; float r[4], g[4]; mk_eje(x, ang, r); mc_qmul(r, G[k], g);
    mk_conj_mul(G[MK_H[k].padre], g, P->q + 4 * h);
    float *q = P->q + 4 * h; if (q[3] < 0) for (int j = 0; j < 4; j++) q[j] = -q[j]; if (!(q[3] > 0)) q[3] = 1e-6f;
}
static void mk_agachar(McPose *P, float w) {
    if (!(w > 0.001f) || !(P->y > 0.3f)) return;
    float G[MK_N][4], O[MK_N][3], pie[2][3]; mk_fk(P, G, O, 0);
    memcpy(pie[0], O[MK_L_UPPERLEG + 2], 12); memcpy(pie[1], O[MK_R_UPPERLEG + 2], 12);
    mk_girar_x(P, MK_C_SPINE_01, G, MK_AGACHE_TRONCO * w); mk_fk(P, G, O, 0);
    mk_girar_x(P, MK_C_SPINE_04, G, -MK_AGACHE_TRONCO * w / 3.0f);
    P->y -= MK_AGACHE_Y * w;
    static const float lado[3] = {1, 0, 0};
    for (int l = 0; l < 2; l++) {
        int ka = l ? MK_R_UPPERLEG : MK_L_UPPERLEG; mk_fk(P, G, O, 0);
        mk_dos(P, ka, ka + 1, ka + 2, G, O, pie[l], lado, 1.0f);
    }
}

static void mk_mano(McPose *P) {
    if (!(motor_cfg.ik_mano > 0.0f) || (motor_cfg.arma_pref & 3) == 0) return;
    float G[MK_N][4], O[MK_N][3], Gd[MK_N][4], Od[MK_N][3]; mk_fk(P, G, O, 0); mk_fk(P, Gd, Od, 1);
    float v[3]; for (int c = 0; c < 3; c++) v[c] = Od[MK_L_HAND][c] - Od[MK_R_HAND][c];
    float w = (0.55f - sqrtf(mk_dot(v, v))) / 0.10f; if (w > 1) w = 1;          /* manos juntas en el original = agarre a dos manos */
    if (!(w > 0.0f)) return;
    float t[3]; for (int c = 0; c < 3; c++) t[c] = O[MK_R_HAND][c] + v[c];
    static const float abajo[3] = {0, -1, 0};
    mk_dos(P, MK_L_UPPERARM, MK_L_LOWERARM, MK_L_HAND, G, O, t, abajo, w * motor_cfg.ik_mano);
}

/* movimiento del personaje desde el fotograma anterior: lleva un punto fijo en el mundo al marco nuevo */
static void mk_mover(const float *m, float *p) {
    float x = p[0], z = p[2]; p[0] = m[0] * x + m[1] * z + m[4]; p[2] = m[2] * x + m[3] * z + m[5];
}
static void mk_pies(McPose *P, const MotorEntrada *in, float dt) {
    if (!motor_cfg.ik_pies || !mc_xrep || !(P->y > 0.0f) || !(dt > 1e-5f)) { for (int l = 0; l < 2; l++) { MS.pie[l].bloq = MS.pie[l].tiene = 0; } return; }
    float G[MK_N][4], O[MK_N][3]; mk_fk(P, G, O, 0);
    int aire = MS.est == ME_AIRE || MS.est == ME_ANTIC;
    float y = 1.3862944f / MK_VIDA_SUELTA, e = expf(-y * dt);
    for (int l = 0; l < 2; l++) {
        int ka = l ? MK_R_UPPERLEG : MK_L_UPPERLEG, kb = ka + 1, kf = ka + 2, kt = ka + 3;
        McPie *S = &MS.pie[l]; const float *A = O[kf];
        mk_mover(in->mov, S->p); mk_mover(in->mov, S->pa);
        float h = A[1] - mc_xrep[2 * l], ht = O[kt][1] - mc_xrep[2 * l + 1]; if (ht < h) h = ht;
        float vx = A[0] - S->pa[0], vz = A[2] - S->pa[2], vel = S->tiene ? sqrtf(vx * vx + vz * vz) / dt : 1e9f;
        float tope = 0.6f * in->v; if (tope < 0.5f) tope = 0.5f;
        memcpy(S->pa, A, 12); S->tiene = 1;
        if (S->bloq) {
            float dx = S->p[0] - A[0], dz = S->p[2] - A[2];
            if (aire || !in->mov_ok || in->v > MK_V_SUELTA || h > MK_H_SUELTA || dx * dx + dz * dz > MK_DIST_SUELTA * MK_DIST_SUELTA) {
                S->bloq = 0; S->off[0] = dx; S->off[1] = dz; S->voff[0] = S->voff[1] = 0;
                if (aire || !in->mov_ok) S->off[0] = S->off[1] = 0;
            }
        } else {
            for (int c = 0; c < 2; c++) { float j = S->voff[c] + S->off[c] * y, x0 = S->off[c]; S->off[c] = e * (x0 + j * dt); S->voff[c] = e * (S->voff[c] - j * y * dt); }
            if (!aire && in->mov_ok && in->v < MK_V_FIJA && h < MK_H_APOYO && vel < tope) { S->bloq = 1; S->p[0] = A[0] + S->off[0]; S->p[2] = A[2] + S->off[1]; }
        }
        float t[3] = {S->bloq ? S->p[0] : A[0] + S->off[0], A[1], S->bloq ? S->p[2] : A[2] + S->off[1]};
        if (fabsf(t[0] - A[0]) < 1e-4f && fabsf(t[2] - A[2]) < 1e-4f) continue;
        static const float lado[3] = {1, 0, 0};                    /* la rodilla se dobla hacia delante */
        mk_dos(P, ka, kb, kf, G, O, t, lado, 1.0f);
    }
}
