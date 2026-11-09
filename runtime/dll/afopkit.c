/* AFOPKit: proxy de version.dll. Aplica en memoria los parches de runtime/patches.json
   (tabla generada en patches.h por 'kit rt build'). No toca afop.exe en disco.
   Cada parche espera a que sus bytes sean los esperados (Denuvo descifra tarde), se aplica una vez y se registra
   en afopkit_log.txt. afopkit.ini ([patches] nombre=0|1) activa o desactiva cada uno sin recompilar. */
#include <windows.h>
#include <stdarg.h>
#include <stdio.h>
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
