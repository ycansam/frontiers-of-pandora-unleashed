/* Desvios nativos: salto absoluto de 14 bytes escrito de una vez sobre un inicio de funcion alineado a 16.
   Incluido desde rda_mod.c (usa g_base y readable). */
#include <emmintrin.h>

static void gancho_salto(BYTE *en, const void *destino) {          /* jmp [rip+0] + direccion */
    static const BYTE jmp[6] = {0xff, 0x25, 0, 0, 0, 0};
    memcpy(en, jmp, 6); memcpy(en + 6, &destino, 8);
}

/* los 16 bytes se escriben en una sola instruccion: otros hilos nunca ven media instruccion */
static int gancho_escribir(BYTE *en, const BYTE *bytes) {
    DWORD old;
    if (!VirtualProtect(en, 16, PAGE_EXECUTE_READWRITE, &old)) return 0;
    _mm_store_si128((__m128i *)en, _mm_loadu_si128((const __m128i *)bytes));
    VirtualProtect(en, 16, old, &old);
    FlushInstructionCache(GetCurrentProcess(), en, 16);
    return 1;
}

static BYTE *gancho_trampolin(void) { return (BYTE *)VirtualAlloc(NULL, 64, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE); }
