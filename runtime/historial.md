# Historial de parches de memoria

Una línea por cambio: fecha · evento. Lo escribe `kit rt` solo (añadir, cambiar, instalar).

- 2026-11-08 · AÑADIDO `ignorar_zona_segura` base+0x2831320 [probado] getter «el arma ignora zona segura»: fuerza `arma+0xd6=1`; permite apuntar y disparar dentro de zonas seguras (verificado en vivo con Frida).
- 2026-11-08 23:26 · DLL INSTALADA con ignorar_zona_segura=1
- 2026-11-09 00:02 · AÑADIDO `zona_segura_falso` base+0x1DAABD0 [sin probar] IsInSafeZone(entidad) devuelve siempre 0: los NPC dejan de contar como en zona segura (daño y reacción). Sin probar en NPC.
- 2026-11-09 00:02 · CAMBIADO `zona_segura_falso`: enabled=True
- 2026-11-09 00:02 · DLL INSTALADA con ignorar_zona_segura=1, zona_segura_falso=1
- 2026-11-09 16:53 · AÑADIDO `balas_reserva` base+0x27BEB1D [sin probar] Reserva de munición del arma en mano = 999 (conserva las comprobaciones de 'sin arma'). Lector: base+0x27beae0.
- 2026-11-09 16:53 · AÑADIDO `balas_cargador` base+0x27A8D4D [sin probar] Cargador del arma en mano = 30 (conserva las comprobaciones de 'sin arma'). Lector: base+0x27a8d10.
- 2026-11-09 16:53 · CAMBIADO `balas_reserva`: enabled=True
- 2026-11-09 16:53 · CAMBIADO `balas_cargador`: enabled=True
- 2026-11-09 16:57 · DLL INSTALADA con ignorar_zona_segura=1, zona_segura_falso=1, balas_reserva=1, balas_cargador=1
- 2026-11-09 17:03 · AÑADIDO `balas_contador` base+0x1D1601E [sin probar] Contador de munición del HUD (nodo GetAmmoCountForLocalPlayerFromAmmoCurrency, base+0x3f59bf0 -> base+0x1d15fe0, único llamador): cantidad = 999 por moneda de munición; conserva la comprobación de componente del jugador.
- 2026-11-09 17:03 · CAMBIADO `balas_contador`: enabled=True
- 2026-11-09 17:09 · AÑADIDO `balas_reserva_real` base+0x27BEC0C [sin probar] Reserva de munición = capacidad: quita el min(capacidad, cantidad en cartera) de la función base+0x27beb30 (reserva por moneda y tipo de munición; 29 llamadores, incl. la comprobación de disparar).
- 2026-11-09 17:09 · AÑADIDO `balas_cargador_real` base+0x27A8CE2 [sin probar] Cargador = 30: sustituye la lectura real en la función base+0x27a8ca0 (cargador por moneda y tipo; 42 llamadores). Conserva las comprobaciones de moneda/componente.
- 2026-11-09 17:09 · CAMBIADO `balas_reserva_real`: enabled=True
- 2026-11-09 17:09 · CAMBIADO `balas_cargador_real`: enabled=True
- 2026-11-09 17:09 · CAMBIADO `balas_reserva`: enabled=False
- 2026-11-09 17:09 · CAMBIADO `balas_reserva`: status=inutil
- 2026-11-09 17:09 · CAMBIADO `balas_cargador`: enabled=False
- 2026-11-09 17:09 · CAMBIADO `balas_cargador`: status=inutil
- 2026-11-09 17:09 · CAMBIADO `balas_contador`: enabled=False
- 2026-11-09 17:09 · CAMBIADO `balas_contador`: status=inutil
- 2026-11-09 17:10 · CAMBIADO `balas_reserva_real`: status=probado
- 2026-11-09 17:10 · CAMBIADO `balas_cargador_real`: status=probado
- 2026-11-09 17:18 · DLL INSTALADA con ignorar_zona_segura=1, zona_segura_falso=1, balas_reserva=0, balas_cargador=0, balas_contador=0, balas_reserva_real=1, balas_cargador_real=1
- 2026-11-09 23:21 · AÑADIDO `vida_cueva` base+0x7FFFFE [sin probar] Cueva del modo dios (40 B en relleno del exe): repite 'objetivo+0x514==2' y sale sin daño si la facción del objetivo (+0x488 -> +0x25) es la del jugador; si no, vuelve a base+0x9a5eb1. Sin gancho no hace nada.
- 2026-11-09 23:21 · AÑADIDO `vida_infinita` base+0x9A5EA4 [sin probar] Gancho en la función de daño base+0x9a5e60: salta a la cueva vida_cueva. El jugador y sus aliados (facción +0x25) no reciben daño.
- 2026-11-09 23:21 · CAMBIADO `vida_cueva`: enabled=True
- 2026-11-09 23:21 · CAMBIADO `vida_infinita`: enabled=True
- 2026-11-09 23:21 · DLL INSTALADA con ignorar_zona_segura=1, zona_segura_falso=1, balas_reserva=0, balas_cargador=0, balas_contador=0, balas_reserva_real=1, balas_cargador_real=1, vida_cueva=1, vida_infinita=1
- 2026-11-09 23:26 · CAMBIADO `vida_infinita`: enabled=False
- 2026-11-09 23:26 · CAMBIADO `vida_cueva`: enabled=False
- 2026-11-09 23:26 · CAMBIADO `vida_infinita`: status=inutil
- 2026-11-09 23:26 · CAMBIADO `vida_cueva`: status=inutil
- 2026-11-09 23:26 · DLL INSTALADA con ignorar_zona_segura=1, zona_segura_falso=1, balas_reserva=0, balas_cargador=0, balas_contador=0, balas_reserva_real=1, balas_cargador_real=1, vida_cueva=0, vida_infinita=0
