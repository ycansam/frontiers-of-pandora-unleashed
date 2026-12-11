/* Entrada real del motor de pose ([rda] motor_entrada=juego) y grabacion de la traza ([rda] motor_grabar=<ruta .rde>).
   Incluido desde rda_motor.c tras rda_motor_guion.c. Usa g_P, readable y say (rda_mod.c) y MotorEntrada (rda_motor_core.c).
   Variables del controlador del jugador: indice s32 en [ctrl+off+0x10] (off medidos en work/anim_bind_vars.txt). Valor: A=[tb+0x98], entrada A+idx*0x20,
   tipo u16[+0x1e]&0xfff (3 float, 2 int, otro: u8), valor en +0. ctrl y tb se buscan desde el personaje en el hilo del juego, 3 ms por tick.
   Ninguna lectura de memoria ajena sin comprobar la region (me_span, misma regla que readable) y ademas va por ReadProcessMemory: no puede lanzar fallo.
   Otras claves: motor_pitch_signo=1, motor_respaldo_teclas=1 (sin ctrl durante 5 s: velocidad/apuntar/salto desde el teclado). Solo LEE teclas. */
#define ME_MAXOBJ 60000
#define ME_HASH 8192
#define ME_NIVEL 3
#define ME_MAXIDX 2000
#define ME_PRESUP_US 3000

enum { MV_MS, MV_ZOOM, MV_JUMP, MV_HTG, MV_AIM, MV_ROT, MV_TANG, MV_N };        /* las 4 primeras son obligatorias en el ctrl */
static const unsigned ME_OFF[MV_N] = {0x2e0, 0x1368, 0x1308, 0x790, 0xf8, 0x300, 0x320};
#include "rda_motor_pos.c"

/* ---------------------------------------------------------------- lectura segura */
static MEMORY_BASIC_INFORMATION me_mbi; static int me_mbi_ok;       /* ultima region consultada; se olvida al empezar cada tick */
static size_t me_span(const void *p) {                              /* bytes legibles desde p dentro de su region */
    const BYTE *a = (const BYTE *)p;
    if ((ULONG_PTR)a < 0x10000 || (ULONG_PTR)a > 0x7fffffffffffULL) return 0;
    if (!me_mbi_ok || a < (const BYTE *)me_mbi.BaseAddress || a >= (const BYTE *)me_mbi.BaseAddress + me_mbi.RegionSize) {
        me_mbi_ok = VirtualQuery(p, &me_mbi, sizeof me_mbi) != 0; if (!me_mbi_ok) return 0;
    }
    if (me_mbi.State != MEM_COMMIT || (me_mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) || !(me_mbi.Protect & 0xee)) return 0;
    return (size_t)((const BYTE *)me_mbi.BaseAddress + me_mbi.RegionSize - a);
}
static int me_get(const void *p, void *dst, size_t n) {
    SIZE_T g = 0;
    return me_span(p) >= n && ReadProcessMemory(GetCurrentProcess(), p, dst, n, &g) && g == n;
}

