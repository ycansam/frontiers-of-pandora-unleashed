/* contrato entre la base (afopkit.c) y rda_mod.dll */
typedef void (*RdaSay)(const char *fmt, ...);
typedef struct { void *P; int es_rda, phase; unsigned long long deadline, auto_at; } RdaEstado;
typedef void (*RdaInit)(RdaSay, unsigned char *, const char *, const RdaEstado *);
typedef void (*RdaTick)(void *, int, int);
typedef void (*RdaFini)(RdaEstado *);
