/* Nucleo del motor de pose RDA (C puro, sin windows.h; lo incluye rda_motor.c y tools/motor_sim.c).
   Maquina de estados que reproduce los flujos de work/rda_motor_flujos.bin ("RDM2", tools/rda_motor_flujos.py) y devuelve una pose por fotograma.
   motor_cargar(datos, tam) una vez; motor_paso(entrada, dt, pose_out) cada fotograma. pose_out = nh*4 floats (xyzw, w>=0; w=0 = sin dato) + 3 floats
   de traslacion de pelvis (X=0, Y, Z=0). Estados: REPOSO, ARRANQUE, LOCO, PARADA, GIRO, ANTIC (sin uso), AIRE, ATERR, CAMBIO. Los cambios se
   inercializan (muelle por hueso sobre un objetivo vivo, vida media fundido_ms*0,35); apuntar solo inercializa el tren superior.
   Arranque, parada y cambio de direccion usan el clip de su rumbo (a +-30 grados); sin clip, o si la orden se aparta de el, se inercializa.
   Con el bloque opcional "RDX3" del .bin: la fase avanza por distancia (sin deslizar), las velocidades de marcha son las naturales de los clips,
   el arranque se reproduce por distancia y la Y de la pelvis se sube si algun pie queda bajo el suelo. Sin el bloque, la fase va por zancada. */
#include <math.h>
#include <string.h>
#define MC_MAXH 80
#define MC_MAXF 256
enum { MT_IDLE, MT_WALK, MT_RUN, MT_SPRINT, MT_TRSTART, MT_TRSTOP, MT_TURN, MT_JANTIC, MT_JMID, MT_JFALL, MT_JLAND, MT_ROLL };
enum { MP_LOW, MP_UP, MP_FULL };
enum { ME_REPOSO, ME_ARRANQUE, ME_LOCO, ME_PARADA, ME_GIRO, ME_ANTIC, ME_AIRE, ME_ATERR, ME_CAMBIO };
#define MC_TOL_CLIP 30.0f                   /* grados: un clip de transicion sirve para rumbos a esta distancia */
#define MC_DESVIO 45.0f                     /* la orden se aparta del clip en curso: se deja */
#define MC_HIST 15.0f                       /* histeresis del rumbo en +-180 */
#define MC_VIDA_ANG 0.08f                   /* s: vida media del muelle del rumbo */
#define MC_VIDA_V 0.08f                     /* s: vida media de la velocidad que mezcla las marchas */
#define MC_ANG_SPRINT 45.0f                 /* de lado y atras no hay sprint */
#define MC_T_PARADA 0.2f                    /* s por debajo de v_parada para parar */
#define MC_T_AIRE 0.101f                    /* s en el aire para contar como salto */
#define MC_T_SUELO 0.049f
#define MC_T_MIN 0.25f                      /* s minimos antes de abandonar un clip */
#define MC_T_ELIGE 0.4f                     /* s en que el arranque aun puede cambiar de marcha */
#define MC_RITMO_MIN 0.8f
#ifndef MC_RITMO_MAX
#define MC_RITMO_MAX 1.5f
#endif
#define MC_T_CAIDA 1.1f          /* s en el aire antes de la animacion de caida libre */
#define MC_T_GIRO 0.25f          /* s girando seguidos antes de dar el paso de giro */
#ifndef MC_SIN_CLIPS
#define MC_SIN_CLIPS 0          /* banco de pruebas: 1 sin clip de arranque, 2 sin clip de parada */
#endif
typedef struct { float v; int aire, sube, apuntar; float pitch, angulo, giro; int agachado;
    float mov[6]; int mov_ok;
    int teclas; int sin_arma; } MotorEntrada;   /* mov: movimiento del personaje {a b c d ex ez}, sin dato se deduce de v y angulo; teclas: 0 sin dato, 1 pulsadas, 2 sueltas */
typedef struct {
    float v_walk, v_run, v_sprint, fundido_ms, giro_umbral, v_arranque, v_parada, angulo_signo;
    int arma_pref, agachado_pie;                 /* arma_pref: 0 nowep 1 stdissue 2 medwep 3 lrgwep */
    float ik_mano; int ik_pies;
} MotorCfg;
MotorCfg motor_cfg = {1.5f, 4.0f, 7.0f, 200.0f, 0.5f, 0.35f, 0.2f, 1.0f, 1, 1, 1.0f, 1};

typedef struct { const float *q, *t; float fps, zanc, fase; int n, bucle, tipo, parte, arma, ang, var; char nombre[48]; } McFl;
typedef struct { float q[MC_MAXH * 4]; float y; } McPose;
typedef struct { float q[MC_MAXH * 4], w[MC_MAXH], y, wy, pu[4], wpu; } McAcc;    /* pu: pelvis de los flujos up */
#define MC_K 32                              /* tramos de la tabla inversa de distancia */
#define MC_KP 16                             /* fases de entrada a la parada */
#define MC_RDX (3 + (MC_K + 1) + MC_KP)      /* floats por flujo en RDX3: dist, v_nat, fase_salida, tabla, entradas */
static McFl mc_fl[MC_MAXF]; static int mc_nf, mc_nh; static char mc_nom[MC_MAXH][40]; static int mc_arriba[MC_MAXH];
static int mc_arma_low[12], mc_arma_up[12], mc_arma_any[12], mc_preparado;
static int mc_bang[3][16], mc_bfl[3][16], mc_bn[3];            /* piernas de andar/correr/esprintar: angulo y flujo */
static float mc_vm[3];                                         /* velocidad de cada marcha */
static const float *mc_x, *mc_xoff, *mc_xrep;                  /* RDX3: por flujo, offsets de pierna y alturas de reposo (0 = sin bloque) */
static int mc_pelvis, mc_col[4], mc_pierna[8];                 /* indices de pelvis, spine_01..04 y L/R upperLeg lowerLeg foot toeBase */
static const char *MC_ESTADO[] = {"REPOSO", "ARRANQUE", "LOCO", "PARADA", "GIRO", "ANTIC", "AIRE", "ATERR", "CAMBIO"};

typedef struct { int bloq, tiene; float p[3], pa[3], off[2], voff[2]; } McPie;
static struct {
    McPie pie[2];
    int est, var, apuntar_ant, vivo, pide, i_tr, var_mov;
    float t_est;                                                 /* s en el estado (t puede entrar adelantado en el clip) */
    float t, fase, t_idle, fund, t_bajo, u_tr, d_tr, t_sat;      /* fund: sin uso (lo lee el simulador) */
    float t_aire, t_suelo, t_sin_sube, t_ini, d_ini, v_sost, t_frena, v_mez, raw_ant, ang, ang_obj, ang_v, dt_ant, offy, ovy;
    float off[MC_MAXH][3], ov[MC_MAXH][3]; unsigned char pend[MC_MAXH];
    McPose ult, ult2, tgt_ant;
    float agach;                                           /* 0 de pie .. 1 agachado */
    float t_giro, t_sin_giro;                              /* giro sostenido y tiempo ya sin girar */
    float v_min, d_par0, sector;                                 /* sector: direccion del clip de piernas (0, +-90, 180) */
                               /* frenada: parada por distancia */
} MS;
#ifdef MC_TRAZA                                                /* solo el simulador: que flujos, fotogramas y pesos forman cada pose */
static struct { int fl; float u, w; int solo; } mc_tz[32]; static int mc_ntz; static float mc_tz_wp;
#endif

static void mk_preparar(void);
/* ---------------------------------------------------------------- carga */
static int mc_u32(const unsigned char *b, unsigned long p) { unsigned v; memcpy(&v, b + p, 4); return (int)v; }
static unsigned mc_u16(const unsigned char *b, unsigned long p) { unsigned short v; memcpy(&v, b + p, 2); return v; }