/* ---------------------------------------------------------------- reconocer ctrl y tb */
static int me_valido(int i) { return i >= 0 && i < ME_MAXIDX; }
static int me_idx(const BYTE *c, int v) { int i; return me_get(c + ME_OFF[v] + 0x10, &i, 4) ? i : -2; }
static int me_parcial_n; static BYTE *me_parcial; static int me_parcial_ms, me_parcial_zoom;    /* diagnostico: MS/ZOOM/AIM enlazados pero JUMP y HTG = -1 */
static int me_modo_rda;      /* animsys del soldado: sin IsInJump ni HeightToGround; la tabla se reconoce por NPCState y StrafeAngle */
static int me_es_ctrl(BYTE *c, int *ix) {
    if (me_span(c) < 0x1400) return 0;
    ix[MV_MS] = me_idx(c, MV_MS); if (!me_valido(ix[MV_MS])) return 0;
    ix[MV_ZOOM] = me_idx(c, MV_ZOOM); if (!me_valido(ix[MV_ZOOM]) || ix[MV_ZOOM] == ix[MV_MS]) return 0;
    ix[MV_JUMP] = me_idx(c, MV_JUMP); ix[MV_HTG] = me_idx(c, MV_HTG);
    if (me_modo_rda) {
        if (ix[MV_MS] != 5 || me_idx(c, MV_AIM) != 23) return 0;
        for (int a = MV_AIM; a < MV_N; a++) { ix[a] = me_idx(c, a); if (!me_valido(ix[a])) ix[a] = -1; }
        ix[MV_JUMP] = ix[MV_HTG] = -1; return 1;
    }
    if (ix[MV_JUMP] == -1 && ix[MV_HTG] == -1) {
        int aim = me_idx(c, MV_AIM);
        if (me_valido(aim) && aim != ix[MV_MS] && aim != ix[MV_ZOOM] && !me_parcial_n++) { me_parcial = c; me_parcial_ms = ix[MV_MS]; me_parcial_zoom = ix[MV_ZOOM]; }
        return 0;
    }
    for (int a = MV_JUMP; a <= MV_HTG; a++) { if (!me_valido(ix[a])) return 0; for (int b = 0; b < a; b++) if (ix[a] == ix[b]) return 0; }
    for (int a = MV_AIM; a < MV_N; a++) { ix[a] = me_idx(c, a); if (!me_valido(ix[a])) ix[a] = -1; }
    return 1;
}
static int me_tipo(const BYTE *A, int i) { unsigned short t; return me_get(A + (size_t)i * 0x20 + 0x1e, &t, 2) ? (t & 0xfff) : -1; }
static int me_es_tb(const BYTE *y, const int *ix) {
    BYTE *A; int mx = 0;
    if (!me_get(y + 0x98, &A, 8) || !A) return 0;
    for (int k = 0; k < MV_N; k++) if (ix[k] > mx) mx = ix[k];
    if (me_span(A) < (size_t)mx * 0x20 + 0x20) return 0;
    if (me_modo_rda) return me_tipo(A, ix[MV_MS]) == 3 && me_tipo(A, 6) == 2 && me_tipo(A, 18) == 3;
    return me_tipo(A, ix[MV_MS]) == 3 && me_tipo(A, ix[MV_HTG]) == 3;
}

/* ---------------------------------------------------------------- busqueda incremental (anchura desde g_P) */
typedef struct { BYTE *p; int padre, sig; unsigned short off; unsigned char nivel; } MeObj;
enum { MB_PARADA, MB_ARBOL, MB_TB_CTRL, MB_TB_VIS };
static MeObj me_obj[ME_MAXOBJ]; static int me_head[ME_HASH], me_nobj;
static struct { int fase, exp, cand, npend, rev; unsigned cur, cur_tb; int j; BYTE *raiz; int ix[MV_N]; int pend[16]; } me_b;
static BYTE *me_ctrl, *me_tb, *me_raiz; static int me_ix[MV_N];
static int me_busca_on;            /* motor_buscar_ctrl=1: la busqueda cuesta ~15 ms por fotograma, apagada por defecto */
static ULONGLONG me_sig_busca, me_ult_busca, me_ult_reval; static DWORD me_espera = 1000;

