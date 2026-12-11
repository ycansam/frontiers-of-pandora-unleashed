/* Control de animaciones del soldado ([rda] piloto=1, por defecto): escribe segun las teclas las variables del animsys que
   en un NPC pone la IA. La tabla se capta con un desvio del enlazador. Incluido desde rda_mod.c tras rda_gancho.c.
   Variables (A=[tb+0x98], 0x20 B): 5 MovementSpeed (la pone el juego), 6 NPCState, 8 NPC Position, 9/22/30/48 arranque y
   parada, 15 CanStrafe, 18 StrafeAngle, 23 IsAiming, 35/40 distancias, 44/59/81 ordenes, 0/4 direcciones. */
#define ENLAZA_RVA 0x3e2b5f0u
#define PIL_PROLOGO 17
/* mov [rsp+10h],rbx / push rbp,rsi,rdi,r14,r15 / lea rbp,[rsp-37h] : sin direcciones relativas a rip */
static const BYTE ENLAZA_ORIG[PIL_PROLOGO] = {0x48,0x89,0x5c,0x24,0x10,0x55,0x56,0x57,0x41,0x56,0x41,0x57,0x48,0x8d,0x6c,0x24,0xc9};
void *g_pil_trampolin;
static BYTE *volatile g_pil_tb;
static int g_pil_on, g_pil_puesto;
static struct {
    float desv, ang_mem, vmax, ang_arranque;
    int est_mem, lado, agachado, c_antes, andaba;
    ULONGLONG hasta, arranque, parada, t, log;
    struct { ULONGLONG t; float x, z; } hist[64];
    int n;
} g_pil;

__attribute__((used)) void pil_ver(BYTE *th, BYTE *tb) {          /* desde el hilo del juego: solo anota la tabla del soldado */
    if (th && tb && *(int *)(th + 0x2f0) == 5 && *(int *)(th + 0x330) == 9) g_pil_tb = tb;
}
__asm__(".text\n.globl pil_stub\npil_stub:\n"
    "\tpushq %rcx\n\tpushq %rdx\n\tpushq %r8\n\tpushq %r9\n\tsubq $104,%rsp\n"
    "\tmovups %xmm0,32(%rsp)\n\tmovups %xmm1,48(%rsp)\n\tmovups %xmm2,64(%rsp)\n\tmovups %xmm3,80(%rsp)\n"
    "\tcall pil_ver\n"
    "\tmovups 32(%rsp),%xmm0\n\tmovups 48(%rsp),%xmm1\n\tmovups 64(%rsp),%xmm2\n\tmovups 80(%rsp),%xmm3\n"
    "\taddq $104,%rsp\n\tpopq %r9\n\tpopq %r8\n\tpopq %rdx\n\tpopq %rcx\n"
    "\tjmp *g_pil_trampolin(%rip)\n");
extern void pil_stub(void);

static void pil_enganchar(void) {
    static ULONGLONG at;
    if (g_pil_puesto || GetTickCount64() < at) return;
    at = GetTickCount64() + 500;
    BYTE *fn = g_base + ENLAZA_RVA;
    if (!readable(fn, 32) || memcmp(fn, ENLAZA_ORIG, PIL_PROLOGO)) return;
    BYTE *t = gancho_trampolin();
    if (!t) return;
    memcpy(t, ENLAZA_ORIG, PIL_PROLOGO); gancho_salto(t + PIL_PROLOGO, fn + PIL_PROLOGO);
    g_pil_trampolin = t;
    BYTE nuevo[16]; memcpy(nuevo, fn, 16); gancho_salto(nuevo, (const void *)pil_stub);
    if (gancho_escribir(fn, nuevo)) { g_pil_puesto = 1; say("piloto: enlazador enganchado"); }
}

static int pil_tecla(int vk) { return (GetAsyncKeyState(vk) & 0x8000) != 0; }
static int pil_delante(void) { DWORD pid = 0; GetWindowThreadProcessId(GetForegroundWindow(), &pid); return pid == GetCurrentProcessId(); }

/* angulo entre hacia donde mira el cuerpo y hacia donde se desplaza (0,2 s de historial de posicion) */
static float pil_desvio(const BYTE *P, ULONGLONG ahora) {
    const float *m = (const float *)(P + 0x40);
    if (!readable(m, 64)) return 0;
    float x = m[12], z = m[14];
    int n = 0;
    for (int i = 0; i < g_pil.n; i++) if (ahora - g_pil.hist[i].t <= 200) g_pil.hist[n++] = g_pil.hist[i];
    if (n == 64) { memmove(g_pil.hist, g_pil.hist + 1, 63 * sizeof g_pil.hist[0]); n = 63; }
    g_pil.hist[n].t = ahora; g_pil.hist[n].x = x; g_pil.hist[n].z = z; g_pil.n = n + 1;
    float dx = x - g_pil.hist[0].x, dz = z - g_pil.hist[0].z;
    if (dx * dx + dz * dz >= 0.04f) g_pil.desv = roundf(atan2f(dx * m[0] + dz * m[2], dx * m[8] + dz * m[10]) * 57.2957795f);
    return g_pil.desv;
}