int motor_cargar(const unsigned char *b, unsigned long len) {
    unsigned long p = 12; mc_nf = 0; mc_nh = 0; mc_preparado = 0; mc_x = 0; mc_xoff = 0; mc_xrep = 0;
    if (len < 16 || memcmp(b, "RDM2", 4)) return -1;
    mc_nh = mc_u32(b, 8); if (mc_nh < 1 || mc_nh > MC_MAXH) return -2;
    for (int i = 0; i < mc_nh; i++) {
        if (p + 2 > len) return -3; unsigned l = mc_u16(b, p); if (p + 2 + l > len) return -3;
        int c = (int)(l < 39 ? l : 39); memcpy(mc_nom[i], b + p + 2, (size_t)c); mc_nom[i][c] = 0; p += 2 + l;
        const char *s = mc_nom[i];
        mc_arriba[i] = !(!strcmp(s, "C_pelvis") || strstr(s, "Leg") || strstr(s, "_foot") || strstr(s, "toeBase"));
    }
    if (p + 4 > len) return -3; int nf = mc_u32(b, p); p += 4; if (nf < 1 || nf > MC_MAXF) return -4;
    for (int f = 0; f < nf; f++) {
        McFl *F = &mc_fl[f]; if (p + 2 > len) return -5; unsigned l = mc_u16(b, p); if (p + 2 + l > len) return -5;
        int c = (int)(l < 47 ? l : 47); memcpy(F->nombre, b + p + 2, (size_t)c); F->nombre[c] = 0; p += 2 + l; p = (p + 3) & ~3ul;
        if (p + 24 > len) return -5;
        memcpy(&F->fps, b + p, 4); F->n = mc_u32(b, p + 4); F->bucle = b[p + 8]; F->tipo = b[p + 9]; F->parte = b[p + 10]; F->arma = b[p + 11];
        { short a; memcpy(&a, b + p + 12, 2); F->ang = a; } F->var = b[p + 14]; memcpy(&F->zanc, b + p + 16, 4); memcpy(&F->fase, b + p + 20, 4); p += 24;
        unsigned long nb = (unsigned long)F->n * (unsigned long)mc_nh * 16ul + (unsigned long)F->n * 12ul;
        if (F->n < 2 || p + nb > len || F->tipo > 11 || F->arma > 3 || F->parte > 2) return -6;
        F->q = (const float *)(b + p); F->t = (const float *)(b + p + (unsigned long)F->n * (unsigned long)mc_nh * 16ul); p += nb;
    }
    if (p + 12 + 28 * 4 <= len && !memcmp(b + p, "RDX3", 4) && mc_u32(b, p + 4) == 3 && mc_u32(b, p + 8) == nf
        && p + 12 + 28ul * 4 + (unsigned long)nf * MC_RDX * 4ul <= len) {
        mc_xoff = (const float *)(b + p + 12); mc_xrep = mc_xoff + 24; mc_x = mc_xrep + 4;
    }
    {
        static const char *col[5] = {"C_pelvis", "C_spine_01", "C_spine_02", "C_spine_03", "C_spine_04"};
        static const char *pie[8] = {"L_upperLeg", "L_lowerLeg", "L_foot", "L_toeBase", "R_upperLeg", "R_lowerLeg", "R_foot", "R_toeBase"};
        mc_pelvis = -1; for (int k = 0; k < 4; k++) mc_col[k] = -1; for (int k = 0; k < 8; k++) mc_pierna[k] = -1;
        for (int i = 0; i < mc_nh; i++) {
            if (!strcmp(mc_nom[i], col[0])) mc_pelvis = i;
            for (int k = 0; k < 4; k++) if (!strcmp(mc_nom[i], col[k + 1])) mc_col[k] = i;
            for (int k = 0; k < 8; k++) if (!strcmp(mc_nom[i], pie[k])) mc_pierna[k] = i;
        }
    }
    mk_preparar();
    mc_nf = nf; memset(&MS, 0, sizeof MS); MS.vivo = 1; MS.i_tr = -1; return 0;
}
int motor_nhuesos(void) { return mc_nh; }
int motor_nflujos(void) { return mc_nf; }
const char *motor_nombre_hueso(int i) { return (i >= 0 && i < mc_nh) ? mc_nom[i] : ""; }
int motor_estado(void) { return MS.est; }
float motor_fase(void) { return MS.fase; }
const char *motor_nombre_estado(int e) { return (e >= 0 && e < 9) ? MC_ESTADO[e] : "?"; }

/* ---------------------------------------------------------------- seleccion de flujos */
static int mc_angulos(int tipo, int parte, int arma, int *a) {      /* angulos distintos (ordenados) de las variantes 0 (low) o 2/0 (up) */
    int n = 0;
    for (int i = 0; i < mc_nf; i++) {
        const McFl *f = &mc_fl[i]; if (f->tipo != tipo || f->parte != parte || f->arma != arma) continue;
        int dup = 0; for (int k = 0; k < n; k++) if (a[k] == f->ang) dup = 1;
        if (!dup && n < 16) a[n++] = f->ang;
    }
    for (int i = 1; i < n; i++) { int v = a[i], j = i - 1; while (j >= 0 && a[j] > v) { a[j + 1] = a[j]; j--; } a[j + 1] = v; }
    return n;
}
static int mc_up_cercano(int tipo, int arma, int var, int ang) {      /* flujo up de esa variante con el angulo mas cercano (var ausente -> mid -> safe) */
    int vars[3] = {var, 2, 0};
    for (int k = 0; k < 3; k++) {
        int mejor = -1, d = 1 << 30;
        for (int i = 0; i < mc_nf; i++) {
            const McFl *f = &mc_fl[i]; if (f->tipo != tipo || f->parte != MP_UP || f->arma != arma || f->var != vars[k]) continue;
            int dd = f->ang > ang ? f->ang - ang : ang - f->ang; if (dd < d) { d = dd; mejor = i; }
        }
        if (mejor >= 0) return mejor;
    }
    return -1;
}
static void mc_preparar(void) {
    int orden[4], n = 0; orden[n++] = motor_cfg.arma_pref & 3;
    for (int a = 0; a < 4; a++) if (a != (motor_cfg.arma_pref & 3)) orden[n++] = a;
    for (int t = 0; t < 12; t++) {
        int mejor = -1, cm = 0, a[16];
        for (int k = 0; k < 4; k++) { int c = mc_angulos(t, t <= MT_SPRINT ? MP_LOW : MP_FULL, orden[k], a); if (c > cm) { cm = c; mejor = orden[k]; } }
        mc_arma_low[t] = mejor; mc_arma_any[t] = mejor;
        int up = -1; if (t <= MT_SPRINT) {
            if (mc_angulos(t, MP_UP, mejor, a) > 0) up = mejor;
            else { int cu = 0; for (int k = 0; k < 4; k++) { int c = mc_angulos(t, MP_UP, orden[k], a); if (c > cu) { cu = c; up = orden[k]; } } }
        }
        if (t <= MT_SPRINT && mc_angulos(t, MP_UP, motor_cfg.arma_pref & 3, a) > 0) up = motor_cfg.arma_pref & 3;   /* una sola familia de arma */
        mc_arma_up[t] = up;
    }
    /* piernas: la familia preferida y, solo para los angulos que le falten, las de respaldo */
    static const int resp[4][4] = {{0, 3, 2, -1}, {1, 3, 2, 0}, {2, 3, 0, -1}, {3, 2, 0, -1}};
    const MotorCfg *c = &motor_cfg; const float vcfg[3] = {c->v_walk, c->v_run, c->v_sprint};
    for (int m = 0; m < 3; m++) {
        mc_bn[m] = 0;
        for (int k = 0; k < 4 && resp[c->arma_pref & 3][k] >= 0; k++)
            for (int i = 0; i < mc_nf; i++) {
                const McFl *f = &mc_fl[i]; if (f->tipo != MT_WALK + m || f->parte != MP_LOW || f->arma != resp[c->arma_pref & 3][k] || f->var != 0) continue;
                int dup = 0; for (int j = 0; j < mc_bn[m]; j++) if (mc_bang[m][j] == f->ang) dup = 1;
                if (!dup && mc_bn[m] < 16) { mc_bang[m][mc_bn[m]] = f->ang; mc_bfl[m][mc_bn[m]++] = i; }
            }
        for (int i = 1; i < mc_bn[m]; i++) { int a = mc_bang[m][i], q = mc_bfl[m][i], j = i - 1;
            while (j >= 0 && mc_bang[m][j] > a) { mc_bang[m][j + 1] = mc_bang[m][j]; mc_bfl[m][j + 1] = mc_bfl[m][j]; j--; } mc_bang[m][j + 1] = a; mc_bfl[m][j + 1] = q; }
        mc_vm[m] = vcfg[m];
        if (mc_x) for (int j = 0; j < mc_bn[m]; j++) if (mc_bang[m][j] == 0 && mc_x[mc_bfl[m][j] * MC_RDX + 1] > 0.1f) mc_vm[m] = mc_x[mc_bfl[m][j] * MC_RDX + 1];
    }
    if (!(mc_vm[1] > mc_vm[0] + 0.1f) || !(mc_vm[2] > mc_vm[1] + 0.1f)) for (int m = 0; m < 3; m++) mc_vm[m] = vcfg[m];
    mc_preparado = 1;
}
void motor_reprepara(void) { mc_preparado = 0; }