static int me_visitar(BYTE *p, int padre, unsigned off, int nivel) {                 /* -1 si ya estaba o no cabe */
    unsigned h = (unsigned)((((ULONGLONG)(ULONG_PTR)p >> 3) * 0x9E3779B97F4A7C15ULL) >> 51) % ME_HASH;
    for (int i = me_head[h]; i >= 0; i = me_obj[i].sig) if (me_obj[i].p == p) return -1;
    if (me_nobj >= ME_MAXOBJ) return -1;
    MeObj *o = &me_obj[me_nobj]; o->p = p; o->padre = padre; o->off = (unsigned short)off; o->nivel = (unsigned char)nivel; o->sig = me_head[h]; me_head[h] = me_nobj;
    return me_nobj++;
}
static void me_empezar(BYTE *raiz) {
    memset(me_head, 0xff, sizeof me_head); memset(&me_b, 0, sizeof me_b);
    me_nobj = 0; me_parcial_n = 0; me_b.raiz = raiz; me_b.exp = -1; me_b.fase = MB_ARBOL;
}
static void me_hallado(BYTE *tb) {
    char ruta[96]; unsigned offs[ME_NIVEL + 1]; int n = 0, len;
    for (int i = me_b.cand; i >= 0 && n < ME_NIVEL; i = me_obj[i].padre) offs[n++] = me_obj[i].off;
    len = snprintf(ruta, sizeof ruta, "P");
    for (int k = n - 1; k >= 0; k--) len += snprintf(ruta + len, sizeof ruta - len, k == n - 1 ? "+0x%x" : ">+0x%x", offs[k]);
    me_ctrl = me_obj[me_b.cand].p; me_tb = tb; me_raiz = me_b.raiz; memcpy(me_ix, me_b.ix, sizeof me_ix); me_b.fase = MB_PARADA; me_espera = 1000;
    say("entrada: ctrl=%p ruta=%s tb=%p idx MS=%d ZOOM=%d JUMP=%d HTG=%d AIM=%d ROT=%d", (void *)me_ctrl, ruta, (void *)tb,
        me_ix[MV_MS], me_ix[MV_ZOOM], me_ix[MV_JUMP], me_ix[MV_HTG], me_ix[MV_AIM], me_ix[MV_ROT]);
}
static void me_agotada(ULONGLONG ahora) {
    me_b.fase = MB_PARADA; me_sig_busca = ahora + me_espera; if (me_espera < 30000) me_espera *= 2;       /* reintentos cada vez mas espaciados */
    say("entrada: NO encontrado (visitados %d)", me_nobj);
    if (me_parcial_n) say("entrada: %d objetos con MS/ZOOM/AIM pero JUMP=HTG=-1; primero %p MS=%d ZOOM=%d", me_parcial_n, (void *)me_parcial, me_parcial_ms, me_parcial_zoom);
}
static int me_vencido(const LARGE_INTEGER *t0, LONGLONG tope) { LARGE_INTEGER t; QueryPerformanceCounter(&t); return t.QuadPart - t0->QuadPart >= tope; }

