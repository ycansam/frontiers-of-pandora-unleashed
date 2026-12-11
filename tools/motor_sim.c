/* Simulador del nucleo del motor de pose: motor_sim <rda_motor_flujos.bin> <salida.bin> [arma 0-3] [dt_ms] [traza.rde]
   Con traza.rde (grabada con [rda] motor_grabar) la entrada y el dt salen de la traza en vez del guion; t = tiempo acumulado.
   Salida: u32 nh, u32 nfotogramas, nh nombres de 40 B; por fotograma: float t, v, fase, i32 estado, i32 flags(1 apuntar, 2 aire), float pitch, angulo, nh*4+3 floats de pose. */
#include <stdio.h>
#include <stdlib.h>
#include "../runtime/dll/rda_motor_core.c"
#include "../runtime/dll/rda_motor_guion.c"
/* mismo struct que MeMuestra en runtime/dll/rda_motor_entrada.c */
typedef struct { float t, v_raw, htg, rot, tang, aim[4]; unsigned banderas; float v, angulo, pitch; int amb, estado; float fase; } Muestra;
_Static_assert(sizeof(Muestra) == 64, "Muestra debe medir 64 B");
static Muestra *leer_traza(const char *ruta, int *n) {
    FILE *f = fopen(ruta, "rb"); unsigned char cab[8]; if (!f) { perror("traza"); return NULL; }
    if (fread(cab, 1, 8, f) != 8 || memcmp(cab, "RDE1", 4) || cab[4] != 1) { fprintf(stderr, "traza: cabecera incorrecta\n"); fclose(f); return NULL; }
    fseek(f, 0, SEEK_END); *n = (int)((ftell(f) - 8) / (long)sizeof(Muestra)); fseek(f, 8, SEEK_SET);
    Muestra *m = (Muestra *)malloc((size_t)(*n + 1) * sizeof *m);
    if (*n < 2 || fread(m, sizeof *m, (size_t)*n, f) != (size_t)*n) { fprintf(stderr, "traza: vacia o ilegible\n"); fclose(f); return NULL; }
    fclose(f); return m;
}
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "uso: motor_sim flujos.bin salida.bin [arma] [dt_ms]\n"); return 2; }
    FILE *f = fopen(argv[1], "rb"); if (!f) { perror("flujos"); return 2; }
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET); unsigned char *b = (unsigned char *)malloc((size_t)sz + 16); if (fread(b, 1, (size_t)sz, f) != (size_t)sz) return 2; fclose(f);
    if (argc > 3) motor_cfg.arma_pref = atoi(argv[3]);
    float dtms = argc > 4 ? (float)atof(argv[4]) : 16.6667f, dt = dtms * 0.001f;
    int r = motor_cargar(b, (unsigned long)sz); if (r) { fprintf(stderr, "motor_cargar: %d\n", r); return 3; }
    int ntr = 0; Muestra *tr = NULL; if (argc > 5) { tr = leer_traza(argv[5], &ntr); if (!tr) return 4; }
    int nh = motor_nhuesos(), nfr = tr ? ntr : (int)(MOTOR_GUION_DUR / dt); float t_ac = 0.0f; float *pose = (float *)malloc((size_t)(nh * 4 + 3) * 4);
    FILE *o = fopen(argv[2], "wb"); unsigned u = (unsigned)nh; fwrite(&u, 4, 1, o); u = (unsigned)nfr; fwrite(&u, 4, 1, o);
    for (int i = 0; i < nh; i++) { char nm[40]; memset(nm, 0, 40); strncpy(nm, motor_nombre_hueso(i), 39); fwrite(nm, 1, 40, o); }
    for (int k = 0; k < nfr; k++) {
        float t = (float)k * dt, paso = dt; MotorEntrada e;
        if (tr) {
            const Muestra *m = &tr[k]; float d = k ? m->t - tr[k - 1].t : 0.0f;
            paso = (d > 0.0f && d <= 0.5f) ? d : 1.0f / 60.0f;            /* recarga del modulo o pausa */
            t_ac += k ? paso : 0.0f; t = t_ac;
            memset(&e, 0, sizeof e); e.v = m->v; e.aire = m->amb & 1; e.sube = (m->amb >> 1) & 1; e.apuntar = (m->amb >> 2) & 1;
            e.pitch = m->pitch; e.angulo = m->angulo; e.giro = m->rot;
        } else motor_guion(t, &e);
        motor_paso(&e, paso, pose);
        float fase = motor_fase(); int est = motor_estado(), fl = (e.apuntar ? 1 : 0) | (e.aire ? 2 : 0) | (e.sube ? 4 : 0);
        fwrite(&t, 4, 1, o); fwrite(&e.v, 4, 1, o); fwrite(&fase, 4, 1, o); fwrite(&est, 4, 1, o); fwrite(&fl, 4, 1, o); fwrite(&e.pitch, 4, 1, o); fwrite(&e.angulo, 4, 1, o);
        fwrite(pose, 4, (size_t)(nh * 4 + 3), o);
    }
    fclose(o); printf("ok %d fotogramas, %d flujos\n", nfr, motor_nflujos()); return 0;
}