/* ---------------------------------------------------------------- mezcla */
static float mc_dur(const McFl *f) { return (float)(f->n - 1) / (f->fps > 0.01f ? f->fps : 1.0f); }
static float mc_u_t(const McFl *f, float t) {                         /* fotograma fraccionario a los t segundos */
    float u = t * f->fps, per = (float)(f->n - 1);
    if (f->bucle) { u = fmodf(u, per); if (u < 0) u += per; } else if (u > per) u = per;
    return u < 0 ? 0 : u;
}
static float mc_u_fase(const McFl *f, float fase) {                    /* fase global en ciclos; el talon izquierdo cae en fase_f */
    float p = fase + f->fase; p -= floorf(p); return p * (float)(f->n - 1);
}
static const float *mc_rdx(int i) { return (mc_x && mc_x[i * MC_RDX] > 0.05f) ? mc_x + (size_t)i * MC_RDX : 0; }
static float mc_tabla(const float *x, float fr) {                      /* fraccion de distancia 0..1 -> fotograma sin envolver */
    float p = fr * MC_K; int k = (int)p; if (k < 0) k = 0; if (k > MC_K - 1) k = MC_K - 1; return x[3 + k] + (x[3 + k + 1] - x[3 + k]) * (p - (float)k);
}
static float mc_u_ciclo(int i, float fase) {                           /* fotograma de un flujo de marcha en la fase (0 = talon izquierdo) */
    const McFl *f = &mc_fl[i]; const float *x = mc_rdx(i);
    if (!x || !f->bucle) return mc_u_fase(f, fase);
    float u = fmodf(mc_tabla(x, fase - floorf(fase)), (float)(f->n - 1)); return u < 0 ? 0 : u;
}
static void mc_acc_ini(McAcc *A) { memset(A, 0, sizeof *A); }
static void mc_acum(McAcc *A, const McFl *f, float u, float w, int solo) {   /* solo: 0 todos, 1 solo low, 2 solo up */
    if (!(w > 0.0f) || f->n < 2) return;
    int i0 = (int)u; if (i0 > f->n - 2) i0 = f->n - 2; if (i0 < 0) i0 = 0; float fr = u - (float)i0; if (!(fr >= 0)) fr = 0; if (fr > 1) fr = 1;
    const float *a = f->q + (size_t)i0 * mc_nh * 4, *b = a + mc_nh * 4;
#ifdef MC_TRAZA
    if (mc_ntz < 32) { mc_tz[mc_ntz].fl = (int)(f - mc_fl); mc_tz[mc_ntz].u = u; mc_tz[mc_ntz].w = w; mc_tz[mc_ntz++].solo = solo; }
#endif
    if (solo == 2 && mc_pelvis >= 0) {                                 /* pelvis del tren superior: solo para el rumbo del pecho */
        const float *qa = a + 4 * mc_pelvis, *qb = b + 4 * mc_pelvis;
        if (qa[3] > 0.0f && qb[3] > 0.0f) {
            float d = qa[0] * qb[0] + qa[1] * qb[1] + qa[2] * qb[2] + qa[3] * qb[3], s = d < 0 ? -1.0f : 1.0f, v[4];
            for (int c = 0; c < 4; c++) v[c] = qa[c] + (s * qb[c] - qa[c]) * fr;
            if (A->wpu > 0.0f && A->pu[0] * v[0] + A->pu[1] * v[1] + A->pu[2] * v[2] + A->pu[3] * v[3] < 0.0f) for (int c = 0; c < 4; c++) v[c] = -v[c];
            for (int c = 0; c < 4; c++) A->pu[c] += w * v[c]; A->wpu += w;
        }
    }
    for (int h = 0; h < mc_nh; h++) {
        if ((solo == 1 && mc_arriba[h]) || (solo == 2 && !mc_arriba[h])) continue;
        const float *qa = a + 4 * h, *qb = b + 4 * h; float v[4];
        if (!(qa[3] > 0.0f)) continue;
        if (qb[3] > 0.0f) { float d = qa[0] * qb[0] + qa[1] * qb[1] + qa[2] * qb[2] + qa[3] * qb[3], s = d < 0 ? -1.0f : 1.0f; for (int c = 0; c < 4; c++) v[c] = qa[c] + (s * qb[c] - qa[c]) * fr; }
        else memcpy(v, qa, 16);
        float n2 = v[0] * v[0] + v[1] * v[1] + v[2] * v[2] + v[3] * v[3]; if (!(n2 > 1e-12f)) continue;
        float inv = 1.0f / sqrtf(n2); for (int c = 0; c < 4; c++) v[c] *= inv;
        float *s = A->q + 4 * h; if (A->w[h] > 0.0f && s[0] * v[0] + s[1] * v[1] + s[2] * v[2] + s[3] * v[3] < 0.0f) for (int c = 0; c < 4; c++) v[c] = -v[c];
        for (int c = 0; c < 4; c++) s[c] += w * v[c]; A->w[h] += w;
    }
    if (f->parte != MP_UP && solo != 2) {
        float y = f->t[i0 * 3 + 1] + (f->t[(i0 + 1) * 3 + 1] - f->t[i0 * 3 + 1]) * fr; A->y += w * y; A->wy += w;
    }
}
static void mc_acc_pose(const McAcc *A, McPose *P) {
    for (int h = 0; h < mc_nh; h++) {
        const float *s = A->q + 4 * h; float *o = P->q + 4 * h; float n2 = s[0] * s[0] + s[1] * s[1] + s[2] * s[2] + s[3] * s[3];
        if (A->w[h] > 0.0f && n2 > 1e-12f) { float inv = 1.0f / sqrtf(n2); if (s[3] < 0.0f) inv = -inv; for (int c = 0; c < 4; c++) o[c] = s[c] * inv; if (!(o[3] > 0.0f)) o[3] = 1e-6f; }
        else o[0] = o[1] = o[2] = o[3] = 0.0f;
    }
    P->y = A->wy > 0.0f ? A->y / A->wy : 0.0f;
}
/* ---------------------------------------------------------------- correcciones sobre la pose mezclada */
static void mc_qmul(const float *a, const float *b, float *o) {
    float r[4] = {a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
                  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]};
    memcpy(o, r, 16);
}
static void mc_qrot(const float *q, const float *v, float *o) {
    float t[3] = {2 * (q[1] * v[2] - q[2] * v[1]), 2 * (q[2] * v[0] - q[0] * v[2]), 2 * (q[0] * v[1] - q[1] * v[0])};
    float r[3] = {v[0] + q[3] * t[0] + q[1] * t[2] - q[2] * t[1], v[1] + q[3] * t[1] + q[2] * t[0] - q[0] * t[2], v[2] + q[3] * t[2] + q[0] * t[1] - q[1] * t[0]};
    memcpy(o, r, 12);
}
/* El pecho mira como en el flujo up sobre cualquier pelvis: giro alrededor de Y de pelvis_up * pelvis_low^-1, repartido en spine_01/03/04. */
static void mc_pecho(McPose *P, const McAcc *A) {
    if (!(A->wpu > 0.0f) || mc_pelvis < 0 || !(P->q[4 * mc_pelvis + 3] > 0.0f)) return;
    for (int k = 0; k < 4; k++) if (mc_col[k] < 0) return;
    const float *pl = P->q + 4 * mc_pelvis; float inv[4] = {-pl[0], -pl[1], -pl[2], pl[3]}, d[4], n = 0;
    for (int c = 0; c < 4; c++) n += A->pu[c] * A->pu[c];
    if (!(n > 1e-12f)) return;
    mc_qmul(A->pu, inv, d); if (d[3] < 0) { d[1] = -d[1]; d[3] = -d[3]; }
    float delta = 2.0f * atan2f(d[1], d[3]); static const float reparto[4] = {0.4f, 0.0f, 0.3f, 0.3f};
    float G[4]; memcpy(G, pl, 16);                                     /* global del padre, sin corregir */
    for (int k = 0; k < 4; k++) {
        float *s = P->q + 4 * mc_col[k], orig[4] = {s[0], s[1], s[2], s[3]};
        if (!(orig[3] > 0.0f)) { orig[0] = orig[1] = orig[2] = 0; orig[3] = 1; }
        else if (reparto[k] > 0.0f) {
            float h = 0.5f * delta * reparto[k], r[4] = {0, sinf(h), 0, cosf(h)}, gi[4] = {-G[0], -G[1], -G[2], G[3]}, t[4];
            mc_qmul(r, G, t); mc_qmul(gi, t, t); mc_qmul(t, orig, s);
            if (s[3] < 0) for (int c = 0; c < 4; c++) s[c] = -s[c];
        }
        mc_qmul(G, orig, G);
    }
}
/* Ningun tobillo ni puntera por debajo de su altura de reposo: sube la pelvis lo que haga falta (cinematica directa de las piernas). */
static void mc_suelo(McPose *P) {
    if (!mc_xoff || mc_pelvis < 0 || !(P->y > 0.0f) || !(P->q[4 * mc_pelvis + 3] > 0.0f)) return;
    float falta = 0.0f;
    for (int l = 0; l < 2; l++) {
        float G[4], y = P->y; memcpy(G, P->q + 4 * mc_pelvis, 16);
        for (int k = 0; k < 4; k++) {
            int h = mc_pierna[4 * l + k]; if (h < 0 || !(P->q[4 * h + 3] > 0.0f)) break;
            float o[3]; mc_qrot(G, mc_xoff + 3 * (4 * l + k), o); y += o[1]; mc_qmul(G, P->q + 4 * h, G);
            if (k >= 2) { float f = mc_xrep[2 * l + k - 2] - y; if (f > falta) falta = f; }
        }
    }
    P->y += falta;
}