static void me_buscar(ULONGLONG ahora) {
    LARGE_INTEGER t0, f; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&t0);
    LONGLONG tope = f.QuadPart * (me_modo_rda ? 40000 : ME_PRESUP_US) / 1000000;      /* el piloto busca desde su propio hilo */
    unsigned paso = 0;
    while (me_b.fase != MB_PARADA) {
        if (!(++paso & 15) && me_vencido(&t0, tope)) return;
        if (me_b.fase == MB_ARBOL) {
            if (me_b.exp >= me_nobj) {                                   /* arbol agotado: candidatos sin tb contra todos los visitados */
                if (me_b.rev < me_b.npend) { me_b.cand = me_b.pend[me_b.rev++]; me_b.j = 0; if (me_es_ctrl(me_obj[me_b.cand].p, me_b.ix)) me_b.fase = MB_TB_VIS; continue; }
                me_agotada(ahora); return;
            }
            BYTE *base = me_b.exp < 0 ? me_b.raiz : me_obj[me_b.exp].p;
            int nivel = me_b.exp < 0 ? 0 : me_obj[me_b.exp].nivel;
            unsigned lim = me_b.exp < 0 ? 0x2000 : 0x800;
            ULONGLONG v;
            if (nivel >= ME_NIVEL || me_b.cur >= lim || !me_get(base + me_b.cur, &v, 8)) { me_b.exp++; me_b.cur = 0; continue; }
            unsigned off = me_b.cur; me_b.cur += 8;
            if (v < 0x10000 || v > 0x7fffffffffffULL || (v & 7)) continue;
            BYTE *p = (BYTE *)(ULONG_PTR)v;
            if (!me_span(p)) continue;
            int i = me_visitar(p, me_b.exp, off, nivel + 1);
            if (i >= 0 && me_es_ctrl(p, me_b.ix)) { me_b.cand = i; me_b.cur_tb = 0; me_b.fase = MB_TB_CTRL; }
        } else if (me_b.fase == MB_TB_CTRL) {                           /* tb primero entre los punteros de ctrl[0..0x4000] */
            ULONGLONG v;
            if (me_b.cur_tb >= 0x4000 || !me_get(me_obj[me_b.cand].p + me_b.cur_tb, &v, 8)) { me_b.j = 0; me_b.fase = MB_TB_VIS; continue; }
            me_b.cur_tb += 8;
            if (v >= 0x10000 && v <= 0x7fffffffffffULL && !(v & 7) && me_es_tb((BYTE *)(ULONG_PTR)v, me_b.ix)) { me_hallado((BYTE *)(ULONG_PTR)v); return; }
        } else {                                                        /* MB_TB_VIS: probar cada visitado */
            if (me_b.j >= me_nobj) {
                if (me_b.exp < me_nobj && me_b.npend < 16) me_b.pend[me_b.npend++] = me_b.cand;
                me_b.fase = MB_ARBOL; continue;
            }
            BYTE *y = me_obj[me_b.j++].p;
            if (me_es_tb(y, me_b.ix)) { me_hallado(y); return; }
        }
    }
}

/* revalida cada 200 ms; si falla (o el controlador se vuelve a enlazar con otros indices) busca de nuevo, como mucho 1 vez/s */
static void me_gestionar(void) {
    ULONGLONG ahora = GetTickCount64(); BYTE *P = (BYTE *)g_P; int ix[MV_N];
    if (me_ctrl) {
        if (ahora - me_ult_reval < 200) return;
        me_ult_reval = ahora;
        if (P == me_raiz && me_es_ctrl(me_ctrl, ix) && !memcmp(ix, me_ix, sizeof ix) && me_es_tb(me_tb, ix)) return;
        say("entrada: ctrl %p ya no es valido, se vuelve a buscar", (void *)me_ctrl);
        me_ctrl = me_tb = NULL; me_sig_busca = me_ult_busca + 1000; return;
    }
    if (me_b.fase != MB_PARADA && me_b.raiz != P) me_b.fase = MB_PARADA;
    if (me_b.fase == MB_PARADA) {
        if (!me_busca_on || !P || ahora < me_sig_busca) return;
        me_ult_busca = ahora; me_sig_busca = ahora + 1000; me_empezar(P);
    }
    me_buscar(ahora);
}

/* ---------------------------------------------------------------- variables y teclas -> MotorEntrada */
static float me_pitch_signo = 1.0f; static int me_respaldo = 1;
static struct { float v_raw, htg, rot, tang, aim[4]; int jump, zoom, valido, fg; unsigned teclas; } me_r;            /* lectura cruda del tick */
static struct { float v, ang, t_aire, t_salto, t_esp, sin_ctrl, hprev; int aire, sube, tiene_h, usa_respaldo; } me_f;
static volatile LONG me_lock;

static float me_limpio(float x) { return (x == x && x < 1e6f && x > -1e6f) ? x : 0.0f; }

