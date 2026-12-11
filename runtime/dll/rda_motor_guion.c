/* Guion sintetico del motor de pose (C puro): motor_guion(t, &entrada) para tools/motor_sim.c y [rda] motor_entrada=sintetico.
   0-2 quieto; 2-5 andar (v=2); 5-8 correr (5); 8-11 esprintar (8); 11-12 parar; 12-13.5 quieto; 13.5-14.5 girar; 14.5-16 quieto;
   16-18.5 apuntar quieto con pitch 0 -> +40 -> -40; 18.5-21 apuntar andando con angulo 0 -> 90 -> -90 -> 0; 21-22 quieto;
   22-23.2 salto parado (sube 22-22.5, cae despues); 23.2-25 quieto; 25-27 correr; 27-28.2 salto en marcha (sube 27-27.4); 28.2-30 correr; 30-31 parar. */
#define MOTOR_GUION_DUR 31.0f
static float mg_rampa(float t, float t0, float a, float b, float dur) { if (t <= t0) return a; if (t >= t0 + dur) return b; return a + (b - a) * (t - t0) / dur; }
static void motor_guion(float t, MotorEntrada *e) {
    float v = 0, ang = 0, pit = 0;
    memset(e, 0, sizeof *e); t = fmodf(t, MOTOR_GUION_DUR);
    if (t < 2) v = 0;
    else if (t < 5) v = mg_rampa(t, 2, 0, 2, 0.5f);
    else if (t < 8) v = mg_rampa(t, 5, 2, 5, 0.5f);
    else if (t < 11) v = mg_rampa(t, 8, 5, 8, 0.5f);
    else if (t < 12) v = mg_rampa(t, 11, 8, 0, 1.0f);
    else if (t < 13.5f) v = 0;
    else if (t < 14.5f) { e->giro = 1.5f; v = 0; }
    else if (t < 16) v = 0;
    else if (t < 18.5f) { e->apuntar = 1; pit = t < 17 ? mg_rampa(t, 16, 0, 40, 1.0f) : mg_rampa(t, 17, 40, -40, 1.0f); if (t >= 18) pit = -40 + 40 * (t - 18) / 0.5f; }
    else if (t < 21) { e->apuntar = 1; v = mg_rampa(t, 18.5f, 0, 2, 0.4f);
        ang = t < 19.5f ? mg_rampa(t, 18.5f, 0, 90, 1.0f) : (t < 20.5f ? mg_rampa(t, 19.5f, 90, -90, 1.0f) : mg_rampa(t, 20.5f, -90, 0, 0.5f)); }
    else if (t < 22) v = mg_rampa(t, 21, 2, 0, 0.5f);
    else if (t < 23.2f) { e->aire = 1; e->sube = t < 22.5f; }
    else if (t < 25) v = 0;
    else if (t < 27) v = mg_rampa(t, 25, 0, 5, 0.5f);
    else if (t < 28.2f) { v = 5; e->aire = 1; e->sube = t < 27.4f; }
    else if (t < 30) v = 5;
    else v = mg_rampa(t, 30, 5, 0, 0.8f);
    e->v = v; e->angulo = ang; e->pitch = pit;
}
