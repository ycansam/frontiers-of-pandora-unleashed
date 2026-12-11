/* Motor de pose Dunia (Fase 0). [rda] motor=1 + motor_idx=<rda_motor.idx> + motor_huesos=<rda_motor_huesos.txt> + poses=<rda_poses.bin> (reposo)
   + motor_flujo=<n> (flujo de reposo de rda_poses.bin, por defecto 1) + motor_min_ms=<4> + motor_prueba=1 (pose fija de reposo + C_head +-30 grados en Y a 0,5 Hz).
   .idx "RDPM": u32 nclips; por clip: u8 espejo, u8 0, u16 n; n x {u16 hueso, u8 tipo (0 rot, 1 tra), u8 nfloats (3|4), u32 offset ACL}.
   Incluido desde afopkit.c ANTES de rda_dyn.c (rda_dyn_bind/tick/clear/report delegan aqui con motor=1). Usa say, g_base, math. */
/* Fase 1: con motor_prueba=0 y motor_flujos=<rda_motor_flujos.bin> corre el nucleo (rda_motor_core.c, maquina de estados) y escribe su pose en TODAS las entradas.
   Entrada del nucleo: g_mt_in (MotorEntrada) rellenada por motor_set_entrada(...), por motor_entrada=fichero (work/anim_vars.txt, se relee cada 100 ms; claves
   MovementSpeed IsInJump HeightToGround IsZoomingIn AimVector RateOfTurn TurnAngle) o por motor_entrada=sintetico (guion de simulacion).
   Otras claves: motor_vars=<ruta anim_vars.txt>, motor_arma=0-3 (nowep stdissue medwep lrgwep), motor_v_walk/run/sprint, motor_fundido_ms, motor_giro_umbral,
   motor_angulo_signo, motor_agachado=pie, motor_pelvis_y=1 (escribe la Y de la pelvis; X/Z no se tocan).
   motor_entrada=juego (variables y teclas reales) y motor_grabar=<ruta>: ver rda_motor_entrada.c.
   Diagnostico en vivo (rda_live.txt): congelar=1 no avanza el nucleo y reescribe la ultima pose; congelar=2 no escribe nada; 0 o sin clave, normal. */
