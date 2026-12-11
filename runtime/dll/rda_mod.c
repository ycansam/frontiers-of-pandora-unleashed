/* rda_mod.dll: toda la logica del jugador RDA (cambio de tipo, grafo, clips, motor de pose). La base (afopkit.c) la carga y la
   RECARGA EN CALIENTE cuando cambia el archivo: no hace falta cerrar el juego para cambiar codigo, paquetes, flujos ni [rda]. */
#include <windows.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "rda_api.h"
#include "patches.h"
static RdaSay say;
static int readable(const void *p, size_t n) {
    MEMORY_BASIC_INFORMATION mbi;
    if (!VirtualQuery(p, &mbi, sizeof mbi)) return 0;
    if (mbi.State != MEM_COMMIT || (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return 0;
    return (const BYTE *)p + n <= (const BYTE *)mbi.BaseAddress + mbi.RegionSize;
}

/* ---- Jugador RDA con teclas (replica tools/frida_vivo.js, sin Frida) ----
   El hilo worker solo lee teclas y pone banderas; la maquina de estados corre en el hilo del juego
   a traves de stubs puestos en 8 ranuras de la vtable del personaje (rda_tick). */
#define RDA_VT_RVA 0x6193a80u
#define RDA_NSLOTS 8
void *g_orig[RDA_NSLOTS];
static const int RDA_SLOTS[RDA_NSLOTS] = {8, 20, 21, 22, 24, 32, 37, 38};
static BYTE *g_base;
static void *volatile g_P;
static volatile LONG g_want_rda, g_want_navi, g_busy;
static int g_phase;
static ULONGLONG g_deadline;
static DWORD g_wait_ms = 16000, g_auto_ms = 3000;
static ULONGLONG g_auto_at;
static DWORD g_mount_ms = 0;
static char g_out16b[16];
static int g_tv[8];
static char g_out16[16];
typedef void (*SetTypeFn)(void *, int *);
typedef void *(*StrFn)(void *, const char *);

static int rda_poke(BYTE *at, const void *src, size_t n) {
    DWORD old;
    if (!VirtualProtect(at, n, PAGE_EXECUTE_READWRITE, &old)) { say("rda: VirtualProtect fallo (%lu) en %p", GetLastError(), (void *)at); return 0; }
    memcpy(at, src, n);
    VirtualProtect(at, n, old, &old);
    FlushInstructionCache(GetCurrentProcess(), at, n);
    return 1;
}

static void rda_set_type(int t) {
    void *P = g_P;
    g_tv[t & 7] = t;
    ((SetTypeFn)(g_base + 0x3819ed0))(P, &g_tv[t & 7]);
    say("rda: SetCharacterType(%d) -> +0x200=%d", t, *(int *)((BYTE *)P + 0x200));
}

static void rda_navi_on(void) {
    static const BYTE on[8] = {0x8b, 0x02, 0x48, 0x8b, 0xfa, 0x48, 0x8b, 0xd9};
    if (rda_poke(g_base + 0x3819eda, on, 8)) say("rda: navi on");
}

static char g_rda_grafo[260] = "blue/graph objects/character/rda_amp_pilot_01_m.mgraphobject";
static void rda_set_graph(void) {
    const char *path = g_rda_grafo;
    BYTE *g = *(BYTE **)(g_base + 0x98adbb8);
    if (!g || !readable(g + 0xd0, 8)) { say("rda: ajustes no disponibles (global nulo)"); return; }
    BYTE *aj = *(BYTE **)(g + 0xd0);
    if (!aj || !readable(aj + 0xf08, 0x280)) { say("rda: ajustes no disponibles"); return; }
    ((StrFn)(g_base + 0x32906e0))(g_out16, path);
    memcpy(aj + 0xf08 + 0x260, g_out16, 16);
    say("rda: grafo perfil 6 = %s", path);
    if (g_mount_ms) { /* cabeza humana como pieza del perfil 6 (la carga la dispara el montaje tras el cambio) */
        static const char head[] = "blue/graph objects/gear/g_rda_amppilothead_01_cau_m.mgraphobject";
        ((StrFn)(g_base + 0x32906e0))(g_out16b, head);
        *(void **)(aj + 0xf08 + 0x30) = g_out16b;
        *(DWORD *)(aj + 0xf08 + 0x38) = 1;
        *(DWORD *)(aj + 0xf08 + 0x3c) = 1;
        say("rda: pieza de cabeza en perfil 6 = %s", head);
    }
}

/* ---- Clips de animacion con proporciones humanas (jugador RDA) ----
   El animsys del jugador pide sus clips tpp* al registro global de clips residentes (0x180b870 sobre la tabla 0x8de3ae8): ruta -> objeto.
   El objeto guarda en +0x80 el puntero al bloque ACL (tamano, hash, etiqueta 10 ac 10 ac); el decodificador lo lee en cada muestreo.
   Paquete work/rda_clips_humanos.bin (tools/gen_rda_animsys.py): por clip, ruta, desplazamiento ACL y .anim convertido a proporciones humanas.
   Tipo 6: se apunta +0x80 a la version humana; tipo 1: se restaura el puntero original. Los bloques tienen el mismo tamano y formato. */
#define CLIP_TABLA 0x8de3ae8
#define CLIP_BUSCA 0x180b890
#define CLIP_MAX 1400
static BYTE *g_clipblob;
static BYTE *g_clip_obj[CLIP_MAX], *g_clip_orig[CLIP_MAX];
static BYTE *g_clip_nuevo[CLIP_MAX];          /* al restaurar solo se escribe si el objeto sigue apuntando a lo nuestro: si el juego lo libero, la memoria es de otro */
static int g_clip_n, g_clip_on;
static struct { DWORD i; BYTE *reg; } g_clip_pend[CLIP_MAX];    /* clips del paquete que el juego aun no tenia registrados: se reintentan cada 1 s */
static int g_clip_npend, g_clip_pend_avisado;
static ULONGLONG g_clip_pend_at;
/* Bloque ACL dinamico (prueba F0): constantes de rotacion reescritas cada fotograma ([rda] dinamico_idx=<ruta .idx>). */
#include "rda_motor.c"
#include "rda_dyn.c"
#include "rda_gancho.c"
#include "rda_piloto.c"
#include "rda_velocidad.c"
#include "rda_bando.c"

static void rda_clips_load(const char *ini) {
    char path[MAX_PATH];
    GetPrivateProfileStringA("rda", "clips_humanos", "", path, sizeof path, ini);
    if (!path[0]) { say("rda: clips humanos: sin clave clips_humanos en [rda]"); return; }
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { say("rda: clips humanos: no se abre %s", path); return; }
    DWORD sz = GetFileSize(h, NULL), got = 0;
    BYTE *m = (BYTE *)VirtualAlloc(NULL, sz, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (m && ReadFile(h, m, sz, &got, NULL) && got == sz && !memcmp(m, "RDAC", 4)) { g_clipblob = m; say("rda: clips humanos cargados: %lu bytes, %lu clips", sz, *(DWORD *)(m + 4)); }
    else say("rda: clips humanos: lectura incorrecta de %s", path);
    CloseHandle(h);
}

/* El motor de pose corre en su propio hilo (~120 Hz): colgado de la rutina del personaje solo se actualizaba 20 veces por segundo.
   El cerrojo evita que el hilo escriba mientras se rehace la lista de entradas al cambiar clips. */
static SRWLOCK g_motor_lock = SRWLOCK_INIT; static HANDLE g_motor_th; static volatile LONG g_motor_stop;
static DWORD WINAPI motor_hilo(LPVOID v) {
    (void)v;
    while (!g_motor_stop) {
        bando_tick();
        if (g_P) { AcquireSRWLockExclusive(&g_motor_lock); rda_dyn_tick(); ReleaseSRWLockExclusive(&g_motor_lock); rda_piloto_tick(); }
        Sleep(4);
    }
    return 0;
}
static void rda_clips_swap_i(int on);
static void rda_clips_swap(int on) { AcquireSRWLockExclusive(&g_motor_lock); rda_clips_swap_i(on); ReleaseSRWLockExclusive(&g_motor_lock); }
/* un registro del paquete (u16 len + ruta, u32 off, u32 ln, datos): 0 cambiado, 1 no registrado todavia, 2 incoherente o sin sitio */
static int rda_clip_uno(DWORD i, BYTE *reg, char ruta[300]) {
    typedef void *(*FindFn)(void *, const char *);
    FindFn find = (FindFn)(g_base + CLIP_BUSCA);
    WORD lr = *(WORD *)reg;
    memcpy(ruta, reg + 2, lr); ruta[lr] = 0; reg += 2 + lr;
    DWORD off = *(DWORD *)reg; BYTE *data = reg + 8;
    void *slot = find(g_base + CLIP_TABLA, ruta);
    if (!slot || !readable(slot, 8)) return 1;
    BYTE *obj = *(BYTE **)slot;
    if (!obj || !readable(obj, 0x100)) return 1;
    BYTE *cur = *(BYTE **)(obj + 0x80), *nq = data + off;
    if (!cur || !readable(cur, 48) || *(DWORD *)(cur + 8) != 0xac10ac10 || *(DWORD *)(nq + 8) != 0xac10ac10
        || *(WORD *)(cur + 16) != *(WORD *)(nq + 16) || *(DWORD *)(cur + 28) != *(DWORD *)(nq + 28)) return 2;     /* mismo nº de huesos y de muestras; el tamaño puede cambiar */
    if (g_clip_n >= CLIP_MAX) return 2;
    g_clip_obj[g_clip_n] = obj; g_clip_orig[g_clip_n] = cur; g_clip_nuevo[g_clip_n] = nq; g_clip_n++;
    *(BYTE **)(obj + 0x80) = nq;
    rda_dyn_bind((int)i, nq);
    return 0;
}
/* Reposo sin arma del jugador: su animsys usa navi_un_st_cas_idle_01, que comparten los aldeanos (no se puede cambiar el clip). Se
   redirige solo el NODO del jugador ({vtable +0x5bdfa40, puntero a clip}, en *(P+d8,4c8,f28)) a un clip con la pose del motor. */
#define NODO_VT 0x5bdfa40
#define NODO_MAX 8
static BYTE **g_nodo[NODO_MAX], *g_nodo_antes[NODO_MAX], *g_nodo_nuevo; static int g_nodo_n;
static BYTE *rda_clip_obj(const char *ruta) {
    typedef void *(*FindFn)(void *, const char *);
    void *slot = ((FindFn)(g_base + CLIP_BUSCA))(g_base + CLIP_TABLA, ruta);
    return slot && readable(slot, 8) ? *(BYTE **)slot : NULL;
}
static void rda_nodo_poner(void) {
    if (g_nodo_n || !g_P) return;
    BYTE *d = (BYTE *)g_P; static const int salto[3] = {0xd8, 0x4c8, 0xf28};
    for (int k = 0; k < 3; k++) { if (!readable(d + salto[k], 8)) return; d = *(BYTE **)(d + salto[k]); if (!d) return; }
    BYTE *viejo = rda_clip_obj("blue/baked/snowdrop/animation/navi_un_st_cas_idle_01.anim");
    BYTE *nuevo = rda_clip_obj(g_mt_on ? "blue/baked/snowdrop/animation/tppr_stg_st_aim_idle_01.anim" : "blue/baked/snowdrop/animation/TPP_ST_Idle_01.anim");
    if (!viejo || !nuevo) return;
    for (size_t off = 0; off + 16 <= 0x20000 && g_nodo_n < NODO_MAX; off += 8) {
        if (!(off & 0xfff) && !readable(d + off, 0x1010)) break;
        BYTE **q = (BYTE **)(d + off);
        if (q[0] != g_base + NODO_VT || q[1] != viejo) continue;
        g_nodo[g_nodo_n] = q + 1; g_nodo_antes[g_nodo_n] = viejo; g_nodo_n++; q[1] = nuevo; g_nodo_nuevo = nuevo;
    }
    if (g_nodo_n) say("rda: reposo sin arma redirigido (%d nodo)", g_nodo_n);
}
static void rda_nodo_quitar(void) {
    for (int i = 0; i < g_nodo_n; i++) if (readable(g_nodo[i], 8) && *g_nodo[i] == g_nodo_nuevo) *g_nodo[i] = g_nodo_antes[i];
    if (g_nodo_n) say("rda: reposo sin arma restaurado");
    g_nodo_n = 0;
}
/* solo desde mod_tick_core (hilo del juego): el registro de clips no se consulta desde motor_hilo */
static void rda_clips_reintentar(void) {
    if (g_clip_on) { static ULONGLONG at; if (GetTickCount64() >= at) { at = GetTickCount64() + 1000; if (g_mt_on) rda_nodo_poner(); } }
    if (!g_clip_on || !g_clip_npend || GetTickCount64() < g_clip_pend_at) return;
    g_clip_pend_at = GetTickCount64() + 1000;
    char ruta[300], primeras[5][300]; int quedan = 0, tarde = 0;
    AcquireSRWLockExclusive(&g_motor_lock);
    for (int k = 0; k < g_clip_npend; k++) {
        int r = rda_clip_uno(g_clip_pend[k].i, g_clip_pend[k].reg, ruta);
        if (r == 0) tarde++;
        else if (r == 1) { if (quedan < 5) memcpy(primeras[quedan], ruta, sizeof ruta); g_clip_pend[quedan++] = g_clip_pend[k]; }
    }
    g_clip_npend = quedan;
    ReleaseSRWLockExclusive(&g_motor_lock);
    if (!tarde && g_clip_pend_avisado) return;                      /* se registra el primer reintento y cada vez que entra alguno */
    g_clip_pend_avisado = 1;
    say("rda: clips: +%d tarde, faltan %d", tarde, quedan);
    for (int k = 0; k < quedan && k < 5; k++) say("rda: clips:   falta %s", primeras[k]);
}
static void rda_clips_swap_i(int on) {
    if (!g_clipblob) return;
    if (!on) {
        int r = 0;
        rda_nodo_quitar();
        for (int i = 0; i < g_clip_n; i++) if (readable(g_clip_obj[i] + 0x80, 8) && *(BYTE **)(g_clip_obj[i] + 0x80) == g_clip_nuevo[i]) { *(BYTE **)(g_clip_obj[i] + 0x80) = g_clip_orig[i]; r++; }
        g_clip_n = 0; g_clip_on = 0; g_clip_npend = 0; rda_dyn_clear(); say("rda: clips: %d restaurados (Na'vi)", r);
        return;
    }
    if (g_clip_on) return;
    DWORD n = *(DWORD *)(g_clipblob + 4); BYTE *p = g_clipblob + 8; int ok = 0, noreg = 0, mal = 0;
    g_clip_n = 0; g_clip_npend = 0; g_clip_pend_avisado = 0; g_clip_pend_at = GetTickCount64() + 1000;
    for (DWORD i = 0; i < n; i++) {
        WORD lr = *(WORD *)p; char ruta[300]; if (lr >= sizeof ruta) break;
        BYTE *reg = p; p += 2 + lr; p += 8 + *(DWORD *)(p + 4);
        int r = rda_clip_uno(i, reg, ruta);
        if (r == 0) ok++;
        else if (r == 2) mal++;
        else { noreg++; if (g_clip_npend < CLIP_MAX) { g_clip_pend[g_clip_npend].i = i; g_clip_pend[g_clip_npend].reg = reg; g_clip_npend++; } }
    }
    g_clip_on = 1; rda_dyn_report();
    say("rda: clips: %d cambiados a humano, %d no registrados, %d incoherentes de %lu", ok, noreg, mal, (unsigned long)n);
}

/* ---- Cabeza humana del jugador RDA ---- */
static int g_cab = 1, g_cab_poke = 0, g_cab_tex = 0, g_cab_navi = 0;
static DWORD g_cab_reload_ms = 0;
static char g_cabeza_ruta[260] = "blue/graph objects/gear/g_rda_amppilothead_01_cau_m.mgraphobject";
static char g_tmp16[16];
static void *g_hvt[65];

static const char *rda_head_vfn(void *it, unsigned sx, unsigned v) { (void)it; (void)sx; (void)v; return g_cabeza_ruta; }

/* texto de una cadena motor de 16 B (en linea o puntero); NULL si no legible */
static const char *rda_s16(const BYTE *e) {
    if (!e || !readable(e, 16)) return NULL;
    const char *p = e[0xf] ? *(const char **)e : (const char *)e;
    if (!p || !readable(p, 1)) return NULL;
    for (int i = 0; i < 260; i++) {
        if (!readable(p + i, 1)) return NULL;
        if (!p[i]) return p;
    }
    return NULL;
}

static void rda_cabeza(int desmontar) {
    BYTE *P = (BYTE *)g_P;
    if (!P || !readable(P + 0xa88, 8) || !readable(P + 0x210, 8)) { say("rda: cabeza: personaje no legible"); return; }
    BYTE *A = *(BYTE **)(P + 0xa88), *E = *(BYTE **)(P + 0x210);
    if (!A || !E || !readable(A, 0x6b0) || !readable(E, 8)) { say("rda: cabeza: A=%p E=%p no legibles", (void *)A, (void *)E); return; }
    int hidx = -1; BYTE *hT = NULL;
    for (int idx = 0; idx <= 32; idx++) {
        BYTE *e = A + 0xc0 + idx * 0x28;
        const char *t = rda_s16(e);
        if (!t || !t[0]) continue;
        BYTE *T = *(BYTE **)(e + 0x10);
        say("rda: cabeza: ranura %d T=%p '%s'", idx, (void *)T, t);
        if (hidx < 0 && strstr(t, "gear/p_head_")) { hidx = idx; hT = T; }
    }
    if (hidx < 0) { say("rda: cabeza: item no encontrado (sin ranura gear/p_head_)"); return; }
    BYTE *item = ((BYTE *(*)(void *, int *))(g_base + 0x28d3e00))(E, &hidx);
    int ok = item && readable(item, 0x50) && *(BYTE **)(item + 8) == hT && hT && readable(hT, 0x134) && *(int *)(hT + 0x130) == hidx;
    if (!ok) {
        item = NULL;
        for (int s = 0; s <= 32 && !item; s++) {
            int si = s;
            BYTE *it = ((BYTE *(*)(void *, int *))(g_base + 0x28d3e00))(E, &si);
            if (it && readable(it, 0x50) && *(BYTE **)(it + 8) == hT) item = it;
        }
    }
    if (!item) { say("rda: cabeza: item no encontrado"); return; }
    say("rda: cabeza: ranura cabeza idx=%d item=%p", hidx, (void *)item);
    if (desmontar) {
        for (int idx = 0; idx <= 32; idx++) {
            if (idx == hidx) continue;
            const char *t = rda_s16(A + 0xc0 + idx * 0x28);
            if (!t || !t[0]) continue;
            int ii = idx;
            void *ret = ((void *(*)(void *, void *, int *))(g_base + 0x377c4d0))(A, g_tmp16, &ii);
            const char *rt = rda_s16((BYTE *)ret);
            if (rt) {
                char buf[272];
                strncpy(buf, rt, sizeof buf - 1); buf[sizeof buf - 1] = 0;
                ((void (*)(void *, const char *))(g_base + 0x37fe9a0))(A, buf);
            }
            ((void (*)(void *))(g_base + 0x3296fd0))(g_tmp16);
            say("rda: cabeza: desmontada ranura %d", idx);
        }
    }
    void **ov = *(void ***)item;
    int cnt = 65;
    while (cnt > 4 && !readable(ov - 1, (size_t)cnt * 8)) cnt--;
    if (!readable(ov - 1, (size_t)cnt * 8)) { say("rda: cabeza: vtable no legible"); return; }
    memset(g_hvt, 0, sizeof g_hvt);
    memcpy(g_hvt, ov - 1, (size_t)cnt * 8);
    g_hvt[1 + 2] = (void *)rda_head_vfn;
    DWORD n = *(DWORD *)(item + 0x48);
    *(void ***)item = &g_hvt[1];
    if (!g_cab_tex) *(DWORD *)(item + 0x48) = 0;
    ((void (*)(void *, void *, int))(g_base + 0x3737d20))(A, item, 0);
    ((void (*)(void *))(g_base + 0x3737fd0))(A);
    *(void ***)item = ov;
    *(DWORD *)(item + 0x48) = n;
    const char *res = rda_s16(A + 0xc0 + hidx * 0x28);
    say("rda: cabeza: ranura %d ahora '%s' (%s)", hidx, res ? res : "?", res && !strcmp(res, g_cabeza_ruta) ? "OK" : "distinta");
}

static void mod_tick_core(void *self) {
    if (g_P == NULL) {
        if (!readable(self, 0x208) || *(void **)self != (void *)(g_base + RDA_VT_RVA)) return;
        int tp = *(int *)((BYTE *)self + 0x200);
        if (tp == 1 || tp == 2 || tp == 6) {
            g_P = self; say("rda: PERSONAJE %p tipo=%d", self, tp);
            if (g_auto_ms && tp != 6) { g_auto_at = GetTickCount64() + g_auto_ms; say("rda: arranque automatico RDA en %lu ms", g_auto_ms); }
        }
        else return;
    }
    if (g_auto_at && GetTickCount64() >= g_auto_at) { g_auto_at = 0; InterlockedExchange(&g_want_rda, 1); }
    if (InterlockedExchange(&g_busy, 1)) return; /* sin reentrada */
    rda_clips_reintentar();
    if (InterlockedExchange(&g_want_rda, 0)) {
        if (g_cab && g_cab_navi) {
            say("rda: cabeza: F7 solo cabeza (cabeza_navi=1)");
            rda_cabeza(0);
            BYTE *A = *(BYTE **)((BYTE *)g_P + 0xa88);
            if (A && readable(A, 8)) { ((void (*)(void *))(g_base + 0x36f2bd0))(A); say("rda: cabeza: 0x36f2bf0 llamado"); }
            InterlockedExchange(&g_busy, 0);
            return;
        }
        say("rda: F7 secuencia RDA (tipo actual=%d)", *(int *)((BYTE *)g_P + 0x200));
        rda_navi_on();
        rda_set_type(1);
        rda_clips_swap(0);
        g_phase = 1;
        g_deadline = GetTickCount64() + g_wait_ms;
    } else if (InterlockedExchange(&g_want_navi, 0)) {
        say("rda: F8 Na'vi (tipo actual=%d)", *(int *)((BYTE *)g_P + 0x200));
        g_phase = 0;
        rda_navi_on();
        rda_set_type(1);
        rda_clips_swap(0);
    } else if (g_phase == 1 && GetTickCount64() >= g_deadline) {
        static const BYTE six = 0x06, two = 0x02;
        g_phase = 0;
        if (g_cab) {
            const BYTE *v = g_cab_poke ? &six : &two;
            if (rda_poke(g_base + 0x36a831d, v, 1)) say("rda: poke base+0x36a831d = %02X", *v);
            rda_set_graph();
            rda_cabeza(!g_cab_poke);
            rda_clips_swap(1);
            rda_set_type(6);
            if (g_cab_reload_ms) { g_phase = 3; g_deadline = GetTickCount64() + g_cab_reload_ms; say("rda: cabeza: recarga en %lu ms", g_cab_reload_ms); }
            InterlockedExchange(&g_busy, 0);
            return;
        }
        if (rda_poke(g_base + 0x36a831d, &six, 1)) say("rda: poke base+0x36a831d = 06");
        rda_set_graph();
        rda_clips_swap(1);
        rda_set_type(6);
        if (g_mount_ms) { g_phase = 2; g_deadline = GetTickCount64() + g_mount_ms; }
    } else if (g_phase == 3 && GetTickCount64() >= g_deadline) {
        g_phase = 0;
        BYTE *A = *(BYTE **)((BYTE *)g_P + 0xa88);
        if (A && readable(A, 8)) { ((void (*)(void *))(g_base + 0x36f2bd0))(A); say("rda: cabeza: recarga 0x36f2bf0 llamada"); }
        else say("rda: cabeza: recarga omitida (A no legible)");
    } else if (g_phase == 2 && GetTickCount64() >= g_deadline) {
        g_phase = 0;
        ((void (*)(void *))(g_base + 0x381b4f0))(g_P);
        say("rda: montaje 0x381b510 llamado (cabeza)");
    }
    InterlockedExchange(&g_busy, 0);
}

static int rda_ini_key(const char *name, int def, const char *ini) {
    char b[32];
    GetPrivateProfileStringA("rda", name, "", b, sizeof b, ini);
    return b[0] ? (int)strtol(b, NULL, 0) : def;
}

/* parches de memoria en vivo (todo el proyecto): SOLO los pedidos en [rda] parches_vivos=nombre:1,otro:0. No se sincronizan solos porque la
   secuencia RDA cambia a proposito los bytes de algunos (tipo2_*, tipo6_*). */
static void parches_vivos(const char *ini) {
    char pedidos[512]; GetPrivateProfileStringA("rda", "parches_vivos", "", pedidos, sizeof pedidos, ini);
    for (char *t = strtok(pedidos, ","); t; t = strtok(NULL, ",")) {
        char *d = strchr(t, ':'); if (!d) continue; *d = 0; int on = atoi(d + 1);
        for (int i = 0; i < PATCH_COUNT; i++) {
            const Patch *p = &PATCHES[i]; BYTE *at = g_base + p->rva;
            if (strcmp(p->name, t) || !readable(at, p->n)) continue;
            if (on && memcmp(at, p->expect, p->n) == 0) { if (rda_poke(at, p->patch, p->m)) say("%s: aplicado en vivo", p->name); }
            else if (!on && memcmp(at, p->patch, p->m) == 0) { if (rda_poke(at, p->expect, p->m)) say("%s: deshecho en vivo", p->name); }
        }
    }
}

__declspec(dllexport) void mod_init(RdaSay log, BYTE *base, const char *ini, const RdaEstado *st) {
    say = log; g_base = base;
    parches_vivos(ini);
    g_wait_ms = (DWORD)rda_ini_key("espera_ms", 16000, ini);
    g_auto_ms = (DWORD)rda_ini_key("auto_ms", 3000, ini);
    { char r[260]; GetPrivateProfileStringA("rda", "grafo", "", r, sizeof r, ini); if (r[0]) { strncpy(g_rda_grafo, r, sizeof g_rda_grafo - 1); g_rda_grafo[sizeof g_rda_grafo - 1] = 0; } say("rda: grafo=%s", g_rda_grafo); }
    rda_piloto_load(ini);
    vel_load(ini);
    g_mount_ms = (DWORD)rda_ini_key("montar_ms", 0, ini);
    rda_clips_load(ini);
    rda_dyn_load(ini);
    bando_load(ini);
    g_cab = rda_ini_key("cabeza", 1, ini);
    g_cab_poke = rda_ini_key("cabeza_poke", 0, ini);
    g_cab_tex = rda_ini_key("cabeza_texturas", 0, ini);
    g_cab_reload_ms = (DWORD)rda_ini_key("cabeza_recarga_ms", 0, ini);
    g_cab_navi = rda_ini_key("cabeza_navi", 0, ini);
    { char r[260]; GetPrivateProfileStringA("rda", "cabeza_ruta", "", r, sizeof r, ini); if (r[0]) strcpy(g_cabeza_ruta, r); }
    say("rda: cabeza=%d poke=%d texturas=%d recarga=%lu navi=%d ruta=%s", g_cab, g_cab_poke, g_cab_tex, g_cab_reload_ms, g_cab_navi, g_cabeza_ruta);
    if (st->P) {                                  /* recarga: recuperar el estado y volver a poner los clips si ya era RDA */
        g_P = st->P; g_phase = st->phase; g_deadline = st->deadline; g_auto_at = st->auto_at;
        if (st->es_rda) {                         /* dejar los bytes como los deja la secuencia RDA */
            static const BYTE six = 0x06;
            rda_navi_on(); rda_poke(g_base + 0x36a831d, &six, 1); rda_clips_swap(1);
        }
    }
    if (GetPrivateProfileIntA("rda", "remontar", 0, ini)) {      /* una vez: volver a montar el RDA (p. ej. tras cambiar `grafo`) */
        WritePrivateProfileStringA("rda", "remontar", "0", ini); InterlockedExchange(&g_want_rda, 1); say("mod: remontar RDA");
    }
    g_motor_stop = 0; g_motor_th = CreateThread(NULL, 0, motor_hilo, NULL, 0, NULL);
    say("mod: cargado (%s)", st->P ? "recarga" : "primera vez");
}

__declspec(dllexport) void mod_tick(void *self, int rda, int navi) {
    if (rda) InterlockedExchange(&g_want_rda, 1);
    if (navi) InterlockedExchange(&g_want_navi, 1);
    mod_tick_core(self);
}

__declspec(dllexport) void mod_fini(RdaEstado *st) {
    if (g_motor_th) { InterlockedExchange(&g_motor_stop, 1); WaitForSingleObject(g_motor_th, 2000); CloseHandle(g_motor_th); g_motor_th = NULL; }
    bando_fini();
    vel_fini();
    rda_piloto_fini();
    motor_entrada_fini();                           /* cerrar la grabacion antes de la recarga */
    st->P = g_P; st->phase = g_phase; st->deadline = g_deadline; st->auto_at = g_auto_at; st->es_rda = g_clip_on;
    if (g_clip_on) rda_clips_swap(0);             /* los punteros originales vuelven antes de soltar la DLL; los bloques no se liberan */
}

BOOL WINAPI DllMain(HINSTANCE i, DWORD r, LPVOID v) { (void)v; if (r == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(i); return TRUE; }