static BYTE *pil_tabla(void) {
    BYTE *tb = g_pil_tb;
    if (!tb || !readable(tb + 0x98, 8)) return NULL;
    BYTE *A = *(BYTE **)(tb + 0x98);
    if (!A || !readable(A, 82 * 0x20)) return NULL;
    if ((*(WORD *)(A + 6 * 0x20 + 0x1e) & 0xfff) != 2 || (*(WORD *)(A + 18 * 0x20 + 0x1e) & 0xfff) != 3) return NULL;
    return A;
}

static void rda_piloto_tick(void) {
    if (!g_pil_on) return;
    pil_enganchar();
    BYTE *P = (BYTE *)g_P, *A = pil_tabla();
    if (!A || !P || !readable(P + 0x200, 4) || *(int *)(P + 0x200) != 6) return;
#define CEL(i) (A + (size_t)(i) * 0x20)
    ULONGLONG ahora = GetTickCount64();
    int activo = pil_delante();
    int w = activo && pil_tecla('W'), a = activo && pil_tecla('A'), s = activo && pil_tecla('S'), d = activo && pil_tecla('D');
    int x = d - a, y = w - s, apunta = activo && pil_tecla(VK_RBUTTON), c = activo && pil_tecla('C');
    float ang_teclas = (x || y) ? roundf(atan2f((float)x, (float)y) * 57.2957795f) : 0, spd = *(float *)CEL(5), ang = 0, dv = 0;
    int mov = spd > 0.2f, est, st = 0;
    if (c && !g_pil.c_antes) g_pil.agachado ^= 1;
    g_pil.c_antes = c;
    if (!apunta) est = spd >= 4 ? 2 : 0;
    else if (!mov) est = 2;
    else if (ang_teclas == 0) est = 1;
    else { est = 2; st = 1; ang = ang_teclas; }
    if (mov) dv = pil_desvio(P, ahora); else { g_pil.n = 0; g_pil.desv = 0; }
    g_pil.lado = mov && !apunta && fabsf(dv) > (g_pil.lado ? 12 : 22);   /* diagonal: las piernas van aparte del cuerpo */
    if (g_pil.lado) { est = 2; st = 1; ang = dv; }
    float dt = (ahora - g_pil.t) / 1000.0f; g_pil.t = ahora; if (dt > 0.05f) dt = 0.05f;
    if (est >= g_pil.est_mem || apunta) { g_pil.est_mem = est; g_pil.hasta = ahora + 700; }   /* subir al instante */
    else if (!mov && ahora > g_pil.hasta) g_pil.est_mem = est;                              /* bajar parado, tras 0,7 s */
    est = g_pil.est_mem;
    float giro = fmodf(ang - g_pil.ang_mem + 540, 360) - 180, paso = 420 * dt;              /* por el camino corto */
    g_pil.ang_mem = fmodf(g_pil.ang_mem + fmaxf(-paso, fminf(paso, giro)) + 540, 360) - 180;
    ang = g_pil.ang_mem;
    *(int *)CEL(6) = est; *(int *)CEL(8) = !mov && g_pil.agachado; *CEL(15) = (BYTE)st; *(float *)CEL(18) = -ang; *CEL(23) = (BYTE)apunta;
    int anda = w || a || s || d;                                                             /* arranque y parada como los NPC */
    if (anda && !g_pil.andaba) { g_pil.arranque = ahora + 900; g_pil.parada = 0; g_pil.ang_arranque = ang_teclas; g_pil.vmax = 3.8f; }
    if (!anda && g_pil.andaba) { g_pil.parada = ahora + 900; g_pil.arranque = 0; }
    g_pil.andaba = anda;
    if (anda && spd > 1) g_pil.vmax = fminf(spd, 5.7f);
    int ea = ahora < g_pil.arranque && !apunta, ep = ahora < g_pil.parada && !apunta && g_pil.vmax > 2;
    *(float *)CEL(9) = ea ? -g_pil.ang_arranque : 0; *(float *)CEL(22) = ea ? 3.8f : 0;
    *(float *)CEL(30) = ep ? g_pil.vmax : 0; *(float *)CEL(48) = ep ? 2.8f : 0;
    *(int *)CEL(44) = -1; *(int *)CEL(59) = -1; *(int *)CEL(81) = -1;
    *(float *)CEL(35) = 0; *(float *)CEL(40) = 5.3f;
    if (!apunta && !mov) for (int i = 0; i <= 4; i += 4) { float *v = (float *)CEL(i); v[0] = 0; v[1] = 0; v[2] = 1; }
    if (ahora >= g_pil.log) { g_pil.log = ahora + 5000; say("piloto: v=%.2f estado=%d lateral=%d angulo=%.0f", spd, est, st, ang); }
#undef CEL
}

static void rda_piloto_load(const char *ini) { g_pil_on = GetPrivateProfileIntA("rda", "piloto", 1, ini); g_pil.t = GetTickCount64(); }

static void rda_piloto_fini(void) {
    if (!g_pil_puesto) return;
    BYTE *fn = g_base + ENLAZA_RVA, orig[16];
    memcpy(orig, ENLAZA_ORIG, 16);
    gancho_escribir(fn, orig);
    Sleep(50);                                       /* que salgan del stub antes de soltar la DLL */
    g_pil_puesto = 0;
}
