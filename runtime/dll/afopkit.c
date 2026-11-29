/* AFOPKit: proxy de version.dll. Aplica en memoria los parches de runtime/patches.json
   (tabla generada en patches.h por 'kit rt build'). No toca afop.exe en disco.
   Cada parche espera a que sus bytes sean los esperados (Denuvo descifra tarde), se aplica una vez y se registra
   en afopkit_log.txt. afopkit.ini ([patches] nombre=0|1) activa o desactiva cada uno sin recompilar. */
#include <windows.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "patches.h"

#define WAIT_TRIES 1200 /* 1200 x 500 ms = 10 min */

const char AFOPKIT_MARK[] = "AFOPKIT-PROXY";
static HANDLE g_log = INVALID_HANDLE_VALUE;

static void say(const char *fmt, ...) {
    char line[512];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(line, sizeof line - 2, fmt, ap);
    va_end(ap);
    if (n < 0 || g_log == INVALID_HANDLE_VALUE) return;
    line[n++] = '\r';
    line[n++] = '\n';
    DWORD w;
    WriteFile(g_log, line, (DWORD)n, &w, NULL);
}

static void beside_exe(char *out, const char *file) {
    GetModuleFileNameA(NULL, out, MAX_PATH);
    char *slash = strrchr(out, '\\');
    strcpy(slash ? slash + 1 : out, file);
}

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

void rda_tick(void *self);
#define RDA_STUB(n, off) __asm__(".text\n.globl rda_stub" #n "\nrda_stub" #n ":\n" \
    "\tpushq %rcx\n\tpushq %rdx\n\tpushq %r8\n\tpushq %r9\n\tsubq $104,%rsp\n" \
    "\tmovups %xmm0,32(%rsp)\n\tmovups %xmm1,48(%rsp)\n\tmovups %xmm2,64(%rsp)\n\tmovups %xmm3,80(%rsp)\n" \
    "\tcall rda_tick\n" \
    "\tmovups 32(%rsp),%xmm0\n\tmovups 48(%rsp),%xmm1\n\tmovups 64(%rsp),%xmm2\n\tmovups 80(%rsp),%xmm3\n" \
    "\taddq $104,%rsp\n\tpopq %r9\n\tpopq %r8\n\tpopq %rdx\n\tpopq %rcx\n" \
    "\tjmp *g_orig+" #off "(%rip)\n");
RDA_STUB(0, 0) RDA_STUB(1, 8) RDA_STUB(2, 16) RDA_STUB(3, 24)
RDA_STUB(4, 32) RDA_STUB(5, 40) RDA_STUB(6, 48) RDA_STUB(7, 56)
extern void rda_stub0(void), rda_stub1(void), rda_stub2(void), rda_stub3(void),
            rda_stub4(void), rda_stub5(void), rda_stub6(void), rda_stub7(void);
static void (*const RDA_STUBS[RDA_NSLOTS])(void) = {rda_stub0, rda_stub1, rda_stub2, rda_stub3,
                                                    rda_stub4, rda_stub5, rda_stub6, rda_stub7};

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
    ((SetTypeFn)(g_base + 0x3819ef0))(P, &g_tv[t & 7]);
    say("rda: SetCharacterType(%d) -> +0x200=%d", t, *(int *)((BYTE *)P + 0x200));
}

static void rda_navi_on(void) {
    static const BYTE on[8] = {0x8b, 0x02, 0x48, 0x8b, 0xfa, 0x48, 0x8b, 0xd9};
    if (rda_poke(g_base + 0x3819efa, on, 8)) say("rda: navi on");
}