/* tren superior segun apuntar/pitch para la marcha `tipo` en el angulo b (peso w); fase en ciclos (ciclico) o tiempo t (idle) */
static void mc_up(McAcc *A, int tipo, int b, float w, const MotorEntrada *in, float fase, float t) {
    int arma = mc_arma_up[tipo]; if (arma < 0 || !(w > 0.0f)) return;
    int vars[3], n = 0; float ws[3];
    if (!in->apuntar) { vars[0] = 0; ws[0] = 1.0f; n = 1; }
    else {
        float p = in->pitch / 60.0f; if (p > 1) p = 1; if (p < -1) p = -1;
        vars[n] = 2; ws[n++] = 1.0f - fabsf(p);
        if (p > 0.0f) { vars[n] = 1; ws[n++] = p; } else if (p < 0.0f) { vars[n] = 3; ws[n++] = -p; }
    }
    for (int k = 0; k < n; k++) {
        if (!(ws[k] > 0.0f)) continue;
        int i = mc_up_cercano(tipo, arma, vars[k], in->apuntar ? b : 0); if (i < 0) continue;
        const McFl *f = &mc_fl[i]; mc_acum(A, f, tipo == MT_IDLE ? mc_u_t(f, t) : mc_u_ciclo(i, fase), w * ws[k], 2);
    }
}
static int mc_brackets(const int *a, int n, float ang, int *a0, int *a1, float *wa) {
    if (n <= 0) return 0;
    int lo = a[0], hi = a[n - 1];
    if (ang <= (float)a[0]) { *a0 = *a1 = a[0]; *wa = 0; return 1; }
    if (ang >= (float)a[n - 1]) { *a0 = *a1 = a[n - 1]; *wa = 0; return 1; }
    for (int i = 0; i + 1 < n; i++) if (ang >= (float)a[i] && ang <= (float)a[i + 1]) { lo = a[i]; hi = a[i + 1]; break; }
    *a0 = lo; *a1 = hi; *wa = hi > lo ? (ang - (float)lo) / (float)(hi - lo) : 0.0f; return 1;
}
static float mc_wrap(float a) { a = fmodf(a + 180.0f, 360.0f); if (a < 0) a += 360.0f; return a - 180.0f; }

/* Direccion del clip de piernas para un rumbo: un solo clip (mezclar dos con las caderas distintas patina); el resto hasta el rumbo lo gira
   la pelvis (motor_paso). Con histeresis: se cambia al apartarse mas de MC_SECTOR grados. */
#define MC_SECTOR 55.0f
static float mc_sector_de(float ang) {
    float s = MS.sector;
    if (fabsf(mc_wrap(ang - s)) > MC_SECTOR) s = 90.0f * floorf(ang / 90.0f + 0.5f);
    if (fabsf(s) > 135.0f) s = ang < 0.0f ? -180.0f : 180.0f;
    return s;
}
/* pesos de la mezcla de marcha para v y rumbo: flujos de piernas, tipo y angulo de cada uno; devuelve la distancia por ciclo ponderada */
static float mc_pesos(float v, float ang, int *fl, float *wf, int *tipos, int *angs, int *nf) {
    float mw[3] = {0, 0, 0}, zs = 0; *nf = 0; ang = mc_sector_de(ang);
    if (v <= mc_vm[0]) mw[0] = 1; else if (v < mc_vm[1]) { float t = (v - mc_vm[0]) / (mc_vm[1] - mc_vm[0]); mw[0] = 1 - t; mw[1] = t; }
    else if (v < mc_vm[2]) { float t = (v - mc_vm[1]) / (mc_vm[2] - mc_vm[1]); mw[1] = 1 - t; mw[2] = t; } else mw[2] = 1;
    { float k = (fabsf(ang) - (MC_ANG_SPRINT - 10.0f)) / 10.0f; if (k > 1) k = 1; if (k > 0) { mw[1] += mw[2] * k; mw[2] *= 1 - k; } }   /* de lado no se esprinta */
    for (int m = 0; m < 3; m++) {
        if (!(mw[m] > 0.0f)) continue;
        int a0, a1; float wa;
        if (!mc_brackets(mc_bang[m], mc_bn[m], ang, &a0, &a1, &wa)) continue;
        int bs[2] = {a0, a1}; float bw[2] = {1.0f - wa, wa};
        for (int k = 0; k < 2; k++) {
            if (!(bw[k] > 0.0f)) continue;
            int i = -1; for (int j = 0; j < mc_bn[m]; j++) if (mc_bang[m][j] == bs[k]) i = mc_bfl[m][j];
            if (i < 0) continue;
            const float *x = mc_rdx(i);
            float w = mw[m] * bw[k]; zs += w * (x ? x[0] : mc_fl[i].zanc);
            fl[*nf] = i; wf[*nf] = w; tipos[*nf] = MT_WALK + m; angs[*nf] = bs[k]; (*nf)++;
        }
    }
    return zs;
}
/* locomocion: mezcla de marchas por v, de angulos vecinos; devuelve la distancia por ciclo media ponderada */
static float mc_loco(McAcc *A, const MotorEntrada *in) {
    const MotorCfg *c = &motor_cfg; float v = in->v, ang = mc_wrap(in->angulo * c->angulo_signo);   /* el juego mueve de lado y atras sin apuntar */
    int fl[6], tipo[6], b[6], n; float w[6], zs = mc_pesos(v, ang, fl, w, tipo, b, &n);
    for (int k = 0; k < n; k++) { mc_acum(A, &mc_fl[fl[k]], mc_u_ciclo(fl[k], MS.fase), w[k], 1); mc_up(A, tipo[k], b[k], w[k], in, MS.fase, 0.0f); }
    return zs;
}

/* ---------------------------------------------------------------- inercializacion */
/* Cada cambio guarda por hueso la diferencia (vector de giro) entre lo que se estaba escribiendo y el objetivo nuevo, y su velocidad,
   y la apaga con un muelle criticamente amortiguado: el objetivo sigue animandose (nunca se funde desde una pose congelada). */
