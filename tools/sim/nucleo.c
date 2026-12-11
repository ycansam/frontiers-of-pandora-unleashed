/* Banco de pruebas del nucleo del motor para el simulador: nucleo <flujos.bin> <entradas.bin|-> <salida.bin> [arma 0-3]
   entradas: u32 n; n x {float v, aire, sube, apuntar, pitch, angulo, giro} a 60 Hz, o con un octavo float dt (s). "-" = guion de rda_motor_guion.c.
   salida: u32 nh, u32 n, nh nombres de 40 B, u32 nflujos + nombres de 48 B; por fotograma: i32 estado, i32 var, float t, t_idle, fase, fund,
   7 entradas, nh*4+3 de pose, float peso del fundido, i32 n de mezcla, 32 x {i32 flujo, float fotograma, float peso, i32 parte}. */
#include <stdio.h>
#include <stdlib.h>
#define MC_TRAZA
#ifndef MC_NUCLEO
#define MC_NUCLEO "../../runtime/dll/rda_motor_core.c"
#endif
#include MC_NUCLEO
#include "../../runtime/dll/rda_motor_guion.c"
#define DT (1.0f / 60.0f)
static unsigned char *leer(const char *ruta, long *sz) {
    FILE *f = fopen(ruta, "rb"); if (!f) { perror(ruta); exit(2); }
    fseek(f, 0, SEEK_END); *sz = ftell(f); fseek(f, 0, SEEK_SET);
    unsigned char *b = (unsigned char *)malloc((size_t)*sz + 16); if (fread(b, 1, (size_t)*sz, f) != (size_t)*sz) exit(2);
    fclose(f); return b;
}
int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "uso: nucleo flujos.bin entradas.bin|- salida.bin [arma]\n"); return 2; }
    long sz, se = 0; unsigned char *b = leer(argv[1], &sz), *ent = NULL; unsigned n = (unsigned)(MOTOR_GUION_DUR / DT);
    if (strcmp(argv[2], "-")) { ent = leer(argv[2], &se); memcpy(&n, ent, 4); }
    if (argc > 4) motor_cfg.arma_pref = atoi(argv[4]);
    { const char *ik = getenv("RDA_IK"); if (ik) { motor_cfg.ik_mano = strchr(ik, 'm') ? 1.0f : 0.0f; motor_cfg.ik_pies = strchr(ik, 'p') != 0; } }
    int r = motor_cargar(b, (unsigned long)sz); if (r) { fprintf(stderr, "motor_cargar: %d\n", r); return 3; }
    int nh = motor_nhuesos(); float *pose = (float *)malloc((size_t)(nh * 4 + 3) * 4);
    FILE *o = fopen(argv[3], "wb"); unsigned u = (unsigned)nh; fwrite(&u, 4, 1, o); fwrite(&n, 4, 1, o);
    for (int i = 0; i < nh; i++) { char nm[40]; memset(nm, 0, 40); strncpy(nm, motor_nombre_hueso(i), 39); fwrite(nm, 1, 40, o); }
    unsigned nf = (unsigned)motor_nflujos(); fwrite(&nf, 4, 1, o);
    for (unsigned i = 0; i < nf; i++) { char nm[48]; memset(nm, 0, 48); strncpy(nm, mc_fl[i].nombre, 47); fwrite(nm, 1, 48, o); }
    for (unsigned k = 0; k < n; k++) {
        MotorEntrada e; float x[7], dt = DT;
        if (ent) { size_t paso = se == 4 + (long)n * 36 ? 36 : (se == 4 + (long)n * 32 ? 32 : 28); memcpy(x, ent + 4 + (size_t)k * paso, 28); if (paso >= 32) memcpy(&dt, ent + 4 + (size_t)k * paso + 28, 4); memset(&e, 0, sizeof e); if (paso == 36) { float tc; memcpy(&tc, ent + 4 + (size_t)k * paso + 32, 4); e.teclas = (int)tc; } e.v = x[0]; e.aire = x[1] > 0.5f; e.sube = x[2] > 0.5f; e.apuntar = x[3] > 0.5f; e.pitch = x[4]; e.angulo = x[5]; e.giro = x[6]; }
        else { motor_guion((float)k * DT, &e); x[0] = e.v; x[1] = (float)e.aire; x[2] = (float)e.sube; x[3] = (float)e.apuntar; x[4] = e.pitch; x[5] = e.angulo; x[6] = e.giro; }
        motor_paso(&e, dt, pose);
        int est = MS.est, var = MS.var; float s[4] = {MS.t, MS.t_idle, MS.fase, MS.fund};
        fwrite(&est, 4, 1, o); fwrite(&var, 4, 1, o); fwrite(s, 4, 4, o); fwrite(x, 4, 7, o); fwrite(pose, 4, (size_t)(nh * 4 + 3), o);
        fwrite(&mc_tz_wp, 4, 1, o); fwrite(&mc_ntz, 4, 1, o); fwrite(mc_tz, sizeof mc_tz, 1, o);
    }
    fclose(o); return 0;
}