static char g_rda_grafo[260] = "blue/graph objects/character/rda_amp_pilot_01_m.mgraphobject";
static void rda_set_graph(void) {
    const char *path = g_rda_grafo;
    BYTE *g = *(BYTE **)(g_base + 0x98adbb8);
    if (!g || !readable(g + 0xd0, 8)) { say("rda: ajustes no disponibles (global nulo)"); return; }
    BYTE *aj = *(BYTE **)(g + 0xd0);
    if (!aj || !readable(aj + 0xf08, 0x280)) { say("rda: ajustes no disponibles"); return; }
    ((StrFn)(g_base + 0x32906c0))(g_out16, path);
    memcpy(aj + 0xf08 + 0x260, g_out16, 16);
    say("rda: grafo perfil 6 = %s", path);
    if (g_mount_ms) { /* cabeza humana como pieza del perfil 6 (la carga la dispara el montaje tras el cambio) */
        static const char head[] = "blue/graph objects/gear/g_rda_amppilothead_01_cau_m.mgraphobject";
        ((StrFn)(g_base + 0x32906c0))(g_out16b, head);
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
#define CLIP_BUSCA 0x180b870
#define CLIP_MAX 1400
static BYTE *g_clipblob;
static BYTE *g_clip_obj[CLIP_MAX], *g_clip_orig[CLIP_MAX];
static int g_clip_n, g_clip_on;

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

static void rda_clips_swap(int on) {
    if (!g_clipblob) return;
    typedef void *(*FindFn)(void *, const char *);
    FindFn find = (FindFn)(g_base + CLIP_BUSCA);
    if (!on) {
        int r = 0;
        for (int i = 0; i < g_clip_n; i++) if (readable(g_clip_obj[i] + 0x80, 8)) { *(BYTE **)(g_clip_obj[i] + 0x80) = g_clip_orig[i]; r++; }
        g_clip_n = 0; g_clip_on = 0; say("rda: clips: %d restaurados (Na'vi)", r);
        return;
    }
    if (g_clip_on) return;
    DWORD n = *(DWORD *)(g_clipblob + 4); BYTE *p = g_clipblob + 8; int ok = 0, noreg = 0, mal = 0;
    g_clip_n = 0;
    for (DWORD i = 0; i < n; i++) {
        WORD lr = *(WORD *)p; char ruta[300]; if (lr >= sizeof ruta) break;
        memcpy(ruta, p + 2, lr); ruta[lr] = 0; p += 2 + lr;
        DWORD off = *(DWORD *)p, ln = *(DWORD *)(p + 4); BYTE *data = p + 8; p += 8 + ln;
        void *slot = find(g_base + CLIP_TABLA, ruta);
        if (!slot || !readable(slot, 8)) { noreg++; continue; }
        BYTE *obj = *(BYTE **)slot;
        if (!obj || !readable(obj, 0x100)) { noreg++; continue; }
        BYTE *cur = *(BYTE **)(obj + 0x80), *nq = data + off;
        if (!cur || !readable(cur, 16) || *(DWORD *)(cur + 8) != 0xac10ac10 || *(DWORD *)(nq + 8) != 0xac10ac10 || *(DWORD *)cur != *(DWORD *)nq) { mal++; continue; }
        if (g_clip_n >= CLIP_MAX) break;
        g_clip_obj[g_clip_n] = obj; g_clip_orig[g_clip_n] = cur; g_clip_n++;
        *(BYTE **)(obj + 0x80) = nq; ok++;
    }
    g_clip_on = 1;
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
    BYTE *item = ((BYTE *(*)(void *, int *))(g_base + 0x28d3de0))(E, &hidx);
    int ok = item && readable(item, 0x50) && *(BYTE **)(item + 8) == hT && hT && readable(hT, 0x134) && *(int *)(hT + 0x130) == hidx;
    if (!ok) {
        item = NULL;
        for (int s = 0; s <= 32 && !item; s++) {
            int si = s;
            BYTE *it = ((BYTE *(*)(void *, int *))(g_base + 0x28d3de0))(E, &si);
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
            void *ret = ((void *(*)(void *, void *, int *))(g_base + 0x377c4f0))(A, g_tmp16, &ii);
            const char *rt = rda_s16((BYTE *)ret);
            if (rt) {
                char buf[272];
                strncpy(buf, rt, sizeof buf - 1); buf[sizeof buf - 1] = 0;
                ((void (*)(void *, const char *))(g_base + 0x37fe9c0))(A, buf);
            }
            ((void (*)(void *))(g_base + 0x3296fb0))(g_tmp16);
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
    ((void (*)(void *, void *, int))(g_base + 0x3737d40))(A, item, 0);
    ((void (*)(void *))(g_base + 0x3737ff0))(A);
    *(void ***)item = ov;
    *(DWORD *)(item + 0x48) = n;
    const char *res = rda_s16(A + 0xc0 + hidx * 0x28);
    say("rda: cabeza: ranura %d ahora '%s' (%s)", hidx, res ? res : "?", res && !strcmp(res, g_cabeza_ruta) ? "OK" : "distinta");
}

void rda_tick(void *self) {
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
    if (InterlockedExchange(&g_want_rda, 0)) {
        if (g_cab && g_cab_navi) {
            say("rda: cabeza: F7 solo cabeza (cabeza_navi=1)");
            rda_cabeza(0);
            BYTE *A = *(BYTE **)((BYTE *)g_P + 0xa88);
            if (A && readable(A, 8)) { ((void (*)(void *))(g_base + 0x36f2bf0))(A); say("rda: cabeza: 0x36f2bf0 llamado"); }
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
            if (rda_poke(g_base + 0x36a833d, v, 1)) say("rda: poke base+0x36a833d = %02X", *v);
            rda_set_graph();
            rda_cabeza(!g_cab_poke);
            rda_clips_swap(1);
            rda_set_type(6);
            if (g_cab_reload_ms) { g_phase = 3; g_deadline = GetTickCount64() + g_cab_reload_ms; say("rda: cabeza: recarga en %lu ms", g_cab_reload_ms); }
            InterlockedExchange(&g_busy, 0);
            return;
        }
        if (rda_poke(g_base + 0x36a833d, &six, 1)) say("rda: poke base+0x36a833d = 06");
        rda_set_graph();
        rda_clips_swap(1);
        rda_set_type(6);
        if (g_mount_ms) { g_phase = 2; g_deadline = GetTickCount64() + g_mount_ms; }
    } else if (g_phase == 3 && GetTickCount64() >= g_deadline) {
        g_phase = 0;
        BYTE *A = *(BYTE **)((BYTE *)g_P + 0xa88);
        if (A && readable(A, 8)) { ((void (*)(void *))(g_base + 0x36f2bf0))(A); say("rda: cabeza: recarga 0x36f2bf0 llamada"); }
        else say("rda: cabeza: recarga omitida (A no legible)");
    } else if (g_phase == 2 && GetTickCount64() >= g_deadline) {
        g_phase = 0;
        ((void (*)(void *))(g_base + 0x381b510))(g_P);
        say("rda: montaje 0x381b510 llamado (cabeza)");
    }
    InterlockedExchange(&g_busy, 0);
}

static int rda_ini_key(const char *name, int def, const char *ini) {
    char b[32];
    GetPrivateProfileStringA("rda", name, "", b, sizeof b, ini);
    return b[0] ? (int)strtol(b, NULL, 0) : def;
}

/* ---- Grafos de NPC como jugador: componentes de agente ausentes ----
   El motor lee [[obj+0x28]+0x690] (0x36f355c) y [[obj+0x740]+0x3e50] (0x1c75493) sin comprobar nulo.
   0x36f355c: salta a la salida que el propio codigo usa si [obj+0x28] es nulo (0x36f35ad).
   0x1c75493: apunta [obj+0x740] a un bloque de ceros y reintenta (el codigo ya trata [..+0x3e50]==0). */
static BYTE g_ceros[0x6000];
static LONG CALLBACK veh_nulo(PEXCEPTION_POINTERS ep) {
    if (ep->ExceptionRecord->ExceptionCode != EXCEPTION_ACCESS_VIOLATION || !g_base) return EXCEPTION_CONTINUE_SEARCH;
    CONTEXT *c = ep->ContextRecord; DWORD64 rip = c->Rip, b = (DWORD64)g_base;
    if (rip == b + 0x36f355c && c->Rcx == 0) { c->Rip = b + 0x36f35ad; return EXCEPTION_CONTINUE_EXECUTION; }
    if (rip == b + 0x1c75493 && c->Rax == 0 && c->Rsi > 0x10000) { *(void **)(c->Rsi + 0x740) = g_ceros; c->Rax = (DWORD64)g_ceros; return EXCEPTION_CONTINUE_EXECUTION; }
    return EXCEPTION_CONTINUE_SEARCH;
}

static void rda_start(BYTE *base, const char *ini) {
    g_base = base;
    AddVectoredExceptionHandler(1, veh_nulo); say("rda: manejador de componentes nulos instalado");
    int k_rda = rda_ini_key("tecla_rda", 0x76, ini), k_navi = rda_ini_key("tecla_navi", 0x77, ini);
    g_wait_ms = (DWORD)rda_ini_key("espera_ms", 16000, ini);
    g_auto_ms = (DWORD)rda_ini_key("auto_ms", 3000, ini);
    { char r[260]; GetPrivateProfileStringA("rda", "grafo", "", r, sizeof r, ini); if (r[0]) { strncpy(g_rda_grafo, r, sizeof g_rda_grafo - 1); g_rda_grafo[sizeof g_rda_grafo - 1] = 0; } say("rda: grafo=%s", g_rda_grafo); }
    g_mount_ms = (DWORD)rda_ini_key("montar_ms", 0, ini);
    rda_clips_load(ini);
    g_cab = rda_ini_key("cabeza", 1, ini);
    g_cab_poke = rda_ini_key("cabeza_poke", 0, ini);
    g_cab_tex = rda_ini_key("cabeza_texturas", 0, ini);
    g_cab_reload_ms = (DWORD)rda_ini_key("cabeza_recarga_ms", 0, ini);
    g_cab_navi = rda_ini_key("cabeza_navi", 0, ini);
    { char r[260]; GetPrivateProfileStringA("rda", "cabeza_ruta", "", r, sizeof r, ini); if (r[0]) strcpy(g_cabeza_ruta, r); }
    say("rda: cabeza=%d poke=%d texturas=%d recarga=%lu navi=%d ruta=%s", g_cab, g_cab_poke, g_cab_tex, g_cab_reload_ms, g_cab_navi, g_cabeza_ruta);
    say("rda: teclas rda=0x%X navi=0x%X espera=%lu ms", k_rda, k_navi, g_wait_ms);
    BYTE *vt = base + RDA_VT_RVA;
    int hooked = 0;
    for (int tries = 0; tries < WAIT_TRIES && !hooked; tries++) {
        int ok = 1;
        for (int i = 0; i < RDA_NSLOTS && ok; i++) {
            void *f;
            if (!readable(vt + 8 * RDA_SLOTS[i], 8)) { ok = 0; break; }
            f = *(void **)(vt + 8 * RDA_SLOTS[i]);
            if (!f || !readable(f, 1)) ok = 0;
        }
        if (!ok) { Sleep(500); continue; }
        for (int i = 0; i < RDA_NSLOTS; i++) g_orig[i] = *(void **)(vt + 8 * RDA_SLOTS[i]);
        for (int i = 0; i < RDA_NSLOTS; i++) {
            void *stub = (void *)RDA_STUBS[i];
            if (rda_poke(vt + 8 * RDA_SLOTS[i], &stub, 8)) say("rda: ranura %d enganchada (orig %p)", RDA_SLOTS[i], g_orig[i]);
        }
        hooked = 1;
    }
    if (!hooked) { say("rda: vtable no valida, sin gancho"); return; }
    int d_rda = 0, d_navi = 0;
    for (;;) {
        int a = (GetAsyncKeyState(k_rda) & 0x8000) != 0, b = (GetAsyncKeyState(k_navi) & 0x8000) != 0;
        if (a && !d_rda) { say("rda: tecla RDA%s", g_P ? "" : " (esperando al personaje)"); InterlockedExchange(&g_want_rda, 1); }
        if (b && !d_navi) { say("rda: tecla Na'vi%s", g_P ? "" : " (esperando al personaje)"); InterlockedExchange(&g_want_navi, 1); }
        d_rda = a; d_navi = b;
        Sleep(100);
    }
}

static DWORD WINAPI worker(LPVOID unused) {
    (void)unused;
    char ini[MAX_PATH];
    beside_exe(ini, "afopkit.ini");
    BYTE *base = (BYTE *)GetModuleHandleA(NULL);
    int done[PATCH_COUNT] = {0};
    int left = PATCH_COUNT;
    for (int tries = 0; left > 0 && tries < WAIT_TRIES; tries++) {
        for (int i = 0; i < PATCH_COUNT; i++) {
            const Patch *p = &PATCHES[i];
            if (done[i]) continue;
            if (!GetPrivateProfileIntA("patches", p->name, p->enabled, ini)) {
                say("%s: desactivado", p->name);
                done[i] = 1; left--;
                continue;
            }
            BYTE *at = base + p->rva;
            if (!readable(at, p->n)) continue;
            if (memcmp(at, p->patch, p->m) == 0) {
                say("%s: ya estaba aplicado", p->name);
                done[i] = 1; left--;
                continue;
            }
            if (memcmp(at, p->expect, p->n) != 0) continue;
            DWORD old;
            if (VirtualProtect(at, p->n, PAGE_EXECUTE_READWRITE, &old)) {
                memcpy(at, p->patch, p->m);
                VirtualProtect(at, p->n, old, &old);
                FlushInstructionCache(GetCurrentProcess(), at, p->n);
                say("%s: aplicado en base+0x%X (intento %d)", p->name, p->rva, tries);
            } else {
                say("%s: VirtualProtect fallo (%lu)", p->name, GetLastError());
            }
            done[i] = 1; left--;
        }
        if (left > 0) Sleep(500);
    }
    for (int i = 0; i < PATCH_COUNT; i++)
        if (!done[i]) say("%s: los bytes de base+0x%X no coinciden (otra version del juego?)", PATCHES[i].name, PATCHES[i].rva);
    rda_start(base, ini);
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(inst);
        char sys[MAX_PATH];
        GetSystemDirectoryA(sys, MAX_PATH);
        strcat(sys, "\\version.dll");
        HMODULE real = LoadLibraryA(sys);
        for (int i = 0; i < EXPORT_COUNT; i++) g_real[i] = real ? (void *)GetProcAddress(real, EXPORT_NAMES[i]) : NULL;
        char path[MAX_PATH];
        beside_exe(path, "afopkit_log.txt");
        g_log = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        say("AFOPKit cargado; %d parche(s)", PATCH_COUNT);
        HANDLE t = CreateThread(NULL, 0, worker, NULL, 0, NULL);
        if (t) CloseHandle(t);
    }
    return TRUE;
}