#define MC_VIDA_FRAC 0.35f                  /* vida media del muelle = fundido_ms * MC_VIDA_FRAC */
#define MC_W_MAX 15.0f                      /* rad/s */
static void mc_log(const float *a, const float *b, float *o) {          /* vector de giro de a * conj(b) */
    float bi[4] = {-b[0], -b[1], -b[2], b[3]}, d[4]; mc_qmul(a, bi, d);
    if (d[3] < 0) for (int c = 0; c < 4; c++) d[c] = -d[c];
    float s = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]), k = s > 1e-7f ? 2.0f * atan2f(s, d[3]) / s : 2.0f;
    for (int c = 0; c < 3; c++) o[c] = d[c] * k;
}
static void mc_exp(const float *v, const float *q, float *o) {          /* giro v aplicado sobre q */
    float a = sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]), k = a > 1e-7f ? sinf(0.5f * a) / a : 0.5f, r[4] = {v[0] * k, v[1] * k, v[2] * k, cosf(0.5f * a)};
    mc_qmul(r, q, o);
}
static void mc_pide(int mascara) { MS.pide |= mascara; }               /* 1 tren inferior (y altura), 2 tren superior */
static void mc_inercia(const McPose *tgt, McPose *res, float dt) {
    float h = motor_cfg.fundido_ms * 0.001f * MC_VIDA_FRAC, y = h > 1e-4f ? 1.3862944f / h : 1e4f, e = expf(-y * dt), idt = dt > 1e-5f ? 1.0f / dt : 0.0f;
    *res = *tgt;
    for (int b = 0; b < mc_nh; b++) {
        const float *q = tgt->q + 4 * b; float *x = MS.off[b], *v = MS.ov[b];
        if (!(q[3] > 0.0f)) { x[0] = x[1] = x[2] = v[0] = v[1] = v[2] = 0.0f; MS.pend[b] = 0; continue; }
        if ((MS.pide & (mc_arriba[b] ? 2 : 1)) && MS.vivo > 2 && MS.ult.q[4 * b + 3] > 0.0f) {   /* cambio: parte de lo que se escribia, un paso mas alla */
            float w[3] = {0, 0, 0}, sig[4];
            if (MS.ult2.q[4 * b + 3] > 0.0f && MS.dt_ant > 1e-5f) { mc_log(MS.ult.q + 4 * b, MS.ult2.q + 4 * b, w); for (int c = 0; c < 3; c++) w[c] /= MS.dt_ant; }
            float n = sqrtf(w[0] * w[0] + w[1] * w[1] + w[2] * w[2]); if (n > MC_W_MAX) for (int c = 0; c < 3; c++) w[c] *= MC_W_MAX / n;
            float paso[3] = {w[0] * dt, w[1] * dt, w[2] * dt}; mc_exp(paso, MS.ult.q + 4 * b, sig); mc_log(sig, q, x);
            for (int c = 0; c < 3; c++) v[c] = w[c];
            MS.pend[b] = 1;
        } else {
            if (MS.pend[b] && MS.tgt_ant.q[4 * b + 3] > 0.0f) {          /* al fotograma siguiente ya se conoce la velocidad del objetivo */
                float w[3]; mc_log(q, MS.tgt_ant.q + 4 * b, w);
                float n = sqrtf(w[0] * w[0] + w[1] * w[1] + w[2] * w[2]) * idt, k = n > MC_W_MAX ? MC_W_MAX / n : 1.0f;
                for (int c = 0; c < 3; c++) v[c] -= w[c] * idt * k;
            }
            MS.pend[b] = 0;
            for (int c = 0; c < 3; c++) { float j1 = v[c] + x[c] * y; float x0 = x[c]; x[c] = e * (x0 + j1 * dt); v[c] = e * (v[c] - j1 * y * dt); }
        }
        if (x[0] != 0.0f || x[1] != 0.0f || x[2] != 0.0f) mc_exp(x, q, res->q + 4 * b);
    }
    if ((MS.pide & 1) && MS.vivo > 2 && MS.ult.y != 0.0f && tgt->y != 0.0f) { MS.offy = MS.ult.y - tgt->y; MS.ovy = 0.0f; }
    else { float j1 = MS.ovy + MS.offy * y, x0 = MS.offy; MS.offy = e * (x0 + j1 * dt); MS.ovy = e * (MS.ovy - j1 * y * dt); }
    if (tgt->y != 0.0f) res->y = tgt->y + MS.offy;
    MS.tgt_ant = *tgt; MS.pide = 0;
}

#include "rda_motor_ik.c"
/* ---------------------------------------------------------------- estados */
static void mc_cambiar(int est, int var) { mc_pide(3); if (est != MS.est) MS.t_est = 0.0f; MS.est = est; MS.var = var; MS.t = 0.0f; MS.u_tr = 0.0f; MS.d_tr = 0.0f; MS.t_sat = 0.0f; MS.i_tr = -1; }
static int mc_flujo_simple(int tipo, int var) {                       /* arma elegida (o la primera disponible) */
    int a = mc_arma_any[tipo];
    for (int k = 0; k < 4; k++) {
        int arma = k == 0 ? a : (k - 1); if (k > 0 && arma == a) continue;
        if (arma < 0) continue;
        for (int i = 0; i < mc_nf; i++) if (mc_fl[i].tipo == tipo && mc_fl[i].var == var && mc_fl[i].arma == arma) return i;
    }
    for (int i = 0; i < mc_nf; i++) if (mc_fl[i].tipo == tipo) return i;
    return -1;
}
/* clip de transicion de esa variante cuyo rumbo esta a MC_TOL_CLIP o menos de `ang`; -1 = no hay (se inercializa) */
static int mc_clip_dir(int tipo, int var, float ang) {
    int mejor = -1, sin = (motor_cfg.arma_pref & 3) == 0;
    for (int paso = 0; paso < 2 && mejor < 0; paso++) {               /* 1: clips de la misma situacion (con o sin arma); 2: cualquiera */
        float d = MC_TOL_CLIP + 0.01f;
        for (int i = 0; i < mc_nf; i++) {
            const McFl *f = &mc_fl[i]; if (f->tipo != tipo || f->var != var || (!paso && (f->arma == 0) != sin)) continue;
            float dd = fabsf(mc_wrap(ang - (float)f->ang)); if (dd < d) { d = dd; mejor = i; }
        }
    }
    return mejor;
}
static int mc_var_v(float v) { return v < 0.5f * (mc_vm[0] + mc_vm[1]) ? 0 : (v < 0.5f * (mc_vm[1] + mc_vm[2]) ? 1 : 2); }
static float mc_dur_est(int tipo, int var) { int i = mc_flujo_simple(tipo, var); return i < 0 ? 0.2f : mc_dur(&mc_fl[i]); }

/* parecido de las piernas (y pelvis) de un flujo en el fotograma u con una pose: 0 = iguales */
static float mc_distancia_piernas(const McAcc *A, const McPose *P) {
    float d = 0.0f;
    for (int k = -1; k < 8; k++) {
        int h = k < 0 ? mc_pelvis : mc_pierna[k]; if (h < 0 || !(A->w[h] > 0.0f) || !(P->q[4 * h + 3] > 0.0f)) continue;
        const float *a = A->q + 4 * h, *b = P->q + 4 * h; float n = sqrtf(a[0] * a[0] + a[1] * a[1] + a[2] * a[2] + a[3] * a[3]);
        if (n > 1e-6f) d += 1.0f - fabsf(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]) / n;
    }
    return d;
}
/* fase del ciclo de marcha cuyas piernas continuan mejor lo que se esta escribiendo (los dos ultimos fotogramas) */
static float mc_fase_cercana(float v, float ang, float dt) {
    int fl[6], tipo[6], b[6], n; float w[6], z = mc_pesos(v, ang, fl, w, tipo, b, &n);
    if (MS.vivo <= 2 || n == 0) return MS.fase;
    float avance = z > 0.2f ? dt * v / z : 0.0f, mejor = 1e9f, fase = MS.fase;
    for (int j = 0; j < 64; j++) {
        float p = (float)j / 64.0f, d = 0.0f;
        for (int paso = 0; paso < 2; paso++) {
            McAcc A; mc_acc_ini(&A); float pp = p - avance * (float)paso;
            for (int k = 0; k < n; k++) mc_acum(&A, &mc_fl[fl[k]], mc_u_ciclo(fl[k], pp), w[k], 1);
#ifdef MC_TRAZA
            mc_ntz = 0;
#endif
            d += mc_distancia_piernas(&A, paso ? &MS.ult2 : &MS.ult);
        }
        if (d < mejor) { mejor = d; fase = p + avance; }
    }
    return fase - floorf(fase);
}
static void mc_a_loco(const MotorEntrada *in, float dt) {
    float fase = mc_fase_cercana(in->v, mc_wrap(in->angulo * motor_cfg.angulo_signo), dt);
    mc_cambiar(ME_LOCO, 0); MS.fase = fase; MS.v_mez = in->v;
}
static void mc_a_reposo(void) { MS.t_idle = 0.0f; mc_cambiar(ME_REPOSO, 0); }

