/* Modo pacifico ([rda] pacifico=1, por defecto): cuando el juego pregunta si un soldado RDA y el jugador son hostiles, el
   jugador pasa a la faccion RDA (equivale al mod player_as_rda). Desvio de la funcion de hostilidad (agente a, agente b) -> al.
   Incluido desde rda_mod.c tras rda_gancho.c. Al descargar la DLL se restaura todo. */
#define HOSTIL_RVA 0x1dabab0u
#define BANDO_MAX 8
typedef unsigned char (*HostilFn)(BYTE *, BYTE *, void *, void *);
/* sub rsp,28h / cmp rcx,rdx / jne +7 / xor al,al / add rsp,28h / ret */
static const BYTE HOSTIL_ORIG[16] = {0x48,0x83,0xec,0x28,0x48,0x3b,0xca,0x75,0x07,0x32,0xc0,0x48,0x83,0xc4,0x28,0xc3};
static HostilFn g_hostil;                     /* trampolin: el prologo desplazado y salto al cuerpo */
static int g_pacifico, g_bando_puesto;
static volatile LONG g_bando_dentro;
static SRWLOCK g_bando_lock = SRWLOCK_INIT;
static struct { BYTE *p, *original, *puesta; } g_bando[BANDO_MAX];
static int g_bando_n;

static int bando_es(const BYTE *faccion, const char *nombre) {
    return faccion && readable(faccion + 0x10, 16) && !strncmp((const char *)faccion + 0x10, nombre, strlen(nombre) + 1);
}

static void bando_cambiar(BYTE *yo, BYTE *otro) {
    BYTE *mia = *(BYTE **)(yo + 0x488), *suya = *(BYTE **)(otro + 0x488);
    if (mia == suya || !bando_es(suya, "RDA") || !bando_es(mia, "Player")) return;
    AcquireSRWLockExclusive(&g_bando_lock);
    int i = 0; while (i < g_bando_n && g_bando[i].p != yo) i++;
    if (i == g_bando_n) { i = g_bando_n < BANDO_MAX ? g_bando_n++ : 0; say("bando: jugador %p pasa a RDA (modo pacifico)", (void *)yo); }
    g_bando[i].p = yo; g_bando[i].original = mia; g_bando[i].puesta = suya;
    *(BYTE **)(yo + 0x488) = suya;
    ReleaseSRWLockExclusive(&g_bando_lock);
}

static unsigned char bando_hostil(BYTE *a, BYTE *b, void *c, void *d) {
    InterlockedIncrement(&g_bando_dentro);
    if (a && b && a != b) {
        BYTE *vt = *(BYTE **)a;   /* solo personajes (lado cliente y servidor), de la misma clase */
        if (vt == *(BYTE **)b && (vt == g_base + RDA_VT_RVA || vt == g_base + 0x5975c38)) {
            DWORD ta = *(DWORD *)(a + 0x514), tb = *(DWORD *)(b + 0x514);
            if (ta == 2 && tb == 1) bando_cambiar(a, b); else if (tb == 2 && ta == 1) bando_cambiar(b, a);
        }
    }
    unsigned char r = g_hostil(a, b, c, d);
    InterlockedDecrement(&g_bando_dentro);
    return r;
}

/* se reintenta desde motor_hilo hasta que el codigo este descifrado */
static void bando_tick(void) {
    static ULONGLONG at;
    if (!g_pacifico || g_bando_puesto || GetTickCount64() < at) return;
    at = GetTickCount64() + 500;
    BYTE *fn = g_base + HOSTIL_RVA;
    if (!readable(fn, 16) || memcmp(fn, HOSTIL_ORIG, 16)) return;
    BYTE *t = gancho_trampolin();
    if (!t) return;
    memcpy(t, HOSTIL_ORIG, 7); t[7] = 0x74; t[8] = 14;              /* je -> rama a == b */
    gancho_salto(t + 9, fn + 16); memcpy(t + 23, HOSTIL_ORIG + 9, 7);
    g_hostil = (HostilFn)t;
    BYTE nuevo[16]; memcpy(nuevo, HOSTIL_ORIG, 16); gancho_salto(nuevo, (const void *)bando_hostil);
    if (gancho_escribir(fn, nuevo)) { g_bando_puesto = 1; say("bando: modo pacifico activo"); }
}

static void bando_load(const char *ini) { g_pacifico = GetPrivateProfileIntA("rda", "pacifico", 1, ini); }

static void bando_fini(void) {
    if (g_bando_puesto) {
        gancho_escribir(g_base + HOSTIL_RVA, HOSTIL_ORIG);
        Sleep(50);
        for (int k = 0; g_bando_dentro && k < 200; k++) Sleep(10);
        g_bando_puesto = 0;
    }
    for (int i = 0; i < g_bando_n; i++) {
        BYTE *p = g_bando[i].p;
        if (readable(p + 0x488, 8) && *(BYTE **)(p + 0x488) == g_bando[i].puesta) *(BYTE **)(p + 0x488) = g_bando[i].original;
    }
    g_bando_n = 0;
}