static const BYTE *me_celda(int v, BYTE e[0x20]) {
    BYTE *A;
    if (me_ix[v] < 0 || !me_get(me_tb + 0x98, &A, 8) || !A || !me_get(A + (size_t)me_ix[v] * 0x20, e, 0x20)) return NULL;
    return e;
}
static float me_num(int v, int *ok) {
    BYTE e[0x20]; unsigned short t; float x; int i;
    if (ok) *ok = 0;
    if (!me_celda(v, e)) return 0.0f;
    if (ok) *ok = 1;
    memcpy(&t, e + 0x1e, 2); t &= 0xfff;
    if (t == 3) { memcpy(&x, e, 4); return me_limpio(x); }
    if (t == 2) { memcpy(&i, e, 4); return (float)i; }
    return (float)e[0];
}
static void me_leer_teclas(void) {
    static const int vk[12] = {0x57, 0x41, 0x53, 0x44, 0x10, 0x11, 0x20, 0x02, 0x01, 0x43, 0x12, 0x75};       /* mismo orden que MEK_* */
    HWND w = GetForegroundWindow(); DWORD pid = 0;
    if (w) GetWindowThreadProcessId(w, &pid);
    me_r.fg = pid == GetCurrentProcessId(); me_r.teclas = 0;
    if (me_r.fg) for (int i = 0; i < 12; i++) if (GetAsyncKeyState(vk[i]) & 0x8000) me_r.teclas |= 1u << i;
}
static void me_leer_ctrl(void) {
    BYTE e[0x20]; int ok;
    me_r.v_raw = me_num(MV_MS, &ok); me_r.valido = ok;
    me_r.htg = me_num(MV_HTG, NULL); me_r.rot = me_num(MV_ROT, NULL); me_r.tang = me_num(MV_TANG, NULL);
    me_r.jump = me_num(MV_JUMP, NULL) != 0.0f; me_r.zoom = me_num(MV_ZOOM, NULL) != 0.0f;
    if (me_celda(MV_AIM, e)) { memcpy(me_r.aim, e, 16); for (int k = 0; k < 4; k++) me_r.aim[k] = me_limpio(me_r.aim[k]); }
}
/* aire: IsInJump o HTG>0.5 durante 0.12 s seguidos; fin con IsInJump==0 y HTG<0.15. sube: dHTG/dt>+0.3 o primeros 0.35 s de salto; baja con <-0.3 */
static void me_aire(float dt) {
    int salto = me_r.jump; float h = me_r.htg;
    me_f.t_aire = (salto || h > 0.5f) ? me_f.t_aire + dt : 0.0f;
    if (!me_f.aire) { if (me_f.t_aire >= 0.12f) me_f.aire = 1; }
    else if (!salto && h < 0.15f) { me_f.aire = 0; me_f.t_aire = 0.0f; }
    me_f.t_salto = salto ? me_f.t_salto + dt : 0.0f;
    float d = (me_f.tiene_h && dt > 1e-4f) ? (h - me_f.hprev) / dt : 0.0f;
    me_f.hprev = h; me_f.tiene_h = 1;
    if (d > 0.3f || (salto && me_f.t_salto <= 0.35f)) me_f.sube = 1; else if (d < -0.3f) me_f.sube = 0;
}
static int me_pos_on = 1;
/* <motor_grabar>.cap2: por tick, float m[16], u32 teclas, float dt (lo que lee tools/sim/nucleo_vivo.c) y double hora unix. Tope 60 MB. */
static char me_cap[MAX_PATH + 8]; static struct { float m[16]; unsigned teclas; float dt; double t; } me_cb[128]; static int me_ncb;
static void me_cap_vaciar(void) {
    if (!me_ncb || !me_cap[0]) { me_ncb = 0; return; }
    HANDLE h = CreateFileA(me_cap, FILE_APPEND_DATA, FILE_SHARE_READ, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL); DWORD w;
    if (h != INVALID_HANDLE_VALUE) { if (GetFileSize(h, NULL) < 60u << 20) WriteFile(h, me_cb, (DWORD)(me_ncb * sizeof *me_cb), &w, NULL); CloseHandle(h); }
    me_ncb = 0;
}
static void me_capturar(const float *m, unsigned teclas, float dt) {
    if (!me_cap[0] || !me_r.fg) return;                     /* solo con el juego en primer plano */
    FILETIME ft; GetSystemTimeAsFileTime(&ft);
    me_cb[me_ncb].t = (double)((((ULONGLONG)ft.dwHighDateTime << 32) | ft.dwLowDateTime) - 116444736000000000ULL) / 1e7;
    memcpy(me_cb[me_ncb].m, m, 64); me_cb[me_ncb].teclas = teclas; me_cb[me_ncb].dt = dt;
    if (++me_ncb >= 128) me_cap_vaciar();
}
/* Giro del cuerpo dibujado respecto a la matriz del personaje, por la cabeza real (P>1b8>910>1a58+1990): al ir hacia atras con el arma
   guardada FOP da la vuelta al modelo sin girar la matriz. De frente la cabeza no pasa de ~26 grados; la cadera no sirve (se contonea). */