/* el rumbo del muelle se lleva a la representacion mas cercana al rumbo del clip */
static void mc_rumbo_de(float ang) { MS.ang = MS.ang_obj = ang; MS.ang_v = 0.0f; }
static void mc_arrancar(const MotorEntrada *in, float dt) {
    int var = mc_var_v(in->v); float a = MS.raw_ant;
    if (var == 0 && in->v > 0.8f) var = 1;                /* duda andar/correr: se confirma en los primeros instantes */
    if (fabsf(a) > MC_ANG_SPRINT && var == 2) var = 1;
    int i = mc_clip_dir(MT_TRSTART, var, a);
    if (MC_SIN_CLIPS & 1) i = -1;
    if (i < 0) { mc_a_loco(in, dt); return; }
    float t0 = MS.t_ini > 0.15f ? 0.15f : MS.t_ini, d0 = MS.d_ini;
    mc_rumbo_de((float)mc_fl[i].ang + mc_wrap(a - (float)mc_fl[i].ang));
    mc_cambiar(ME_ARRANQUE, var); MS.i_tr = i; MS.t = t0; MS.u_tr = t0 * mc_fl[i].fps; MS.d_tr = d0;
}
/* velocidad (m/s) del clip de arranque `i` a los t segundos, segun su tabla de distancia; < 0 sin RDX3 */
static float mc_v_clip(int i, float t) {
    const McFl *f = &mc_fl[i]; const float *x = mc_rdx(i); if (!x) return -1.0f;
    float d[2];
    for (int k = 0; k < 2; k++) {
        float u = (t + (k ? 0.05f : -0.05f)) * f->fps, fr = 1.0f;
        for (int j = 1; j <= MC_K; j++) if (x[3 + j] >= u) { float a = x[3 + j - 1], b = x[3 + j]; fr = ((float)(j - 1) + (b > a ? (u - a) / (b - a) : 0.0f)) / MC_K; break; }
        d[k] = (fr > 0 ? fr : 0) * x[0];
    }
    return (d[1] - d[0]) * 10.0f;
}
/* marcha del arranque cuyo clip va a la velocidad que lleva la orden; solo cambia si otra se ajusta claramente mejor */
static int mc_marcha_arranque(float v, float t, float ang, int actual) {
    int mejor = actual; float err = 1e9f, err_act = 1e9f;
    for (int var = 0; var < 3; var++) {
        if (var == 2 && fabsf(ang) > MC_ANG_SPRINT) continue;
        int i = mc_clip_dir(MT_TRSTART, var, ang); if (i < 0) continue;
        float vc = mc_v_clip(i, t), e = vc < 0 ? fabsf((float)(var - mc_var_v(v))) : fabsf(v - vc);
        if (var == actual) err_act = e;
        if (e < err) { err = e; mejor = var; }
    }
    if (mejor == 0 && v > 1.35f * mc_vm[0]) return actual ? actual : 1;
    if (mc_var_v(v) == 2 && mejor < 2 && fabsf(ang) <= MC_ANG_SPRINT) return 2;
    return err < err_act - 0.4f ? mejor : actual;
}
/* arranque: fotograma por distancia recorrida, a 0,8x-1,5x del ritmo del clip; devuelve 1 al llegar al final */
static int mc_arranque(float v, float dt) {
    const McFl *f = &mc_fl[MS.i_tr]; const float *x = mc_rdx(MS.i_tr);
    if (!x) { MS.u_tr += dt * f->fps; return MS.u_tr >= (float)(f->n - 1); }
    MS.d_tr += v * dt;
    float u = mc_tabla(x, MS.d_tr / x[0]), lo = MS.u_tr + MC_RITMO_MIN * dt * f->fps, hi = MS.u_tr + MC_RITMO_MAX * dt * f->fps, margen = 0.08f * f->fps;
    if (MS.d_tr < x[0] && (u > hi + margen || u < lo - margen)) MS.t_sat += dt; else MS.t_sat = 0.0f;     /* el ritmo no alcanza */
    if (u < lo) u = lo;
    if (u > hi) u = hi;
    if (u > (float)(f->n - 1)) u = (float)(f->n - 1);
    MS.u_tr = u; return u >= (float)(f->n - 1) - 1e-3f;
}
/* parada: entra en el fotograma que corresponde a lo que ya lleva frenando y que mejor continua las piernas */
static void mc_parar(void) {
    int var = MS.v_sost >= 0.5f * (mc_vm[0] + mc_vm[1]) ? 1 : 0;
    int i = mc_clip_dir(MT_TRSTOP, var, MS.ang);
    if (MC_SIN_CLIPS & 2) i = -1;
    if (i < 0) { mc_cambiar(ME_PARADA, var); return; }                  /* sin clip de ese rumbo: inercia hacia el reposo */
    const McFl *f = &mc_fl[i]; float dur = mc_dur(f), t = MS.t_frena, mejor = 1e9f, u0 = 0.0f, tope = dur - MC_T_MIN - 0.02f;
    if (t > 0.65f * dur) t = 0.65f * dur;
    if (t > tope - 0.1f) t = tope - 0.1f;
    float desde = (t - 0.15f) * f->fps, hasta = (t + 0.1f) * f->fps; if (desde < 0) desde = 0;
    for (float u = desde; u <= hasta && u <= (float)(f->n - 1); u += 0.25f) {
        McAcc A; mc_acc_ini(&A); mc_acum(&A, f, u, 1.0f, 1);
        float d = mc_distancia_piernas(&A, &MS.ult); if (d < mejor) { mejor = d; u0 = u; }
    }
#ifdef MC_TRAZA
    mc_ntz = 0;
#endif
    mc_cambiar(ME_PARADA, var); MS.i_tr = i; MS.t = u0 / (f->fps > 0.01f ? f->fps : 1.0f); MS.u_tr = u0;
    const float *x = mc_rdx(i);                         /* distancia del clip ya recorrida en u0 */
    MS.d_par0 = 0.0f; MS.d_tr = 0.0f;
    if (x) for (int j = 1; j <= MC_K; j++) if (x[3 + j] >= u0) { float a = x[3 + j - 1], b = x[3 + j]; MS.d_par0 = ((float)(j - 1) + (b > a && u0 > a ? (u0 - a) / (b - a) : 0.0f)) / MC_K * x[0]; break; }
}
/* parada: fotograma por la distancia que aun recorre la capsula; quieta, el clip sigue a su ritmo */
static void mc_parada(float v, float dt) {
    const McFl *f = &mc_fl[MS.i_tr]; const float *x = mc_rdx(MS.i_tr); float paso = dt * f->fps, u = MS.u_tr + paso;
    MS.d_tr += v * dt;
    if (x && v > 0.3f) { u = mc_tabla(x, (MS.d_par0 + MS.d_tr) / x[0]); float lo = MS.u_tr + MC_RITMO_MIN * paso, hi = MS.u_tr + 2.0f * paso; if (u < lo) u = lo; if (u > hi) u = hi; }
    else if (x) u = MS.u_tr + 1.2f * paso;
    if (u > (float)(f->n - 1)) u = (float)(f->n - 1);
    MS.u_tr = u;
}
/* rumbo: muelle criticamente amortiguado, desenvuelto con histeresis en +-180. Los saltos grandes no se barren: clip de cambio o inercia. */
static void mc_rumbo(const MotorEntrada *in, float dt) {
    if (!(in->v > motor_cfg.v_arranque)) {                              /* parado el juego no da rumbo util: se conserva */
        if (MS.est == ME_REPOSO) MS.raw_ant = mc_wrap(in->angulo);
        return;
    }
    float raw = mc_wrap(in->angulo);
    if (MS.est == ME_REPOSO || MS.est == ME_GIRO) { MS.raw_ant = raw; mc_rumbo_de(raw); return; }
    float salto = mc_wrap(raw - MS.raw_ant), antes = MS.raw_ant; MS.raw_ant = raw;
    if (fabsf(salto) > 90.0f) {
        mc_rumbo_de(raw);
        int de_lado = fabsf(fabsf(antes) - 90.0f) <= MC_TOL_CLIP && fabsf(fabsf(raw) - 90.0f) <= MC_TOL_CLIP && antes * raw < 0.0f;
        int i = de_lado && MS.est == ME_LOCO && mc_var_v(in->v) > 0 ? mc_clip_dir(MT_TURN, 3, raw) : -1;
        if (i >= 0) { mc_cambiar(ME_CAMBIO, 0); MS.i_tr = i; }
        else if (MS.est == ME_LOCO) mc_a_loco(in, dt);
        else mc_pide(3);
        return;
    }
    float obj = MS.ang_obj + mc_wrap(raw - MS.ang_obj); int cruce = 0;
    if (obj > 180.0f + MC_HIST) { obj -= 360.0f; MS.ang -= 360.0f; cruce = 1; }
    else if (obj < -180.0f - MC_HIST) { obj += 360.0f; MS.ang += 360.0f; cruce = 1; }
    MS.ang_obj = obj;
    float y = 1.3862944f / MC_VIDA_ANG, j0 = MS.ang - obj, j1 = MS.ang_v + j0 * y, e = expf(-y * dt);
    MS.ang = obj + e * (j0 + j1 * dt); MS.ang_v = e * (MS.ang_v - j1 * y * dt);
    if (cruce && MS.est == ME_LOCO) {
        int i = mc_var_v(in->v) > 0 ? mc_clip_dir(MT_TURN, 4, raw) : -1;
        if (i >= 0) { mc_rumbo_de(obj); mc_cambiar(ME_CAMBIO, 0); MS.i_tr = i; }
        else { MotorEntrada s = *in; s.angulo = obj > 179.9f ? 179.9f : (obj < -179.9f ? -179.9f : obj); mc_a_loco(&s, dt); }
    }
}
static void mc_clean(float x, float *dst) { *dst = (x == x && x < 1e6f && x > -1e6f) ? x : 0.0f; }

