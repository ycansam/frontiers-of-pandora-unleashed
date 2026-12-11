/* El motor completo de la DLL como proceso: nucleo_vivo <flujos.bin> [arma]
   stdin, por fotograma: float m[16] (matriz del personaje), u32 teclas (MEK_*), float dt.   (lee la entrada con el mismo codigo que la partida)
   stdout, al empezar: u32 nh + nh nombres de 40 B; por fotograma: i32 estado, float v, float angulo, nh*4+3 floats de pose. */
#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <io.h>
#include "../../runtime/dll/rda_motor_core.c"
#include "../../runtime/dll/rda_motor_pos.c"
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    _setmode(_fileno(stdin), _O_BINARY); _setmode(_fileno(stdout), _O_BINARY);
    FILE *f = fopen(argv[1], "rb"); if (!f) return 2;
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
    unsigned char *b = (unsigned char *)malloc((size_t)sz + 16); if (fread(b, 1, (size_t)sz, f) != (size_t)sz) return 2;
    fclose(f);
    if (argc > 2) motor_cfg.arma_pref = atoi(argv[2]);
    if (motor_cargar(b, (unsigned long)sz)) return 3;
    unsigned nh = (unsigned)motor_nhuesos(); float *pose = (float *)malloc((size_t)(nh * 4 + 3) * 4);
    fwrite(&nh, 4, 1, stdout);
    for (unsigned i = 0; i < nh; i++) { char nm[40]; memset(nm, 0, 40); strncpy(nm, motor_nombre_hueso((int)i), 39); fwrite(nm, 1, 40, stdout); }
    fflush(stdout);
    struct { float m[16]; unsigned teclas; float dt; } r;
    while (fread(&r, sizeof r, 1, stdin) == 1) {
        MotorEntrada in; memset(&in, 0, sizeof in);
        mp_paso(r.m, r.teclas, r.dt, &in);
        motor_paso(&in, r.dt, pose);
        int est = motor_estado();
        fwrite(&est, 4, 1, stdout); fwrite(&in.v, 4, 1, stdout); fwrite(&in.angulo, 4, 1, stdout); fwrite(pose, 4, (size_t)nh * 4 + 3, stdout);
        fflush(stdout);
    }
    return 0;
}