static float me_cuerpo;        /* grados */
static void me_leer_cuerpo(const BYTE *P, const float *m, float dt) {
    const BYTE *a, *b, *c; float M[16], obj = 0.0f;
    if (me_get(P + 0x1b8, &a, 8) && me_get(a + 0x910, &b, 8) && me_get(b + 0x1a58, &c, 8) && me_get(c + 0x1990, M, sizeof M)) {
        float n2 = M[8] * M[8] + M[9] * M[9] + M[10] * M[10], dx = M[12] - m[12], dy = M[13] - m[13], dz = M[14] - m[14];
        if (n2 > 0.9f && n2 < 1.1f && dx * dx + dz * dz < 1.0f && dy > 0.5f && dy < 2.2f && fabsf(M[9]) < 0.85f)
            obj = atan2f(M[8] * m[0] + M[10] * m[2], M[8] * m[8] + M[10] * m[10]) * 57.2957795f;
    }
    if (fabsf(obj) < 45.0f) obj = 0.0f;
    me_cuerpo = me_vuelta(me_cuerpo + me_vuelta(obj - me_cuerpo) * (1.0f - expf(-dt / 0.04f)));
}
static int me_leer_pos(MotorEntrada *in, float dt) {
    BYTE *P = (BYTE *)g_P; float m[16];
    if (!P || !readable(P + 0x40, sizeof m)) return 0;
    memcpy(m, P + 0x40, sizeof m);
    me_leer_cuerpo(P, m, dt); me_r.teclas |= (unsigned)(unsigned short)(short)me_cuerpo << 16;
    if (!mp_paso(m, me_r.teclas, dt, in)) return 0;
    me_capturar(m, me_r.teclas, dt);
    me_r.v_raw = mp.v_raw;
    return 1;
}
static void me_leer(MotorEntrada *in, float dt) {
    if (InterlockedExchange(&me_lock, 1)) return;                  /* varias ranuras de la vtable: sin reentrada */
    me_mbi_ok = 0;
    if (!(dt > 0.0f)) dt = 0.0f;
    if (dt > 0.1f) dt = 0.1f;
    me_gestionar();
    memset(&me_r, 0, sizeof me_r); me_leer_teclas();
    if (me_pos_on) { memset(in, 0, sizeof *in); if (me_leer_pos(in, dt)) { InterlockedExchange(&me_lock, 0); return; } }
    if (me_ctrl) { me_leer_ctrl(); me_f.sin_ctrl = 0.0f; me_f.usa_respaldo = 0; }
    else me_f.sin_ctrl += dt;
    memset(in, 0, sizeof *in);
    unsigned k = me_r.teclas; float v_obj = 0.0f; int activo = me_r.valido;
    if (me_r.valido) {
        v_obj = me_r.v_raw; me_aire(dt);
        in->apuntar = me_r.zoom;
        in->pitch = me_lim((float)(asin((double)me_lim(me_r.aim[1], -1.0f, 1.0f)) * 57.29577951308232) * me_pitch_signo, -60.0f, 60.0f);
        in->giro = me_r.rot;
    } else if (me_respaldo && me_f.sin_ctrl >= 5.0f) {
        activo = 1;
        if (!me_f.usa_respaldo) { me_f.usa_respaldo = 1; say("entrada: usando el respaldo por teclas (sin ctrl en 5 s)"); }
        if (k & (MEK_W | MEK_A | MEK_S | MEK_D)) v_obj = (k & MEK_ALT) ? 1.5f : ((k & MEK_SHIFT) ? 7.0f : 4.0f);
        in->apuntar = (k & MEK_RMB) != 0;
        if ((k & MEK_SPACE) && me_f.t_esp <= 0.0f) me_f.t_esp = 0.9f;
        me_f.aire = me_f.t_esp > 0.0f; me_f.sube = me_f.t_esp > 0.9f - 0.35f; me_f.tiene_h = 0;
        me_f.t_esp -= dt;
    }
    if (!activo) { me_f.v = me_f.ang = 0.0f; me_f.aire = me_f.sube = me_f.tiene_h = 0; me_f.t_aire = me_f.t_salto = me_f.t_esp = 0.0f; }        /* reposo */
    else {
        me_f.v = me_lim(me_f.v + (me_lim(v_obj, 0.0f, 15.0f) - me_f.v) * (1.0f - expf(-dt / 0.08f)), 0.0f, 15.0f);
        float obj = 0.0f;
        if (in->apuntar && me_f.v > 0.3f) {
            int x = ((k & MEK_D) != 0) - ((k & MEK_A) != 0), y = ((k & MEK_W) != 0) - ((k & MEK_S) != 0);
            if (x || y) obj = atan2f((float)x, (float)y) * 57.2957795f;
        }
        me_f.ang = me_vuelta(me_f.ang + me_lim(me_vuelta(obj - me_f.ang), -720.0f * dt, 720.0f * dt));       /* 720 grados/s por el camino corto */
        in->v = me_f.v; in->angulo = me_f.ang; in->aire = me_f.aire; in->sube = me_f.sube;
    }
    InterlockedExchange(&me_lock, 0);
}
static void me_log(void) {
    say("motor: entrada MS=%.2f zoom=%d jump=%d htg=%.2f aimY=%.2f teclas=0x%03x fg=%d ctrl=%d respaldo=%d", me_r.v_raw, me_r.zoom, me_r.jump, me_r.htg, me_r.aim[1],
        me_r.teclas, me_r.fg, me_ctrl != NULL, me_f.usa_respaldo);
}

