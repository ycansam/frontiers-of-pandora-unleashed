// En vivo: pone al jugador en la faccion RDA en cuanto un soldado RDA le es hostil (equivale al mod
// player_as_rda). Sigue vigilando: tras morir o cambiar de zona lo vuelve a aplicar. Al descargar, restaura.
'use strict';
const base = Process.getModuleByName('afop.exe').base;
const ES_HOSTIL = base.add(0x1dabab0);              // (agente a, agente b) -> al
const SALIDA = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/rda_bando.json';
const cambiados = new Map();                        // objeto del jugador -> { original, clase }
const nombres = new Map();
let veces = 0;
const vistos = {};                                  // pares de facciones con el jugador, para diagnostico

function nombre(f) {                                // nombre de la faccion (+0x10), cacheado
  const k = f.toString();
  if (!nombres.has(k)) { try { nombres.set(k, f.add(0x10).readCString()); } catch (e) { nombres.set(k, ''); } }
  return nombres.get(k);
}
function datos(p) {
  try {
    return { p, tipo: p.add(0x514).readU32(), clase: p.readPointer().sub(base).toString(), faccion: p.add(0x488).readPointer() };
  } catch (e) { return null; }
}

// La funcion se llama miles de veces por segundo: el gancho solo vive 2 s cada 30 s (o hasta el primer cambio).
let gancho = null;
function soltar() { if (gancho) { gancho.detach(); gancho = null; } }
function enganchar() {
  if (gancho) return;
  gancho = Interceptor.attach(ES_HOSTIL, { onEnter: mirar });
}
const mirar = function (a) {
    const x = datos(a[0]), y = datos(a[1]);
    if (!x || !y) return;
    const yo = x.tipo === 2 ? x : (y.tipo === 2 ? y : null);
    if (!yo) return;
    const otro = yo === x ? y : x;
    const par = nombre(yo.faccion) + ' / ' + nombre(otro.faccion);
    vistos[par] = (vistos[par] || 0) + 1;
    if (otro.tipo !== 1 || otro.clase !== yo.clase) return;
    if (nombre(otro.faccion) !== 'RDA' || nombre(yo.faccion) !== 'Player') return;
    const k = yo.p.toString();
    if (!cambiados.has(k)) cambiados.set(k, { p: ptr(k), original: yo.faccion, clase: yo.clase });
    yo.p.add(0x488).writePointer(otro.faccion);
    veces++;
    setTimeout(soltar, 2000);                         // margen para el otro objeto del jugador (cliente y servidor)
};
function ronda() { enganchar(); setTimeout(() => { if (veces > 0) soltar(); }, 2000); }
ronda();
setInterval(ronda, 30000);                            // tras morir o cambiar de zona se vuelve a aplicar

setInterval(() => {
  const f = new File(SALIDA, 'w');
  f.write(JSON.stringify({ veces, vistos, objetos: Array.from(cambiados, ([p, c]) => ({ p, clase: c.clase })) })); f.close();
}, 3000);

function restaurar() {
  for (const c of cambiados.values()) {
    try { c.p.add(0x488).writePointer(c.original); } catch (e) { /* objeto liberado */ }
  }
  cambiados.clear();
}

rpc.exports = { dispose: restaurar };
