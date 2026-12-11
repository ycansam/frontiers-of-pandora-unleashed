/* Velocidades del soldado ([rda] velocidad=1, por defecto): reescribe mySpeed de controllersettings.juice ya cargado.
   Cada bloque se reconoce por {mySpeed, myMinAcceleration, myMaxAcceleration} (b y c hasta 4 floats despues del anterior).
   Hilo propio a prioridad baja; reintenta hasta encontrarlos. Claves: vel_normal, vel_sprint, vel_rapido, vel_andar (m/s).
   Incluido desde rda_mod.c (usa say y g_P). */
#define VEL_N 4
#define VEL_MAX 256
static const float VEL_FIRMA[VEL_N][3] = {{5.0f, 40, 50}, {7.5f, 20, 30}, {10.0f, 3.4f, 20}, {2.75f, 35, 62}};
static const char *VEL_CLAVE[VEL_N] = {"vel_normal", "vel_sprint", "vel_rapido", "vel_andar"};
static const char *VEL_DEF[VEL_N] = {"2.0", "5.0", "6.5", "1.3"};
/* {aceleracion min, max, frenada min, max} en m/s2 (0 = no tocar): con las del Na'vi (40-60) arranca y frena al instante y la
   animacion no tiene tiempo de transicion. Estan en +4, +8, +96 y +100 desde mySpeed. */
static const float VEL_SUAVE[VEL_N][4] = {{14, 18, 18, 22}, {12, 18, 14, 18}, {3.4f, 14, 8, 10}, {0, 0, 0, 0}};
static const int VEL_DESPL[4] = {1, 2, 24, 25};       /* en floats */
static float g_vel[VEL_N];
static struct { float *en; float antes, puesta; } g_vel_hecho[VEL_MAX];
static int g_vel_n, g_vel_on;
static HANDLE g_vel_th;
static volatile LONG g_vel_stop;

static int vel_sigue(const float *p, const float *fin, float v) {
    for (int i = 1; i <= 4 && p + i < fin; i++) if (p[i] == v) return i;
    return 0;
}

static int vel_barrer(void) {                       /* se lee con ReadProcessMemory: una pagina liberada no tira el juego */
    static float buf[(1 << 20) / 4];
    MEMORY_BASIC_INFORMATION m;
    int vistos = 0;
    for (BYTE *d = NULL; !g_vel_stop && VirtualQuery(d, &m, sizeof m); d = (BYTE *)m.BaseAddress + m.RegionSize) {
        if (m.State != MEM_COMMIT || (m.Protect != PAGE_READWRITE && m.Protect != PAGE_WRITECOPY) || m.Type == MEM_IMAGE) continue;
        for (SIZE_T off = 0; off < m.RegionSize && !g_vel_stop; off += sizeof buf) {
            BYTE *en = (BYTE *)m.BaseAddress + off; SIZE_T n = m.RegionSize - off, leido = 0;
            if (n > sizeof buf) n = sizeof buf;
            if (!ReadProcessMemory(GetCurrentProcess(), en, buf, n, &leido)) continue;
            const float *fin = buf + leido / 4;
            for (const float *p = buf; p < fin; p++)
                for (int k = 0; k < VEL_N; k++) {
                    int i;
                    if (*p != VEL_FIRMA[k][0] || !(i = vel_sigue(p, fin, VEL_FIRMA[k][1])) || !vel_sigue(p + i, fin, VEL_FIRMA[k][2])) continue;
                    float *real = (float *)en + (p - buf);
                    if (g_vel_n < VEL_MAX && WriteProcessMemory(GetCurrentProcess(), real, &g_vel[k], 4, NULL)) {
                        g_vel_hecho[g_vel_n].en = real; g_vel_hecho[g_vel_n].antes = VEL_FIRMA[k][0]; g_vel_hecho[g_vel_n].puesta = g_vel[k];
                        g_vel_n++; vistos |= 1 << k;
                        for (int j = 0; j < 4; j++) {
                            float *q = real + VEL_DESPL[j], v = VEL_SUAVE[k][j], antes = 0;
                            if (v > 0 && g_vel_n < VEL_MAX && ReadProcessMemory(GetCurrentProcess(), q, &antes, 4, NULL) && antes >= 1 && antes <= 70
                                && WriteProcessMemory(GetCurrentProcess(), q, &v, 4, NULL)) {
                                g_vel_hecho[g_vel_n].en = q; g_vel_hecho[g_vel_n].antes = antes; g_vel_hecho[g_vel_n].puesta = v; g_vel_n++;
                            }
                        }
                    }
                }
            if (!(off & 0xffffff)) Sleep(1);
        }
    }
    return vistos;
}

static DWORD WINAPI vel_hilo(LPVOID v) {
    (void)v;
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_LOWEST);
    for (int intento = 0; intento < 20 && !g_vel_stop; intento++) {
        for (int i = 0; i < 100 && !g_vel_stop; i++) Sleep(100);          /* 10 s entre intentos */
        if (!g_P) { intento--; continue; }
        if (vel_barrer() & 1) { say("velocidad: %d valores cambiados", g_vel_n); break; }
    }
    while (!g_vel_stop) {                                           /* el juego puede reescribirlos: se reponen */
        Sleep(500);
        for (int i = 0; i < g_vel_n; i++) {
            float *q = g_vel_hecho[i].en, ahora = 0;
            if (ReadProcessMemory(GetCurrentProcess(), q, &ahora, 4, NULL) && ahora == g_vel_hecho[i].antes) {
                WriteProcessMemory(GetCurrentProcess(), q, &g_vel_hecho[i].puesta, 4, NULL);
                say("velocidad: repuesto %.2f (el juego habia puesto %.2f)", g_vel_hecho[i].puesta, ahora);
            }
        }
    }
    return 0;
}

static void vel_load(const char *ini) {
    g_vel_on = GetPrivateProfileIntA("rda", "velocidad", 1, ini);
    for (int k = 0; k < VEL_N; k++) { char b[32]; GetPrivateProfileStringA("rda", VEL_CLAVE[k], VEL_DEF[k], b, sizeof b, ini); g_vel[k] = (float)atof(b); }
    g_vel_stop = 0;
    if (g_vel_on) g_vel_th = CreateThread(NULL, 0, vel_hilo, NULL, 0, NULL);
}

static void vel_fini(void) {
    if (g_vel_th) { InterlockedExchange(&g_vel_stop, 1); WaitForSingleObject(g_vel_th, 5000); CloseHandle(g_vel_th); g_vel_th = NULL; }
    for (int i = 0; i < g_vel_n; i++)
        if (readable(g_vel_hecho[i].en, 4) && *g_vel_hecho[i].en == g_vel_hecho[i].puesta) *g_vel_hecho[i].en = g_vel_hecho[i].antes;
    g_vel_n = 0;
}