#include "rda_motor_core.c"
#include "rda_motor_guion.c"
#include "rda_motor_entrada.c"
typedef struct { BYTE *at; WORD hueso; BYTE nf, tipo; } MtEnt;
static MotorEntrada g_mt_in; static int g_mt_core, g_mt_modo, g_mt_pelvis_y = 1, g_mt_sube_ant; static float *g_mt_pose; static char g_mt_vars[MAX_PATH];
static LARGE_INTEGER g_mt_vt; static double g_mt_hprev = -1.0;
void motor_set_entrada(float v, int aire, int sube, int apuntar, float pitch, float angulo, float giro, int agachado) {
    g_mt_in.v = v; g_mt_in.aire = aire; g_mt_in.sube = sube; g_mt_in.apuntar = apuntar; g_mt_in.pitch = pitch; g_mt_in.angulo = angulo; g_mt_in.giro = giro; g_mt_in.agachado = agachado;
}
/* lee anim_vars.txt (lineas clave=valor; el valor puede llevar sufijo " tN") y rellena g_mt_in */
static void mt_leer_vars(double dt) {
    char buf[2048]; DWORD got = 0; HANDLE h = CreateFileA(g_mt_vars, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return;
    BOOL ok = ReadFile(h, buf, sizeof buf - 1, &got, NULL); CloseHandle(h); if (!ok || !got) return; buf[got] = 0;
    float vel = g_mt_in.v, rot = 0, tang = 0, hgt = 0, ax = 0, ay = 0, az = 0, aw = 0; int salto = 0, zoom = 0;
    for (char *l = strtok(buf, "\r\n"); l; l = strtok(NULL, "\r\n")) {
        char *e = strchr(l, '='); if (!e) continue; *e = 0; const char *k = l, *v = e + 1;
        if (!strcmp(k, "MovementSpeed")) vel = (float)atof(v); else if (!strcmp(k, "IsInJump")) salto = atoi(v) != 0; else if (!strcmp(k, "HeightToGround")) hgt = (float)atof(v);
        else if (!strcmp(k, "IsZoomingIn")) zoom = atoi(v) != 0; else if (!strcmp(k, "RateOfTurn")) rot = (float)atof(v); else if (!strcmp(k, "TurnAngle")) tang = (float)atof(v);
        else if (!strcmp(k, "AimVector")) sscanf(v, "%f,%f,%f,%f", &ax, &ay, &az, &aw);
    }
    float pit = ay > 1.0f ? 1.0f : (ay < -1.0f ? -1.0f : ay); pit = (float)(asin((double)pit) * 57.29577951308232);
    if (pit > 60.0f) pit = 60.0f;
    if (pit < -60.0f) pit = -60.0f;
    int sube = g_mt_sube_ant;
    if (g_mt_hprev >= 0.0 && dt > 1e-4) { double d = (double)hgt - g_mt_hprev; if (d > 0.01) sube = 1; else if (d < -0.01) sube = 0; }
    g_mt_hprev = (double)hgt; g_mt_sube_ant = sube;
    g_mt_in.v = vel; g_mt_in.aire = salto || hgt > 0.3f; g_mt_in.sube = sube; g_mt_in.apuntar = zoom; g_mt_in.pitch = pit; g_mt_in.angulo = zoom ? tang : 0.0f; g_mt_in.giro = rot;
}
static int g_mt_on, g_mt_prueba, g_mt_head = -1;
static int g_mt_soldado;      /* [rda] motor_soldado=1: alojado en el animsys del soldado (esqueleto humano completo) */
static DWORD g_mt_nh_live;
static DWORD g_mt_nh, g_mt_nclips, g_mt_min_ms = 4, *g_mt_pos;
static BYTE *g_mt_idx;
static float *g_mt_q;                 /* nh*4: reposo (xyzw, w>=0) por hueso de motor_huesos; w<=0 = sin dato */
static float *g_mt_o4, *g_mt_o3;      /* por tick: cuaternion final de 4 floats y xyz saneado para 3f */
static MtEnt *g_mt_ent; static size_t g_mt_n, g_mt_cap; static int g_mt_clips;
static LARGE_INTEGER g_mt_f, g_mt_last, g_mt_t0, g_mt_log;
static ULONGLONG g_mt_escr, g_mt_escr_ant, g_mt_us, g_mt_fr;

static BYTE *mt_leer(const char *path, DWORD *sz_out) {
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { say("motor: no se abre %s", path); return NULL; }
    DWORD sz = GetFileSize(h, NULL), got = 0; BYTE *m = (BYTE *)VirtualAlloc(NULL, sz + 1, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    int ok = m && ReadFile(h, m, sz, &got, NULL) && got == sz; CloseHandle(h);
    if (!ok) { say("motor: lectura incorrecta de %s", path); return NULL; }
    m[sz] = 0; *sz_out = sz; return m;
}

static int mt_reserva(size_t need) {
    if (need <= g_mt_cap) return 1;
    size_t nc = g_mt_cap ? g_mt_cap * 2 : 262144; while (nc < need) nc *= 2;
    MtEnt *m = (MtEnt *)VirtualAlloc(NULL, nc * sizeof(MtEnt), MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!m) return 0;
    if (g_mt_ent) { memcpy(m, g_mt_ent, g_mt_n * sizeof(MtEnt)); VirtualFree(g_mt_ent, 0, MEM_RELEASE); }
    g_mt_ent = m; g_mt_cap = nc; return 1;
}

/* ordenes en vivo (motor_live=, por defecto work/rda_live.txt; se relee cada 200 ms): modo=ciclo|manual|ini, v apuntar aire sube pitch angulo giro, recargar=<n>.
   Cambiar `recargar` vuelve a cargar motor_flujos sin reiniciar el juego. congelar=0|1|2 (ver cabecera). */
static char g_mt_live[MAX_PATH], g_mt_rf[MAX_PATH]; static int g_mt_modo_ini, g_mt_rec = -1, g_mt_congelar; static LARGE_INTEGER g_mt_lt;
static BYTE *mt_leer(const char *path, DWORD *sz_out);
static void mt_recargar(void) {
    DWORD sz; BYTE *fb = mt_leer(g_mt_rf, &sz); if (!fb) return;
    int r = motor_cargar(fb, sz);
    if (r || motor_nhuesos() != (int)g_mt_nh_live) { g_mt_core = 0; say("motor: recarga fallida (%d)", r); return; }
    g_mt_core = 1; say("motor: recargado %s, %d flujos", g_mt_rf, motor_nflujos());
}
static void mt_ordenes(void) {
    char buf[1024]; DWORD got = 0; HANDLE h = CreateFileA(g_mt_live, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return;
    BOOL ok = ReadFile(h, buf, sizeof buf - 1, &got, NULL); CloseHandle(h); if (!ok || !got) return; buf[got] = 0;
    MotorEntrada in; memset(&in, 0, sizeof in); int modo = -1, rec = g_mt_rec, cong = 0;
    for (char *l = strtok(buf, "\r\n"); l; l = strtok(NULL, "\r\n")) {
        char *e = strchr(l, '='); if (!e) continue; *e = 0; const char *v = e + 1;
        if (!strcmp(l, "modo")) modo = !strcmp(v, "ciclo") ? 2 : (!strcmp(v, "manual") ? 3 : g_mt_modo_ini);
        else if (!strcmp(l, "v")) in.v = (float)atof(v); else if (!strcmp(l, "apuntar")) in.apuntar = atoi(v); else if (!strcmp(l, "aire")) in.aire = atoi(v);
        else if (!strcmp(l, "sube")) in.sube = atoi(v); else if (!strcmp(l, "pitch")) in.pitch = (float)atof(v); else if (!strcmp(l, "angulo")) in.angulo = (float)atof(v);
        else if (!strcmp(l, "giro")) in.giro = (float)atof(v); else if (!strcmp(l, "recargar")) rec = atoi(v);
        else if (!strcmp(l, "congelar")) cong = atoi(v);
    }
    if (cong != g_mt_congelar) { g_mt_congelar = cong; say("motor: congelar=%d", cong); }
    if (modo >= 0) g_mt_modo = modo;
    if (g_mt_modo == 3) g_mt_in = in;
    if (rec != g_mt_rec) { int primera = g_mt_rec < 0; g_mt_rec = rec; if (!primera) mt_recargar(); }
}
/* reposo = fotograma 0 del flujo `motor_flujo` de rda_poses.bin, por nombre de hueso de la lista de motor_huesos */
static void rda_mt_load(const char *ini) {
    char ri[MAX_PATH], rh[MAX_PATH], rp[MAX_PATH]; DWORD szi, szh, szp;
    GetPrivateProfileStringA("rda", "motor_idx", "", ri, sizeof ri, ini); GetPrivateProfileStringA("rda", "motor_huesos", "", rh, sizeof rh, ini);
    GetPrivateProfileStringA("rda", "poses", "", rp, sizeof rp, ini);
    g_mt_min_ms = (DWORD)GetPrivateProfileIntA("rda", "motor_min_ms", 4, ini); g_mt_prueba = GetPrivateProfileIntA("rda", "motor_prueba", 0, ini);
    int flujo = GetPrivateProfileIntA("rda", "motor_flujo", 1, ini);
    BYTE *x = mt_leer(ri, &szi), *th = mt_leer(rh, &szh), *pb = mt_leer(rp, &szp);
    if (!x || !th || !pb || szi < 8 || memcmp(x, "RDPM", 4) || szp < 12 || *(DWORD *)pb != 1) { say("motor: ficheros incorrectos"); return; }
    DWORD nh = 0; for (DWORD i = 0; i < szh; i++) if (th[i] == '\n') nh++;
    if (szh && th[szh - 1] != '\n') nh++;
    char (*nom)[64] = (char (*)[64])VirtualAlloc(NULL, (nh + 1) * 64, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    float *q = (float *)VirtualAlloc(NULL, (nh + 1) * 16, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    float *o4 = (float *)VirtualAlloc(NULL, (nh + 1) * 16, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    float *o3 = (float *)VirtualAlloc(NULL, (nh + 1) * 16, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!nom || !q || !o4 || !o3) return;
    { DWORD k = 0, c = 0; for (DWORD i = 0; i <= szh && k < nh; i++) { if (i == szh || th[i] == '\n') { nom[k][c] = 0; k++; c = 0; } else if (th[i] != '\r' && c < 63) nom[k][c++] = (char)th[i]; } }
    DWORD np = *(DWORD *)(pb + 4), p = 8;
    DWORD *nomoff = (DWORD *)VirtualAlloc(NULL, (np + 1) * 4, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE); if (!nomoff) return;
    for (DWORD i = 0; i < np; i++) { if (p + 2 > szp) return; nomoff[i] = p; p += 2 + *(WORD *)(pb + p); }
    if (p + 4 > szp) return;
    DWORD nf = *(DWORD *)(pb + p); p += 4;
    if (flujo < 0 || (DWORD)flujo >= nf) { say("motor: motor_flujo=%d fuera de rango (%lu flujos)", flujo, (unsigned long)nf); return; }
    for (int f = 0; f < flujo; f++) { p += 2 + *(WORD *)(pb + p); DWORD n = *(DWORD *)(pb + p + 4); p += 8 + n * np * 16; if (p > szp) return; }
    p += 2 + *(WORD *)(pb + p); DWORD fn = *(DWORD *)(pb + p + 4); p += 8;
    if (fn < 1 || p + np * 16 > szp) return;
    const float *f0 = (const float *)(pb + p); int hallados = 0;
    for (DWORD k = 0; k < nh; k++) {
        q[4 * k + 3] = 0.0f;
        for (DWORD j = 0; j < np; j++) {
            WORD l = *(WORD *)(pb + nomoff[j]); if (l != strlen(nom[k]) || memcmp(pb + nomoff[j] + 2, nom[k], l)) continue;
            memcpy(q + 4 * k, f0 + 4 * j, 16); if (q[4 * k + 3] > 0.0f) hallados++;
            break;
        }
        if (!strcmp(nom[k], "C_head")) g_mt_head = (int)k;
    }
    if (!g_mt_prueba) {
        char rf[MAX_PATH], me[64], tmp[32]; DWORD szf; GetPrivateProfileStringA("rda", "motor_flujos", "", rf, sizeof rf, ini); GetPrivateProfileStringA("rda", "motor_entrada", "", me, sizeof me, ini);
        GetPrivateProfileStringA("rda", "motor_vars", "C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/anim_vars.txt", g_mt_vars, sizeof g_mt_vars, ini);
        g_mt_soldado = GetPrivateProfileIntA("rda", "motor_soldado", 0, ini);
        motor_cfg.arma_pref = GetPrivateProfileIntA("rda", "motor_arma", 1, ini); motor_cfg.fundido_ms = (float)GetPrivateProfileIntA("rda", "motor_fundido_ms", 200, ini);
        GetPrivateProfileStringA("rda", "motor_v_walk", "1.5", tmp, sizeof tmp, ini); motor_cfg.v_walk = (float)atof(tmp);
        GetPrivateProfileStringA("rda", "motor_v_run", "4.0", tmp, sizeof tmp, ini); motor_cfg.v_run = (float)atof(tmp);
        GetPrivateProfileStringA("rda", "motor_v_sprint", "7.0", tmp, sizeof tmp, ini); motor_cfg.v_sprint = (float)atof(tmp);
        GetPrivateProfileStringA("rda", "motor_giro_umbral", "0.5", tmp, sizeof tmp, ini); motor_cfg.giro_umbral = (float)atof(tmp);
        GetPrivateProfileStringA("rda", "motor_angulo_signo", "1", tmp, sizeof tmp, ini); motor_cfg.angulo_signo = (float)atof(tmp);
        g_mt_pelvis_y = GetPrivateProfileIntA("rda", "motor_pelvis_y", 1, ini);
        motor_cfg.ik_mano = (float)GetPrivateProfileIntA("rda", "motor_ik_mano", 1, ini); motor_cfg.ik_pies = GetPrivateProfileIntA("rda", "motor_ik_pies", 1, ini);
        GetPrivateProfileStringA("rda", "motor_live", "C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/rda_live.txt", g_mt_live, sizeof g_mt_live, ini);
        lstrcpynA(g_mt_rf, rf, sizeof g_mt_rf); g_mt_nh_live = nh;
        g_mt_modo = !strcmp(me, "fichero") ? 1 : (!strcmp(me, "sintetico") ? 2 : (!strcmp(me, "juego") ? 4 : 0)); g_mt_modo_ini = g_mt_modo;
        me_load(ini);
        BYTE *fb = rf[0] ? mt_leer(rf, &szf) : NULL;
        if (fb) {
            int r = motor_cargar(fb, szf);
            if (r) say("motor: motor_cargar fallo (%d)", r);
            else if ((DWORD)motor_nhuesos() != nh) say("motor: el .bin de flujos tiene %d huesos y motor_huesos %lu", motor_nhuesos(), (unsigned long)nh);
            else {
                g_mt_pose = (float *)VirtualAlloc(NULL, (nh * 4 + 8) * 4, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE); g_mt_core = g_mt_pose != NULL;
                say("motor: nucleo cargado, %d flujos, entrada=%s, arma=%d, pelvis_y=%d", motor_nflujos(), me[0] ? me : "motor_set_entrada", motor_cfg.arma_pref, g_mt_pelvis_y);
            }
        } else say("motor: sin motor_flujos (prueba=0): no se escribe nada");
    }
    DWORD nc = *(DWORD *)(x + 4), s = 8; DWORD *pos = (DWORD *)VirtualAlloc(NULL, (nc + 1) * 4, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!pos) return;
    for (DWORD i = 0; i < nc; i++) {
        if (s + 4 > szi) { say("motor: .idx truncado en el clip %lu", (unsigned long)i); return; }
        pos[i] = s; s += 4 + 8 * (DWORD)(*(WORD *)(x + s + 2));
        if (s > szi) { say("motor: .idx truncado en el clip %lu", (unsigned long)i); return; }
    }
    g_mt_nh = nh; g_mt_q = q; g_mt_o4 = o4; g_mt_o3 = o3; g_mt_idx = x; g_mt_pos = pos; g_mt_nclips = nc; g_mt_on = 1;
    QueryPerformanceFrequency(&g_mt_f); QueryPerformanceCounter(&g_mt_t0); g_mt_last = g_mt_log = g_mt_t0;
    say("motor: %lu huesos (%d con reposo), %lu clips en el idx, flujo %d, min_ms=%lu, prueba=%d, C_head=%d", (unsigned long)nh, hallados, (unsigned long)nc, flujo, (unsigned long)g_mt_min_ms, g_mt_prueba, g_mt_head);
}

static void rda_mt_clear(void) { g_mt_n = 0; g_mt_clips = 0; }

static void rda_mt_bind(int i, BYTE *nq) {
    if (i < 0 || (DWORD)i >= g_mt_nclips) return;
    BYTE *r = g_mt_idx + g_mt_pos[i]; WORD n = *(WORD *)(r + 2); size_t antes = g_mt_n;
    if (!mt_reserva(g_mt_n + n)) return;
    for (WORD k = 0; k < n; k++) {
        BYTE *e = r + 4 + 8 * k; WORD h = *(WORD *)e; if (h >= g_mt_nh) continue;
        MtEnt *t = &g_mt_ent[g_mt_n++]; t->at = nq + *(DWORD *)(e + 4); t->hueso = h; t->tipo = e[2]; t->nf = e[3];
    }
    if (g_mt_n > antes) g_mt_clips++;
}

static void rda_mt_report(void) { say("motor: %d entradas en %d clips", (int)g_mt_n, g_mt_clips); }

/* r = a * b (xyzw); p += q . v */
static void mt_mul(const float *a, const float *b, float *r) {
    float x = a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], y = a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0];
    float z = a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], w = a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2];
    r[0] = x; r[1] = y; r[2] = z; r[3] = w;
}
static void mt_rot(const float *q, const float *v, float *p) {
    float tx = 2 * (q[1] * v[2] - q[2] * v[1]), ty = 2 * (q[2] * v[0] - q[0] * v[2]), tz = 2 * (q[0] * v[1] - q[1] * v[0]);
    p[0] += v[0] + q[3] * tx + q[1] * tz - q[2] * ty; p[1] += v[1] + q[3] * ty + q[2] * tx - q[0] * tz; p[2] += v[2] + q[3] * tz + q[0] * ty - q[1] * tx;
}

static void rda_mt_tick(void) {
    if (!g_mt_n || (!g_mt_prueba && !g_mt_core && g_mt_rec < 0)) return;
    LARGE_INTEGER t0; QueryPerformanceCounter(&t0);
    double dms = (double)(t0.QuadPart - g_mt_last.QuadPart) * 1000.0 / (double)g_mt_f.QuadPart;
    if (dms < (double)g_mt_min_ms) return;
    g_mt_last = t0;
    double seg = (double)(t0.QuadPart - g_mt_t0.QuadPart) / (double)g_mt_f.QuadPart;
    if (g_mt_core) {
        float dt = (float)(dms * 0.001);
        if ((double)(t0.QuadPart - g_mt_lt.QuadPart) * 1000.0 / (double)g_mt_f.QuadPart >= 200.0) { g_mt_lt = t0; mt_ordenes(); if (!g_mt_core) return; }
        if (g_mt_congelar == 2) return;                    /* nada escrito: se ve lo que quedo en los bloques */
        if (g_mt_congelar != 1) {                          /* 1: g_mt_pose/o4/o3 conservan la ultima pose y se reescriben */
        if (g_mt_modo == 2) motor_guion((float)seg, &g_mt_in);
        else if (g_mt_modo == 1 && (double)(t0.QuadPart - g_mt_vt.QuadPart) * 1000.0 / (double)g_mt_f.QuadPart >= 100.0) {
            mt_leer_vars((double)(t0.QuadPart - g_mt_vt.QuadPart) / (double)g_mt_f.QuadPart); g_mt_vt = t0;
        }
        else if (g_mt_modo == 4) me_leer(&g_mt_in, dt);
        motor_paso(&g_mt_in, dt, g_mt_pose);
        me_grabar(&g_mt_in, motor_estado(), motor_fase(), g_mt_modo == 4);
        for (DWORD k = 0; k < g_mt_nh; k++) {
            const float *q = g_mt_pose + 4 * k;
            if (q[3] <= 0.0f) { g_mt_o4[4 * k + 3] = 0.0f; continue; }
            memcpy(g_mt_o4 + 4 * k, q, 16);
            float x3 = q[0], y3 = q[1], z3 = q[2], m2 = x3 * x3 + y3 * y3 + z3 * z3;
            if (m2 > 0.999998f) { float f = sqrtf(0.999998f / m2); x3 *= f; y3 *= f; z3 *= f; }
            g_mt_o3[4 * k] = x3; g_mt_o3[4 * k + 1] = y3; g_mt_o3[4 * k + 2] = z3;
        }
        }
    } else
    for (DWORD k = 0; k < g_mt_nh; k++) {
        const float *q = g_mt_q + 4 * k; float v[4];
        if (q[3] <= 0.0f) { g_mt_o4[4 * k + 3] = 0.0f; continue; }
        memcpy(v, q, 16);
        if ((int)k == g_mt_head) {                    /* q * giro Y: +-30 grados a 0,5 Hz */
            float th = 0.5235988f * (float)sin(3.14159265358979 * seg), s = sinf(th * 0.5f), c = cosf(th * 0.5f);
            v[0] = q[0] * c - q[2] * s; v[1] = q[3] * s + q[1] * c; v[2] = q[2] * c + q[0] * s; v[3] = q[3] * c - q[1] * s;
        }
        float n2 = v[0] * v[0] + v[1] * v[1] + v[2] * v[2] + v[3] * v[3];
        if (n2 > 1e-12f) { float inv = 1.0f / sqrtf(n2); if (v[3] < 0.0f) inv = -inv; for (int c = 0; c < 4; c++) v[c] *= inv; }
        memcpy(g_mt_o4 + 4 * k, v, 16);
        float x3 = v[0], y3 = v[1], z3 = v[2], m2 = x3 * x3 + y3 * y3 + z3 * z3;
        if (m2 > 0.999998f) { float f = sqrtf(0.999998f / m2); x3 *= f; y3 *= f; z3 *= f; }
        g_mt_o3[4 * k] = x3; g_mt_o3[4 * k + 1] = y3; g_mt_o3[4 * k + 2] = z3;
    }
    if (g_mt_core && !g_mt_soldado) {   /* pulgar: FOP toma la pista fingerThumb_01 como hija de la MANO (el Na'vi no tiene ThumbBase), asi que se escribe base*q.
                          Medido en el esqueleto que dibuja: sin esto, 140 grados girado; con la formula, 0. */
        static int ib[2] = {-1, -1}, it[2] = {-1, -1};
        if (it[0] < 0) for (DWORD k = 0; k < g_mt_nh; k++) for (int l = 0; l < 2; l++) {
            if (!strcmp(motor_nombre_hueso((int)k), l ? "R_fingerThumbBase_01" : "L_fingerThumbBase_01")) ib[l] = (int)k;
            if (!strcmp(motor_nombre_hueso((int)k), l ? "R_fingerThumb_01" : "L_fingerThumb_01")) it[l] = (int)k;
        }
        for (int l = 0; l < 2; l++) {
            if (ib[l] < 0 || it[l] < 0 || !(g_mt_o4[4 * ib[l] + 3] > 0.0f) || !(g_mt_o4[4 * it[l] + 3] > 0.0f)) continue;
            float *v = g_mt_o4 + 4 * it[l]; mt_mul(g_mt_o4 + 4 * ib[l], v, v);
            float n2 = v[0] * v[0] + v[1] * v[1] + v[2] * v[2] + v[3] * v[3], inv = n2 > 1e-12f ? 1.0f / sqrtf(n2) : 0.0f;
            if (v[3] < 0.0f) inv = -inv;
            for (int c = 0; c < 4; c++) v[c] *= inv;
            float x3 = v[0], y3 = v[1], z3 = v[2], m2 = x3 * x3 + y3 * y3 + z3 * z3;
            if (m2 > 0.999998f) { float f = sqrtf(0.999998f / m2); x3 *= f; y3 *= f; z3 *= f; }
            g_mt_o3[4 * it[l]] = x3; g_mt_o3[4 * it[l] + 1] = y3; g_mt_o3[4 * it[l] + 2] = z3;
        }
    }
    /* arma en la mano derecha: local de C_weaponMain respecto a C_spine_04 por FK de la pose escrita + agarre (mismas constantes que rda_motor_pack.py) */
    float aq[4] = {0, 0, 0, 1}, ap[3] = {0, 0, 0}; int arma = 0;
    {
        static const char *nom[4] = {"R_shoulder", "R_upperArm", "R_lowerArm", "R_hand"};
        static const float tr[4][3] = {{0.02379f, 0.06197f, -0.01676f}, {0.14164f, 0, 0}, {0.29961f, 0, 0}, {0.27651f, 0, 0}};
        static const float gp[3] = {0.136f, 0.011f, -0.075f}, gq[4] = {-0.549f, 0.4195f, -0.560f, 0.457f};
        static int ih[4] = {-1, -1, -1, -1};
        if (g_mt_core && ih[0] < 0) for (int j = 0; j < 4; j++) for (DWORD k = 0; k < g_mt_nh; k++) if (!strcmp(motor_nombre_hueso((int)k), nom[j])) ih[j] = (int)k;
        if (g_mt_core && ih[0] >= 0 && ih[1] >= 0 && ih[2] >= 0 && ih[3] >= 0) {
            arma = 1;
            for (int j = 0; j < 4; j++) {
                if (g_mt_o4[4 * ih[j] + 3] <= 0.0f) { arma = 0; break; }
                mt_rot(aq, tr[j], ap); mt_mul(aq, g_mt_o4 + 4 * ih[j], aq);
            }
            if (arma && !(motor_cfg.arma_pref & 3)) {          /* guardada: en diagonal a la espalda (local de C_spine_04) */
                static const float ep[3] = {-0.087f, 0.0909f, -0.2052f}, eq[4] = {-0.2084f, 0.6294f, -0.7276f, 0.1761f};
                memcpy(ap, ep, sizeof ap); memcpy(aq, eq, sizeof aq);
            } else if (arma) {
                mt_rot(aq, gp, ap); mt_mul(aq, gq, aq);
                float n2 = aq[0] * aq[0] + aq[1] * aq[1] + aq[2] * aq[2] + aq[3] * aq[3], inv = n2 > 1e-12f ? 1.0f / sqrtf(n2) : 0.0f;
                if (aq[3] < 0.0f) inv = -inv;
                for (int c = 0; c < 4; c++) aq[c] *= inv;
                if (!(n2 > 1e-12f)) arma = 0;
            }
        }
    }
    float aq3[4] = {aq[0], aq[1], aq[2], aq[3]};
    { float m2 = aq3[0] * aq3[0] + aq3[1] * aq3[1] + aq3[2] * aq3[2]; if (m2 > 0.999998f) { float f = sqrtf(0.999998f / m2); aq3[0] *= f; aq3[1] *= f; aq3[2] *= f; } }
    ULONGLONG w = 0;
    for (size_t e = 0; e < g_mt_n; e++) {
        const MtEnt *t = &g_mt_ent[e];
        if (t->tipo == 2) { if (arma) { memcpy(t->at, aq3, t->nf == 3 ? 12 : 16); w++; } continue; }
        if (t->tipo == 3) { if (arma) { memcpy(t->at, ap, 12); w++; } continue; }
        if (t->tipo == 1) {                          /* traslacion de pelvis: solo Y (X/Z los fija el paquete) */
            if (g_mt_core && g_mt_pelvis_y && t->hueso == 0) { float y = g_mt_pose[g_mt_nh * 4 + 1]; if (y > 0.3f && y < 3.0f) { memcpy(t->at + 4, &y, 4); w++; } }
            continue;
        }
        if (t->tipo != 0 || g_mt_o4[4 * t->hueso + 3] <= 0.0f) continue;
        if (t->nf == 3) memcpy(t->at, g_mt_o3 + 4 * t->hueso, 12); else memcpy(t->at, g_mt_o4 + 4 * t->hueso, 16);
        w++;
    }
    {   /* pose escrita, para compararla con la que FOP dibuja (tools/rda_fop.py): memoria compartida Local\rda_pose
           u32 secuencia (impar mientras se escribe), u32 huesos, f64 hora unix, f32 y de cadera, u32 teclas, 8 B libres, huesos x (x y z w) */
        static BYTE *shm; static unsigned sec;
        if (!shm) { HANDLE m = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, 8192, "Local\rda_pose"); if (m) shm = (BYTE *)MapViewOfFile(m, FILE_MAP_WRITE, 0, 0, 0); }
        if (shm && g_mt_core && g_mt_nh && g_mt_nh <= 256) {
            FILETIME ft; GetSystemTimeAsFileTime(&ft);
            double th = (double)((((ULONGLONG)ft.dwHighDateTime << 32) | ft.dwLowDateTime) - 116444736000000000ULL) / 1e7;
            float y = g_mt_pose[g_mt_nh * 4 + 1]; unsigned nh = g_mt_nh;
            *(volatile unsigned *)shm = ++sec | 1u; sec |= 1u;
            memcpy(shm + 4, &nh, 4); memcpy(shm + 8, &th, 8); memcpy(shm + 16, &y, 4); memcpy(shm + 20, &me_r.teclas, 4); memcpy(shm + 32, g_mt_o4, 16 * g_mt_nh);
            *(volatile unsigned *)shm = ++sec;
        }
    }
    LARGE_INTEGER t1; QueryPerformanceCounter(&t1);
    g_mt_escr += w; g_mt_fr++; g_mt_us += (ULONGLONG)((t1.QuadPart - t0.QuadPart) * 1000000 / g_mt_f.QuadPart);
    double ds = (double)(t1.QuadPart - g_mt_log.QuadPart) / (double)g_mt_f.QuadPart;
    if (ds >= 5.0) {
        if (g_mt_core) say("motor: estado %s, v=%.2f, fase=%.2f, apuntar=%d aire=%d pitch=%.0f angulo=%.0f", motor_nombre_estado(motor_estado()), g_mt_in.v, motor_fase(), g_mt_in.apuntar, g_mt_in.aire, g_mt_in.pitch, g_mt_in.angulo);
        if (g_mt_core && g_mt_modo == 4) me_log();
        say("motor: clips %d, entradas %d, %.0f escrituras/s, %.1f us/fotograma (%llu fotogramas)", g_mt_clips, (int)g_mt_n, (double)(g_mt_escr - g_mt_escr_ant) / ds,
            g_mt_fr ? (double)g_mt_us / (double)g_mt_fr : 0.0, (unsigned long long)g_mt_fr);
        g_mt_escr_ant = g_mt_escr; g_mt_us = 0; g_mt_fr = 0; g_mt_log = t1;
    }
}
