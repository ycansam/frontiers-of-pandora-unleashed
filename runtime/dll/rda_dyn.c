/* Bloque ACL dinamico (prueba F0): el paquete work/rda_dinamico_todos.bin lleva los huesos de SLOTS como constantes de rotacion; el .idx
   (tools/rda_dinamico_todos.py) da, por clip del paquete, el offset de cada constante dentro del bloque ACL. La DLL las reescribe cada fotograma.
   Formato .idx: "RDYN", u32 nclips, por clip: u32 n + n x {u32 offset, u8 slot (0-3), u8 nfloats (3|4), u16 0}.
   Incluido desde afopkit.c (usa say, g_base, math). Memoria propia que nunca se libera: sin readable() por entrada. */
#define DYN_MAX 8192
typedef struct { BYTE *at; BYTE slot, nf; } DynEnt;
static BYTE *g_dyn_idx;                      /* fichero .idx completo */
static DWORD g_dyn_idx_sz;
static DWORD *g_dyn_pos;                     /* posicion del registro de cada clip dentro del .idx */
static DWORD g_dyn_nclips;
static DynEnt g_dyn_ent[DYN_MAX];
static int g_dyn_n, g_dyn_clips_tocados;


/* ---- Modo poses (F1): [rda] poses=<rda_poses.bin> y portadores_idx=<rda_portadores.idx>. Sustituye al modo oscilacion.
   rda_poses.bin "RDPS": u32 ver=1, u32 nh + nombres, u32 nflujos; por flujo: nombre (u16+bytes), float fps, u32 n, n*nh*4 float (xyzw, w=0: sin dato).
   .idx "RDPY": u32 nclips; por clip: u16 flujo (0xFFFF ninguno), u16 n, n x {u16 hueso, u8 nfloats, u8 0, u32 offset ACL}. */
#define PY_MAX 16384
#define PY_FLUJOS 64
typedef struct { float fps; DWORD n; const float *q; } PyFlujo;
typedef struct { BYTE *at; WORD hueso; BYTE nf; WORD flujo; int sig; } PyEnt;
static int g_py_on;
static DWORD g_py_nh, g_py_nf;
static PyFlujo g_py_fl[PY_FLUJOS];
static float *g_py_pose;                     /* nh*4, pose calculada del flujo actual */
static BYTE *g_py_idx; static DWORD g_py_idx_sz, g_py_nclips, *g_py_pos;
static PyEnt g_py_ent[PY_MAX];
static int g_py_n, g_py_head[PY_FLUJOS], g_py_clips;
static ULONGLONG g_py_escr;

