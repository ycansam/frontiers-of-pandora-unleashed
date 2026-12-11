/* AFOPKit: proxy de version.dll. Aplica en memoria los parches de runtime/patches.json
   (tabla generada en patches.h por 'kit rt build'). No toca afop.exe en disco.
   Cada parche espera a que sus bytes sean los esperados (Denuvo descifra tarde), se aplica una vez y se registra
   en afopkit_log.txt. afopkit.ini ([patches] nombre=0|1) activa o desactiva cada uno sin recompilar. */
#include <windows.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "patches.h"
#include "rda_api.h"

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

/* ---- Ganchos del personaje: la base solo engancha y delega en rda_mod.dll ---- */
#define RDA_VT_RVA 0x6193a80u
#define RDA_NSLOTS 8
void *g_orig[RDA_NSLOTS];
static const int RDA_SLOTS[RDA_NSLOTS] = {8, 20, 21, 22, 24, 32, 37, 38};
static BYTE *g_base;
static volatile LONG g_want_rda, g_want_navi;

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

/* ---- carga y recarga en caliente de rda_mod.dll ---- */
static char g_ini[MAX_PATH], g_modsrc[MAX_PATH];
static volatile LONG g_en_tick;
static HMODULE g_mod; static RdaTick g_modtick; static RdaFini g_modfini; static RdaEstado g_est;
static FILETIME g_modft; static ULONGLONG g_modchk; static int g_modn;

static void mod_revisar(void) {
    WIN32_FILE_ATTRIBUTE_DATA a;
    if (!GetFileAttributesExA(g_modsrc, GetFileExInfoStandard, &a)) return;
    if (g_mod && !CompareFileTime(&a.ftLastWriteTime, &g_modft)) return;
    char copia[MAX_PATH], vieja[MAX_PATH] = "";
    snprintf(copia, sizeof copia, "%s.vivo%lu_%d.dll", g_modsrc, GetCurrentProcessId(), ++g_modn);
    if (!CopyFileA(g_modsrc, copia, FALSE)) return;                     /* aun se esta escribiendo: se reintenta */
    HMODULE m = LoadLibraryA(copia);
    if (!m) { say("mod: no carga %s (%lu)", copia, GetLastError()); g_modft = a.ftLastWriteTime; return; }
    RdaInit ini = (RdaInit)(void *)GetProcAddress(m, "mod_init");
    RdaTick tick = (RdaTick)(void *)GetProcAddress(m, "mod_tick");
    RdaFini fini = (RdaFini)(void *)GetProcAddress(m, "mod_fini");
    if (!ini || !tick || !fini) { say("mod: faltan exportaciones"); FreeLibrary(m); g_modft = a.ftLastWriteTime; return; }
    if (g_mod) { g_modfini(&g_est); GetModuleFileNameA(g_mod, vieja, sizeof vieja); FreeLibrary(g_mod); DeleteFileA(vieja); }
    g_mod = m; g_modtick = tick; g_modfini = fini; g_modft = a.ftLastWriteTime;
    ini(say, g_base, g_ini, &g_est);
}

void rda_tick(void *self) {
    if (InterlockedExchange(&g_en_tick, 1)) return;                     /* un solo hilo a la vez: la recarga no puede pillar a otro dentro */
    ULONGLONG t = GetTickCount64();
    if (t - g_modchk >= 500 && readable(self, 8) && *(void **)self == (void *)(g_base + RDA_VT_RVA)) { g_modchk = t; mod_revisar(); }
    if (g_mod) g_modtick(self, InterlockedExchange(&g_want_rda, 0), InterlockedExchange(&g_want_navi, 0));
    InterlockedExchange(&g_en_tick, 0);
}

/* ---- Grafos de NPC como jugador: componentes de agente ausentes ----
   El motor lee [[obj+0x28]+0x690] (0x36f355c) y [[obj+0x740]+0x3e50] (0x1c75493) sin comprobar nulo.
   0x36f355c: salta a la salida que el propio codigo usa si [obj+0x28] es nulo (0x36f35ad).
   0x1c75493: apunta [obj+0x740] a un bloque de ceros y reintenta (el codigo ya trata [..+0x3e50]==0). */
static BYTE g_ceros[0x6000];
static LONG CALLBACK veh_nulo(PEXCEPTION_POINTERS ep) {
    if (ep->ExceptionRecord->ExceptionCode != EXCEPTION_ACCESS_VIOLATION || !g_base) return EXCEPTION_CONTINUE_SEARCH;
    CONTEXT *c = ep->ContextRecord; DWORD64 rip = c->Rip, b = (DWORD64)g_base;
    if (rip == b + 0x36f353c && c->Rcx == 0) { c->Rip = b + 0x36f358d; return EXCEPTION_CONTINUE_EXECUTION; }
    if (rip == b + 0x1c754b3 && c->Rax == 0 && c->Rsi > 0x10000) { *(void **)(c->Rsi + 0x740) = g_ceros; c->Rax = (DWORD64)g_ceros; return EXCEPTION_CONTINUE_EXECUTION; }
    return EXCEPTION_CONTINUE_SEARCH;
}

static void rda_start(BYTE *base, const char *ini) {
    g_base = base;
    AddVectoredExceptionHandler(1, veh_nulo); say("rda: manejador de componentes nulos instalado");
    int k_rda = (int)GetPrivateProfileIntA("rda", "tecla_rda", 0x76, ini), k_navi = (int)GetPrivateProfileIntA("rda", "tecla_navi", 0x77, ini);
    strncpy(g_ini, ini, sizeof g_ini - 1);
    GetPrivateProfileStringA("rda", "modulo", "C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/runtime/rda_mod.dll", g_modsrc, sizeof g_modsrc, ini);
    say("rda: modulo recargable = %s", g_modsrc);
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
        if (a && !d_rda) { say("rda: tecla RDA"); InterlockedExchange(&g_want_rda, 1); }
        if (b && !d_navi) { say("rda: tecla Na'vi"); InterlockedExchange(&g_want_navi, 1); }
        d_rda = a; d_navi = b;
        Sleep(100);
    }
}

/* La parte RDA va en su hilo: antes esperaba a que se aplicasen TODOS los parches (hasta 10 min si alguno no coincidia aun). */
static DWORD WINAPI rda_hilo(LPVOID unused) {
    (void)unused;
    static char ini[MAX_PATH];
    beside_exe(ini, "afopkit.ini");
    Sleep(20000);
    rda_start((BYTE *)GetModuleHandleA(NULL), ini);
    return 0;
}

static DWORD WINAPI worker(LPVOID unused) {
    (void)unused;
    char ini[MAX_PATH];
    beside_exe(ini, "afopkit.ini");
    BYTE *base = (BYTE *)GetModuleHandleA(NULL);
    { HANDLE h = CreateThread(NULL, 0, rda_hilo, NULL, 0, NULL); if (h) CloseHandle(h); }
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
