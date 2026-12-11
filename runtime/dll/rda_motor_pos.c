/* Matriz del personaje + teclas -> MotorEntrada. C puro, comun a la DLL (rda_motor_entrada.c) y al simulador (tools/sim/nucleo.c). */
enum { MEK_W = 1, MEK_A = 2, MEK_S = 4, MEK_D = 8, MEK_SHIFT = 16, MEK_CTRL = 32, MEK_SPACE = 64, MEK_RMB = 128, MEK_LMB = 256, MEK_C = 512, MEK_ALT = 1024, MEK_ARMA = 2048 };      /* ARMA: F6, guarda o saca el arma */
static float me_lim(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static float me_vuelta(float a) { a = fmodf(a + 180.0f, 360.0f); if (a < 0) a += 360.0f; return a - 180.0f; }
/* Entrada por POSICION real (por defecto): matriz del personaje en g_P+0x40 (filas: 0 derecha, 1 arriba, 2 delante, 3 posicion).
   Velocidad = desplazamiento en ~0,1 s; angulo = direccion respecto a la mirada (D positivo); aire por velocidad vertical; apuntar = boton derecho. */
#define MP_N 64
static struct { double t[MP_N]; float p[MP_N][3]; int n, i; double reloj; float v, ang, yaw, giro, t_esp, t_quieto, vy, t_bache; int aire, tiene_yaw; float v_raw, ay, t_aire, t_suelo; } mp;
static int mp_paso(const float *m, unsigned k, float dt, MotorEntrada *in) {
    float nr = m[0] * m[0] + m[1] * m[1] + m[2] * m[2], nf = m[8] * m[8] + m[9] * m[9] + m[10] * m[10];
    if (!(nr > 0.9f && nr < 1.1f && nf > 0.9f && nf < 1.1f)) return 0;
    mp.reloj += dt;
    mp.i = (mp.i + 1) % MP_N; mp.t[mp.i] = mp.reloj; memcpy(mp.p[mp.i], m + 12, 12); if (mp.n < MP_N) mp.n++;
    int j = mp.i; for (int k = 1; k < mp.n; k++) { j = (mp.i - k + MP_N) % MP_N; if (mp.reloj - mp.t[j] >= 0.10) break; }
    float el = (float)(mp.reloj - mp.t[j]); float vx = 0, vy = 0, vz = 0;
    if (el > 0.03f) { vx = (m[12] - mp.p[j][0]) / el; vy = (m[13] - mp.p[j][1]) / el; vz = (m[14] - mp.p[j][2]) / el; }
    float vh = sqrtf(vx * vx + vz * vz);
    if (vh > 30.0f || fabsf(vy) > 60.0f) { mp.n = 0; vh = 0; vx = vz = vy = 0; }                     /* teletransporte */
    /* con una tecla de movimiento pulsada, un bache de velocidad (cambio de direccion, choque breve) no es una parada */
    if ((k & (MEK_W | MEK_A | MEK_S | MEK_D)) && vh < 0.6f && mp.v > 1.0f && mp.t_bache < 0.35f) { mp.t_bache += dt; vh = mp.v; vx = vz = 0.0f; } else if (vh >= 0.6f) mp.t_bache = 0.0f;
    float k1 = 1.0f - expf(-dt / 0.05f);
    float vy_ant = mp.vy;
    mp.v += (vh - mp.v) * (1.0f - expf(-dt / 0.12f)); mp.vy += (vy - mp.vy) * k1;
    if (dt > 1e-4f) mp.ay += ((mp.vy - vy_ant) / dt - mp.ay) * (1.0f - expf(-dt / 0.08f));        /* aceleracion vertical: en el aire manda la gravedad */
    float cuerpo = (float)(short)(k >> 16);   /* bits 16-31: grados que el cuerpo dibujado va girado respecto a la matriz (FOP lo orienta al moverse) */
    if (vh > 0.4f && (vx != 0.0f || vz != 0.0f)) {
        float lx = vx * m[0] + vz * m[2], lz = vx * m[8] + vz * m[10];
        float obj = me_vuelta(atan2f(lx, lz) * 57.2957795f - cuerpo);
        if (fabsf(cuerpo) > 20.0f && fabsf(obj) < 50.0f) mp.ang = obj;          /* ya mira hacia donde va: sin pasar por los pasos laterales */
        else mp.ang = me_vuelta(mp.ang + me_lim(me_vuelta(obj - mp.ang), -360.0f * dt, 360.0f * dt));
    } else if (mp.v < 0.3f) mp.ang = 0.0f;
    if (k & MEK_SPACE) mp.t_esp = 0.25f; else if (mp.t_esp > 0) mp.t_esp -= dt;
    if (!mp.aire) { if ((mp.t_esp > 0 && mp.vy > 0.8f) || (mp.vy < -4.5f && mp.ay < -5.0f)) { mp.aire = 1; mp.t_quieto = mp.t_aire = mp.t_suelo = 0; } }
    else {   /* suelo: quieto en vertical, o (ya en vuelo un rato) sin caer como en el aire; correr cuesta abajo es suelo */
        mp.t_aire += dt;
        mp.t_quieto = fabsf(mp.vy) < 0.6f ? mp.t_quieto + dt : 0.0f;
        mp.t_suelo = mp.t_aire > 0.3f && mp.ay > -5.0f && mp.vy > -4.0f ? mp.t_suelo + dt : 0.0f;
        if (mp.t_quieto > 0.12f || mp.t_suelo > 0.12f) mp.aire = 0;
    }
    float yaw = atan2f(m[8], m[10]);
    float dy = mp.tiene_yaw && dt > 1e-4f ? yaw - mp.yaw : 0.0f; while (dy > 3.14159265f) dy -= 6.2831853f; while (dy < -3.14159265f) dy += 6.2831853f;
    mp.yaw = yaw; mp.tiene_yaw = 1; mp.giro += ((dt > 1e-4f ? dy / dt : 0.0f) - mp.giro) * k1;
    in->v = mp.v < 0.15f ? 0.0f : mp.v; in->angulo = mp.ang; in->aire = mp.aire; in->sube = mp.vy > 0.0f;
    in->apuntar = (k & MEK_RMB) != 0; in->giro = mp.giro; in->pitch = 0.0f;
    {   /* movimiento real desde la lectura anterior (IK de pies): punto fijo del mundo al marco nuevo del personaje */
        static float ant[16]; static int hay;
        float dx = ant[12] - m[12], dz = ant[14] - m[14];
        if (hay && dx * dx + dz * dz < 1.0f) {
            in->mov[0] = ant[0] * m[0] + ant[2] * m[2]; in->mov[1] = ant[8] * m[0] + ant[10] * m[2];
            in->mov[2] = ant[0] * m[8] + ant[2] * m[10]; in->mov[3] = ant[8] * m[8] + ant[10] * m[10];
            float tx = dx * m[0] + dz * m[2], tz = dx * m[8] + dz * m[10], c = cosf(cuerpo * 0.01745329f), s = sinf(cuerpo * 0.01745329f);
            in->mov[4] = tx * c - tz * s; in->mov[5] = tx * s + tz * c; in->mov_ok = 1;
        }
        memcpy(ant, m, sizeof ant); hay = 1;
    }
    in->teclas = (k & (MEK_W | MEK_A | MEK_S | MEK_D)) ? 1 : 2;
    {   /* como en Avatar: The Game se empieza sin arma; apuntar o disparar la saca y a los 8 s sin usarla se guarda; F6 alterna */
        static int sin = 1, ant; static float t_uso; int f6 = (k & MEK_ARMA) != 0;
        if (f6 && !ant) { sin = !sin; t_uso = 0.0f; }
        ant = f6; if (fabsf(cuerpo) > 100.0f) sin = 1;          /* FOP solo gira el cuerpo con el arma guardada */
        if (k & (MEK_RMB | MEK_LMB)) { sin = 0; t_uso = 8.0f; }
        else if (!sin && t_uso > 0.0f && (t_uso -= dt) <= 0.0f) sin = 1;
        in->sin_arma = sin;
    }
    {   /* Ctrl o C alternan agachado; esprintar o saltar levanta */
        static int ag, ant; int c = (k & (MEK_CTRL | MEK_C)) != 0;
        if (c && !ant) ag = !ag;
        ant = c; if (k & (MEK_SHIFT | MEK_SPACE)) ag = 0;
        in->agachado = ag;
    }
    mp.v_raw = vh;
    return 1;
}