static BYTE *py_leer(const char *path, DWORD *sz_out) {
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { say("poses: no se abre %s", path); return NULL; }
    DWORD sz = GetFileSize(h, NULL), got = 0; BYTE *m = (BYTE *)VirtualAlloc(NULL, sz ? sz : 1, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    int ok = m && ReadFile(h, m, sz, &got, NULL) && got == sz; CloseHandle(h);
    if (!ok) { say("poses: lectura incorrecta de %s", path); return NULL; }
    *sz_out = sz; return m;
}

static void rda_py_load(const char *ini, const char *rp, const char *ri) {
    DWORD sz, p = 8; BYTE *m = py_leer(rp, &sz);
    if (!m || sz < 12 || *(DWORD *)m != 1) { say("poses: formato incorrecto %s", rp); return; }
    DWORD nh = *(DWORD *)(m + 4);
    for (DWORD i = 0; i < nh; i++) { if (p + 2 > sz) return; p += 2 + *(WORD *)(m + p); }
    if (p + 4 > sz) return; DWORD nf = *(DWORD *)(m + p); p += 4;
    if (nf > PY_FLUJOS) { say("poses: demasiados flujos %lu", (unsigned long)nf); return; }
    for (DWORD f = 0; f < nf; f++) {
        if (p + 2 > sz) { say("poses: truncado"); return; }
        p += 2 + *(WORD *)(m + p); if (p + 8 > sz) { say("poses: truncado"); return; }
        g_py_fl[f].fps = *(float *)(m + p); g_py_fl[f].n = *(DWORD *)(m + p + 4); p += 8;
        DWORD bytes = g_py_fl[f].n * nh * 16; if (g_py_fl[f].n < 2 || p + bytes > sz) { say("poses: flujo %lu truncado", (unsigned long)f); return; }
        g_py_fl[f].q = (const float *)(m + p); p += bytes;
    }
    DWORD sz2; BYTE *x = py_leer(ri, &sz2);
    if (!x || sz2 < 8 || memcmp(x, "RDPY", 4)) { say("poses: .idx incorrecto %s", ri); return; }
    DWORD nc = *(DWORD *)(x + 4), q = 8; DWORD *pos = (DWORD *)VirtualAlloc(NULL, (nc + 1) * sizeof(DWORD), MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    float *pose = (float *)VirtualAlloc(NULL, nh * 16 + 16, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!pos || !pose) return;
    for (DWORD i = 0; i < nc; i++) {
        if (q + 4 > sz2) { say("poses: .idx truncado en el clip %lu", (unsigned long)i); return; }
        pos[i] = q; q += 4 + 8 * (DWORD)(*(WORD *)(x + q + 2));
        if (q > sz2) { say("poses: .idx truncado en el clip %lu", (unsigned long)i); return; }
    }
    g_py_nh = nh; g_py_nf = nf; g_py_pose = pose; g_py_idx = x; g_py_idx_sz = sz2; g_py_pos = pos; g_py_nclips = nc; g_py_on = 1;
    for (int f = 0; f < PY_FLUJOS; f++) g_py_head[f] = -1;
    say("poses: %lu huesos, %lu flujos, idx %lu clips", (unsigned long)nh, (unsigned long)nf, (unsigned long)nc);
}

static void rda_py_clear(void) { g_py_n = 0; g_py_clips = 0; for (int f = 0; f < PY_FLUJOS; f++) g_py_head[f] = -1; }

static void rda_py_bind(int i, BYTE *nq) {
    if ((DWORD)i >= g_py_nclips || i < 0) return;
    BYTE *r = g_py_idx + g_py_pos[i]; WORD fl = *(WORD *)r, n = *(WORD *)(r + 2); int antes = g_py_n;
    if (fl == 0xFFFF || fl >= g_py_nf) return;
    for (WORD k = 0; k < n && g_py_n < PY_MAX; k++) {
        BYTE *e = r + 4 + 8 * k; WORD h = *(WORD *)e; if (h >= g_py_nh) continue;
        PyEnt *t = &g_py_ent[g_py_n]; t->at = nq + *(DWORD *)(e + 4); t->hueso = h; t->nf = e[2]; t->flujo = fl; t->sig = g_py_head[fl]; g_py_head[fl] = g_py_n++;
    }
    if (g_py_n > antes) g_py_clips++;
}

/* pose del flujo f en el instante t (ms): slerp normalizado entre dos fotogramas, bucle sobre n-1 intervalos; w=0 -> hueso sin dato */
static void py_pose(int f, ULONGLONG t) {
    const PyFlujo *F = &g_py_fl[f]; double per = (double)(F->n - 1), u = fmod((double)t * 0.001 * (double)F->fps, per);
    DWORD i0 = (DWORD)u; if (i0 > F->n - 2) i0 = F->n - 2; float fr = (float)(u - (double)i0);
    const float *a = F->q + (size_t)i0 * g_py_nh * 4, *b = a + g_py_nh * 4;
    for (DWORD k = 0; k < g_py_nh; k++) {
        const float *qa = a + 4 * k, *qb = b + 4 * k; float *o = g_py_pose + 4 * k;
        if (qa[3] <= 0.0f || qb[3] <= 0.0f) { if (qa[3] > 0.0f) memcpy(o, qa, 16); else { o[0] = o[1] = o[2] = o[3] = 0.0f; } continue; }
        float d = qa[0] * qb[0] + qa[1] * qb[1] + qa[2] * qb[2] + qa[3] * qb[3], sg = d < 0.0f ? -1.0f : 1.0f, v[4], n2 = 0.0f;
        for (int c = 0; c < 4; c++) { v[c] = qa[c] + (sg * qb[c] - qa[c]) * fr; n2 += v[c] * v[c]; }
        if (!(n2 > 1e-12f)) { memcpy(o, qa, 16); continue; }
        float inv = 1.0f / sqrtf(n2); if (v[3] < 0.0f) inv = -inv;
        for (int c = 0; c < 4; c++) o[c] = v[c] * inv;
        if (!(o[3] > 0.0f)) { memcpy(o, qa, 16); }
    }
}

static void rda_py_tick(void) {
    if (!g_py_n) return;
    static ULONGLONG ult; ULONGLONG t = GetTickCount64(); int flujos = 0;
    for (DWORD f = 0; f < g_py_nf; f++) {
        if (g_py_head[f] < 0) continue;
        py_pose((int)f, t); flujos++;
        for (int e = g_py_head[f]; e >= 0; e = g_py_ent[e].sig) {
            const float *q = g_py_pose + 4 * g_py_ent[e].hueso; if (q[3] <= 0.0f) continue;
            memcpy(g_py_ent[e].at, q, g_py_ent[e].nf == 3 ? 12 : 16); g_py_escr++;
        }
    }
    if (t - ult >= 5000) { ult = t; say("poses: %d flujos activos, %d portadores/entradas, %llu escrituras", flujos, g_py_n, (unsigned long long)g_py_escr); }
}

static void rda_dyn_load(const char *ini) {
    char path[MAX_PATH];
    if (GetPrivateProfileIntA("rda", "motor", 0, ini)) { rda_mt_load(ini); if (g_mt_on) return; }
    { char rp[MAX_PATH], ri[MAX_PATH]; GetPrivateProfileStringA("rda", "poses", "", rp, sizeof rp, ini); GetPrivateProfileStringA("rda", "portadores_idx", "", ri, sizeof ri, ini);
      if (rp[0] && ri[0]) { rda_py_load(ini, rp, ri); if (g_py_on) return; } } GetPrivateProfileStringA("rda", "dinamico_idx", "", path, sizeof path, ini);
    if (!path[0]) return;
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { say("dinamico: no se abre %s", path); return; }
    DWORD sz = GetFileSize(h, NULL), got = 0;
    BYTE *m = (BYTE *)VirtualAlloc(NULL, sz ? sz : 1, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    int ok = m && sz >= 8 && ReadFile(h, m, sz, &got, NULL) && got == sz && !memcmp(m, "RDYN", 4);
    CloseHandle(h);
    if (!ok) { say("dinamico: lectura incorrecta de %s", path); return; }
    DWORD nc = *(DWORD *)(m + 4), p = 8;
    DWORD *pos = (DWORD *)VirtualAlloc(NULL, (nc + 1) * sizeof(DWORD), MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!pos) return;
    for (DWORD i = 0; i < nc; i++) {
        if (p + 4 > sz) { say("dinamico: .idx truncado en el clip %lu", (unsigned long)i); return; }
        pos[i] = p; p += 4 + 8 * (*(DWORD *)(m + p));
        if (p > sz) { say("dinamico: .idx truncado en el clip %lu", (unsigned long)i); return; }
    }
    g_dyn_idx = m; g_dyn_idx_sz = sz; g_dyn_pos = pos; g_dyn_nclips = nc;
    say("dinamico: idx cargado: %lu clips, %lu bytes", (unsigned long)nc, (unsigned long)sz);
}

static void rda_dyn_clear(void) { rda_mt_clear(); g_dyn_n = 0; g_dyn_clips_tocados = 0; rda_py_clear(); }

/* i = indice del clip en el paquete (cuenta todos, incluidos saltados); nq = bloque ACL nuevo */
static void rda_dyn_bind(int i, BYTE *nq) {
    if (g_mt_on) { rda_mt_bind(i, nq); return; }
    if (g_py_on) { rda_py_bind(i, nq); return; }
    if (!g_dyn_idx || i < 0 || (DWORD)i >= g_dyn_nclips) return;
    BYTE *r = g_dyn_idx + g_dyn_pos[i]; DWORD n = *(DWORD *)r; int antes = g_dyn_n;
    for (DWORD k = 0; k < n && g_dyn_n < DYN_MAX; k++) {
        BYTE *e = r + 4 + 8 * k;
        g_dyn_ent[g_dyn_n].at = nq + *(DWORD *)e; g_dyn_ent[g_dyn_n].slot = e[4]; g_dyn_ent[g_dyn_n].nf = e[5]; g_dyn_n++;
    }
    if (g_dyn_n > antes) g_dyn_clips_tocados++;
}

static void rda_dyn_report(void) {
    if (g_mt_on) { rda_mt_report(); return; }
    if (g_py_on) { say("poses: %d entradas en %d clips portadores", g_py_n, g_py_clips); return; }
    if (g_dyn_idx) say("dinamico: %d escrituras en %d clips", g_dyn_n, g_dyn_clips_tocados); }

/* una vez por fotograma del personaje; a = sin(2pi t/2s); slot0 Z +60, slot1 Z -60, slot2 Z 30, slot3 Y 30 (grados * a) */
static void rda_dyn_tick(void) {
    if (g_mt_on) { rda_mt_tick(); return; }
    if (g_py_on) { rda_py_tick(); return; }
    if (!g_dyn_n) return;
    static ULONGLONG ult; ULONGLONG t = GetTickCount64();
    float a = (float)sin(6.2831853 * (double)(t % 2000) / 2000.0), th[4] = {1.0471976f * a, -1.0471976f * a, 0.5235988f * a, 0.5235988f * a};
    float s[4], c[4];
    for (int k = 0; k < 4; k++) { s[k] = sinf(th[k] * 0.5f); c[k] = cosf(th[k] * 0.5f); }
    for (int i = 0; i < g_dyn_n; i++) {
        int k = g_dyn_ent[i].slot & 3; float v[4] = {0.0f, 0.0f, 0.0f, c[k]};
        if (k == 3) v[1] = s[k]; else v[2] = s[k];
        memcpy(g_dyn_ent[i].at, v, g_dyn_ent[i].nf == 3 ? 12 : 16);
    }
    if (t - ult >= 5000) { ult = t; say("dinamico: a=%.3f, slot0=%.1f grados, %d escrituras", a, th[0] * 57.29578f, g_dyn_n); }
}