/* tren superior de un clip que solo trae piernas: de la pose de reposo a la de la marcha segun `m` (0..1) */
static void mc_up_clip(McAcc *A, int tipo_marcha, float m, const MotorEntrada *in, float dt) {
    MotorEntrada quieto = *in; quieto.angulo = 0.0f; MS.t_idle += dt;
    int b = (int)mc_wrap(in->angulo * motor_cfg.angulo_signo);
    mc_up(A, MT_IDLE, 0, 1.0f - m, &quieto, 0.0f, MS.t_idle);
    mc_up(A, tipo_marcha, b, m, in, MS.fase, 0.0f);
}

void motor_paso(const MotorEntrada *e0, float dt, float *pose_out) {
    MotorEntrada in; const MotorCfg *c = &motor_cfg;
    if (!MS.vivo || !pose_out) return;
    if (!mc_preparado) mc_preparar();
    if (!(dt > 0.0f)) dt = 0.0f;
    if (dt > 0.1f) dt = 0.1f;
    in = *e0; mc_clean(in.v, &in.v); if (in.v < 0) in.v = 0; mc_clean(in.pitch, &in.pitch); mc_clean(in.angulo, &in.angulo); mc_clean(in.giro, &in.giro);
    {   /* arma guardada: familia nowep; al sacarla vuelve la de la configuracion. El cambio se funde. */
        static int armada = 1; if (motor_cfg.arma_pref & 3) armada = motor_cfg.arma_pref;
        int quiero = in.sin_arma ? 0 : armada;
        if (quiero != motor_cfg.arma_pref) { motor_cfg.arma_pref = quiero; mc_preparar(); mc_pide(3); if (MS.i_tr >= 0 && MS.est != ME_LOCO) MS.i_tr = -1; }
    }
    in.aire = in.aire != 0; in.sube = in.sube != 0; in.apuntar = in.apuntar != 0;
    if (in.apuntar != MS.apuntar_ant) { mc_pide(2); MS.apuntar_ant = in.apuntar; }                       /* solo el tren superior */
    if (MS.vivo < 3) MS.vivo++;
    MS.t += dt; MS.t_est += dt; MS.t_bajo = in.v < c->v_parada ? MS.t_bajo + dt : 0.0f;
    MS.t_aire = in.aire ? MS.t_aire + dt : 0.0f; MS.t_suelo = in.aire ? 0.0f : MS.t_suelo + dt;
    if (in.v >= 0.9f * MS.v_sost || (MS.t_frena > 0.7f && in.v > c->v_arranque)) { MS.v_sost = in.v; MS.t_frena = 0.0f; }   /* nueva velocidad de crucero */
    else if (in.v < 0.8f * MS.v_sost) MS.t_frena += dt;
    int frena = in.teclas == 2 && MS.v_sost > c->v_arranque && MS.t_frena >= 0.03f && in.v < 0.8f * MS.v_sost;   /* sin teclas pulsadas y la capsula frena */
    if (MS.est == ME_REPOSO && in.v > 0.05f) { MS.t_ini += dt; MS.d_ini += in.v * dt; }
    else if (MS.est == ME_REPOSO) { MS.t_ini = 0.0f; MS.d_ini = 0.0f; MS.v_sost = in.v; MS.t_frena = 0.0f; }
#ifdef MC_TRAZA
    mc_ntz = 0;
#endif
    if (!in.mov_ok) {                                   /* sin matriz del personaje: avanza segun la orden */
        float th = in.angulo * 0.01745329f;
        in.mov[0] = in.mov[3] = 1.0f; in.mov[1] = in.mov[2] = 0.0f; in.mov[4] = -in.v * sinf(th) * dt; in.mov[5] = -in.v * cosf(th) * dt; in.mov_ok = 1;
    }
    mc_rumbo(&in, dt);
    if (fabsf(in.giro) > c->giro_umbral) { MS.t_giro += dt; MS.t_sin_giro = 0.0f; } else { MS.t_sin_giro += dt; if (MS.t_sin_giro > 0.1f) MS.t_giro = 0.0f; }
    in.angulo = MS.ang > 179.9f ? 179.9f : (MS.ang < -179.9f ? -179.9f : MS.ang);            /* desde aqui, el rumbo suavizado */
    { float s = mc_sector_de(mc_wrap(in.angulo * c->angulo_signo));
      if (s != MS.sector && MS.est == ME_LOCO) mc_pide(3);             /* clip nuevo: se funde */
      MS.sector = s; }
    float desvio = MS.i_tr >= 0 ? fabsf(mc_wrap(MS.raw_ant - (float)mc_fl[MS.i_tr].ang)) : 0.0f;
    /* transiciones */
    if (in.aire && MS.est != ME_AIRE && MS.t_aire > MC_T_AIRE) {
        float t = MS.t_aire; mc_cambiar(ME_AIRE, 0); MS.t = t; MS.var_mov = in.v > 1.0f; MS.t_sin_sube = 0.0f;
    } else if (MS.est == ME_AIRE) {
        MS.t_sin_sube = in.sube ? 0.0f : MS.t_sin_sube + dt;
        if (!in.aire && MS.t_suelo > MC_T_SUELO) { float t = MS.t_suelo; mc_cambiar(ME_ATERR, in.v > 1.0f); MS.t = t; }
        else if (MS.var == 0 && MS.t >= MC_T_CAIDA) mc_cambiar(ME_AIRE, 1);      /* caida larga (brazos en alto): un salto normal no llega */
    } else switch (MS.est) {
        case ME_REPOSO:
            if (in.v < 0.2f && MS.t_giro >= MC_T_GIRO && fabsf(in.giro) > c->giro_umbral) mc_cambiar(ME_GIRO, 0);      /* un golpe de raton no es un giro */
            else if (in.v > c->v_arranque) mc_arrancar(&in, dt);
            break;
        case ME_ARRANQUE:
            if (MS.t_bajo > MC_T_PARADA) { mc_parar(); break; }
            if (MS.t < MC_T_ELIGE) {                      /* la marcha se confirma con la velocidad de los primeros instantes */
                int var = MS.t >= 0.1f ? mc_marcha_arranque(in.v, MS.t, MS.raw_ant, MS.var) : MS.var;
                int i = var != MS.var || desvio > MC_TOL_CLIP ? mc_clip_dir(MT_TRSTART, var, MS.raw_ant) : -1;
                if (i >= 0 && i != MS.i_tr) { float t = MS.t, d = MS.d_tr; mc_cambiar(ME_ARRANQUE, var); MS.i_tr = i; MS.t = t; MS.d_tr = d; MS.u_tr = t * mc_fl[i].fps; mc_rumbo_de(MS.raw_ant); }
            }
            if (MS.t_est >= MC_T_MIN && MS.t_bajo == 0.0f && (MS.t_sat >= 0.1f || desvio > MC_DESVIO)) mc_a_loco(&in, dt);
            else if (mc_arranque(in.v, dt)) mc_a_loco(&in, dt);
            break;
        case ME_LOCO:
            if (MS.t_bajo > MC_T_PARADA || frena) { mc_parar(); MS.v_min = in.v; }
            break;
        case ME_PARADA:
            if (in.v < MS.v_min) MS.v_min = in.v;
            if (in.v > c->v_arranque && (in.teclas ? in.teclas == 1 && MS.t_est > 0.1f : in.v > MS.v_min + 1.0f)) mc_a_loco(&in, dt);   /* vuelve a moverse */
            else if (MS.i_tr < 0 ? MS.t >= MC_T_MIN : MS.u_tr >= (float)(mc_fl[MS.i_tr].n - 1) - 1e-3f) mc_a_reposo();
            break;
        case ME_CAMBIO:
            if (MS.t_bajo > MC_T_PARADA) mc_parar();
            else if (MS.i_tr < 0 || MS.t >= mc_dur(&mc_fl[MS.i_tr]) || (MS.t_est >= MC_T_MIN && desvio > MC_DESVIO)) mc_a_loco(&in, dt);
            break;
        case ME_GIRO:
            if (in.v > c->v_arranque) mc_arrancar(&in, dt);
            else if (MS.t >= mc_dur_est(MT_TURN, 0)) { if (MS.t_sin_giro < 0.1f) mc_cambiar(ME_GIRO, 0); else mc_a_reposo(); }     /* sigue girando: otro paso, sin volver a reposo */
            else if (MS.t >= 0.25f && MS.t_sin_giro > 0.2f) mc_a_reposo();
            break;
        case ME_ATERR: {
            float dur = mc_dur_est(MT_JLAND, MS.var);
            int pronto = MS.var == 0 && in.v > mc_vm[0] && MS.t >= 0.4f * dur;          /* aterrizo parado y ya anda */
            if (pronto || (MS.t >= dur && in.v > c->v_arranque)) mc_a_loco(&in, dt);
            else if (MS.t >= dur || (MS.var == 1 && MS.t_bajo > MC_T_PARADA)) mc_a_reposo();
            break; }
        default: break;
    }
    /* componer el objetivo */
    McAcc A; McPose tgt, res; mc_acc_ini(&A); MotorEntrada idle_in = in; idle_in.angulo = 0.0f;
    switch (MS.est) {
        case ME_REPOSO:
            MS.t_idle += dt; { int i = -1, a = mc_arma_low[MT_IDLE];
              for (int k = 0; k < mc_nf; k++) if (mc_fl[k].tipo == MT_IDLE && mc_fl[k].parte == MP_LOW && mc_fl[k].arma == a) { i = k; break; }
              if (i >= 0) mc_acum(&A, &mc_fl[i], mc_u_t(&mc_fl[i], MS.t_idle), 1.0f, 1); }
            mc_up(&A, MT_IDLE, 0, 1.0f, &idle_in, 0.0f, MS.t_idle); break;
        case ME_ARRANQUE: case ME_PARADA: case ME_GIRO: case ME_CAMBIO: {
            int i = MS.est == ME_GIRO ? mc_flujo_simple(MT_TURN, 0) : MS.i_tr;
            if (i < 0) { int k = -1; for (int j = 0; j < mc_nf; j++) if (mc_fl[j].tipo == MT_IDLE && mc_fl[j].parte == MP_LOW && mc_fl[j].arma == mc_arma_low[MT_IDLE]) { k = j; break; }
                         MS.t_idle += dt; if (k >= 0) mc_acum(&A, &mc_fl[k], mc_u_t(&mc_fl[k], MS.t_idle), 1.0f, 1);
                         mc_up(&A, MT_IDLE, 0, 1.0f, &idle_in, 0.0f, MS.t_idle); break; }
            if (MS.est == ME_PARADA) mc_parada(in.v, dt);
            const McFl *f = &mc_fl[i]; float u = MS.est == ME_ARRANQUE || MS.est == ME_PARADA ? MS.u_tr : mc_u_t(f, MS.t), m = u / (float)(f->n - 1); if (m > 1) m = 1;
            if (f->parte == MP_LOW) {
                mc_acum(&A, f, u, 1.0f, 1);
                mc_up_clip(&A, MT_WALK + (MS.est == ME_CAMBIO ? 1 : (MS.var > 2 ? 2 : MS.var)), MS.est == ME_ARRANQUE ? m : (MS.est == ME_PARADA ? 1.0f - m : 1.0f), &in, dt);
                if (MS.est != ME_PARADA) {                  /* fase del tren superior al paso de la marcha destino */
                    int fl[6], tipo[6], b[6], n; float w[6], z = mc_pesos(in.v, mc_wrap(in.angulo * c->angulo_signo), fl, w, tipo, b, &n);
                    if (z > 0.2f) MS.fase += dt * in.v / z;
                    MS.fase -= floorf(MS.fase);
                }
            } else {
                mc_acum(&A, f, u, 1.0f, in.apuntar ? 1 : 0);
                if (in.apuntar) { MS.t_idle += dt; mc_up(&A, MT_IDLE, 0, 1.0f, &idle_in, 0.0f, MS.t_idle); }
            }
            break; }
        case ME_LOCO: {
            int dudoso = in.v < c->v_parada && MS.t_bajo <= MC_T_PARADA;       /* bache corto: el paso sigue */
            if (!dudoso && !(MS.t_frena > 0.0f && MS.t_frena < 0.5f && in.v < 0.5f * MS.v_sost)) MS.v_mez += (in.v - MS.v_mez) * (1.0f - expf(-0.6931472f * dt / MC_VIDA_V));
            MotorEntrada m = in; m.v = MS.v_mez;
            if (MS.t > 0.0f) {                       /* la fase avanza antes de componer (el dt del juego varia); al entrar ya viene puesta */
                int fl[6], tipo[6], b[6], n; float w[6], z = mc_pesos(m.v, mc_wrap(m.angulo * c->angulo_signo), fl, w, tipo, b, &n);
                if (z > 0.2f) MS.fase += dt * (dudoso ? MS.v_mez : in.v) / z;
                MS.fase -= floorf(MS.fase);
            }
            mc_loco(&A, &m); break; }
        case ME_AIRE: case ME_ATERR: {
            int tipo = MS.est == ME_AIRE ? (MS.var == 0 ? MT_JMID : MT_JFALL) : MT_JLAND;
            int i = mc_flujo_simple(tipo, MS.est == ME_AIRE ? (MS.var == 0 ? MS.var_mov : 0) : MS.var);
            if (i >= 0) mc_acum(&A, &mc_fl[i], mc_u_t(&mc_fl[i], MS.t), 1.0f, 0);
            break; }
    }
    mc_acc_pose(&A, &tgt);
    if (MS.est == ME_LOCO && mc_pelvis >= 0 && tgt.q[4 * mc_pelvis + 3] > 0.0f) {      /* la cadera apunta al rumbo real; el pecho lo repone mc_pecho */
        float r = mc_wrap(mc_wrap(in.angulo * c->angulo_signo) - MS.sector), h = 0.5f * r * 0.01745329f, g[4] = {0, sinf(h), 0, cosf(h)}, *q = tgt.q + 4 * mc_pelvis;
        mc_qmul(g, q, q); if (q[3] < 0.0f) for (int k = 0; k < 4; k++) q[k] = -q[k];
    }
    mc_pecho(&tgt, &A);
    mc_inercia(&tgt, &res, dt);
#ifdef MC_TRAZA
    mc_tz_wp = 0.0f;
#endif
    if (MS.est != ME_AIRE) mc_suelo(&res);
    for (int h = 0; h < mc_nh * 4; h++) if (!(res.q[h] == res.q[h])) res.q[h] = 0.0f;                 /* sin NaN */
    for (int h = 0; h < mc_nh; h++) if (res.q[4 * h + 3] < 0.0f) for (int k = 0; k < 4; k++) res.q[4 * h + k] = -res.q[4 * h + k];
    MS.ult2 = MS.ult; MS.ult = res; MS.dt_ant = dt;      /* sin IK: la inercia no debe verlo */
    MS.agach += ((in.agachado && !in.aire ? 1.0f : 0.0f) - MS.agach) * (1.0f - expf(-dt / 0.09f));
    mk_agachar(&res, MS.agach);
    mk_pies(&res, &in, dt); mk_mano(&res);
    memcpy(pose_out, res.q, (size_t)mc_nh * 16); pose_out[mc_nh * 4] = 0.0f; mc_clean(res.y, &pose_out[mc_nh * 4 + 1]); pose_out[mc_nh * 4 + 2] = 0.0f;
}