/* ---------------------------------------------------------------- grabacion
   Fichero: "RDE1", u32 1, y muestras MeMuestra de 64 B (<= 60 Hz), en modo anadir. t = segundos desde que se cargo el modulo (vuelve a 0 al recargar).
   banderas: bit0 jump, bit1 zoom, bits 2-10 W A S D Shift Ctrl Space RMB LMB, bit11 primer plano, bit12 C, bit13 Alt, bit14 ctrl valido (v_raw..aim son reales).
   amb = aire | sube<<1 | apuntar<<2. tools/motor_sim.c repite este struct. */
typedef struct { float t, v_raw, htg, rot, tang, aim[4]; unsigned banderas; float v, angulo, pitch; int amb, estado; float fase; } MeMuestra;
_Static_assert(sizeof(MeMuestra) == 64, "MeMuestra debe medir 64 B");
static char me_grab[MAX_PATH]; static HANDLE me_h = INVALID_HANDLE_VALUE; static MeMuestra me_buf[128]; static int me_nbuf;
static LARGE_INTEGER me_gf, me_g0; static double me_g_sig, me_g_vaciado;

static void me_vaciar(void) {
    DWORD w;
    if (!me_nbuf) return;
    if (me_h == INVALID_HANDLE_VALUE) {
        me_h = CreateFileA(me_grab, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (me_h == INVALID_HANDLE_VALUE) { say("entrada: no se puede grabar en %s (%lu)", me_grab, GetLastError()); me_grab[0] = 0; me_nbuf = 0; return; }
        if (GetFileSize(me_h, NULL) == 0) { static const unsigned char cab[8] = {'R', 'D', 'E', '1', 1, 0, 0, 0}; WriteFile(me_h, cab, 8, &w, NULL); }
        say("entrada: grabando en %s", me_grab);
    }
    WriteFile(me_h, me_buf, (DWORD)(me_nbuf * sizeof *me_buf), &w, NULL); me_nbuf = 0;
}
/* real = la entrada del tick viene de me_leer (si no, los campos crudos van a 0) */
static void me_grabar(const MotorEntrada *in, int estado, float fase, int real) {
    if (!me_grab[0] || InterlockedExchange(&me_lock, 1)) return;
    LARGE_INTEGER n; QueryPerformanceCounter(&n); double t = (double)(n.QuadPart - me_g0.QuadPart) / (double)me_gf.QuadPart;
    if (t >= me_g_sig) {
        me_g_sig = t - me_g_sig > 1.0 / 60 ? t + 1.0 / 60 : me_g_sig + 1.0 / 60;
        MeMuestra *m = &me_buf[me_nbuf++]; memset(m, 0, sizeof *m); m->t = (float)t;
        if (real) {
            m->v_raw = me_r.v_raw; m->htg = me_r.htg; m->rot = me_r.rot; m->tang = me_r.tang; memcpy(m->aim, me_r.aim, 16);
            m->banderas = (unsigned)me_r.jump | ((unsigned)me_r.zoom << 1) | ((me_r.teclas & 0x1ff) << 2) | ((unsigned)me_r.fg << 11)
                        | (((me_r.teclas >> 9) & 3) << 12) | ((unsigned)me_r.valido << 14);
        }
        m->v = in->v; m->angulo = in->angulo; m->pitch = in->pitch; m->amb = (in->aire != 0) | ((in->sube != 0) << 1) | ((in->apuntar != 0) << 2);
        m->estado = estado; m->fase = fase;
        if (me_nbuf >= 128 || t - me_g_vaciado >= 1.0) { me_g_vaciado = t; me_vaciar(); }
    }
    InterlockedExchange(&me_lock, 0);
}
static void me_load(const char *ini) {
    char tmp[32];
    GetPrivateProfileStringA("rda", "motor_pitch_signo", "1", tmp, sizeof tmp, ini); me_pitch_signo = (float)atof(tmp);
    me_pos_on = GetPrivateProfileIntA("rda", "motor_pos", 1, ini);
    me_busca_on = GetPrivateProfileIntA("rda", "motor_buscar_ctrl", 0, ini);
    me_respaldo = GetPrivateProfileIntA("rda", "motor_respaldo_teclas", 1, ini);
    GetPrivateProfileStringA("rda", "motor_grabar", "", me_grab, sizeof me_grab, ini);
    if (me_grab[0]) snprintf(me_cap, sizeof me_cap, "%s.cap2", me_grab);
    QueryPerformanceFrequency(&me_gf); QueryPerformanceCounter(&me_g0);
}
/* antes de soltar la DLL (mod_fini): vuelca el bufer y cierra el fichero */
static void motor_entrada_fini(void) {
    for (int i = 0; i < 100 && InterlockedExchange(&me_lock, 1); i++) Sleep(1);
    if (me_grab[0]) me_vaciar();
    me_cap_vaciar();
    if (me_h != INVALID_HANDLE_VALUE) { CloseHandle(me_h); me_h = INVALID_HANDLE_VALUE; }
    me_grab[0] = 0;
    InterlockedExchange(&me_lock, 0);
}
