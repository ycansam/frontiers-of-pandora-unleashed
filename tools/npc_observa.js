// Solo lectura. Recoge agentes durante unos segundos (hook de IsHostile, que se retira) y busca en cada
// uno que campos de 3 floats cambian entre dos muestras: candidatos a posicion.
'use strict';
const base = Process.getModuleByName('afop.exe').base;
const IS_HOSTILE = base.add(0x1daba90);
const VENTANA = 0x800;
const agentes = new Map();
let llamadas = 0;
const muestras = [];

function tipo(p) {
  try { const t = p.add(0x514).readU32(); return (t === 1 || t === 2) ? t : 0; } catch (e) { return 0; }
}
function anotar(p) {
  const k = p.toString();
  if (!agentes.has(k) && agentes.size < 128 && tipo(p)) agentes.set(k, p);
}
const gancho = Interceptor.attach(IS_HOSTILE, { onEnter(a) {
  llamadas++;
  if (muestras.length < 6) {
    const f = [a[0], a[1]].map(p => { try { return [p.toString(), p.add(0x514).readU32()]; } catch (e) { return [p.toString(), null]; } });
    muestras.push(f);
  }
  anotar(a[0]); anotar(a[1]);
} });

function foto() {
  const f = new Map();
  for (const [k, p] of agentes) {
    try { f.set(k, new Float32Array(p.readByteArray(VENTANA))); } catch (e) { /* liberado */ }
  }
  return f;
}
function movidos(a, b) {
  const cuenta = {}, ejemplos = {};
  for (const [k, x] of a) {
    const y = b.get(k);
    if (!y) continue;
    for (let i = 0; i + 2 < x.length; i++) {
      const v = [x[i], x[i + 1], x[i + 2]], w = [y[i], y[i + 1], y[i + 2]];
      if (!v.concat(w).every(n => Number.isFinite(n) && Math.abs(n) < 1e5)) continue;
      const d = Math.hypot(w[0] - v[0], w[1] - v[1], w[2] - v[2]);
      // una posicion de mundo esta lejos del origen y se mueve a ritmo de persona
      if (d < 0.05 || d > 25 || Math.hypot(v[0], v[1], v[2]) < 20) continue;
      const o = '0x' + (i * 4).toString(16);
      cuenta[o] = (cuenta[o] || 0) + 1;
      if (!ejemplos[o]) ejemplos[o] = { agente: k, antes: v.map(n => +n.toFixed(2)), despues: w.map(n => +n.toFixed(2)) };
    }
  }
  return Object.keys(cuenta).sort((p, q) => cuenta[q] - cuenta[p]).slice(0, 8)
    .map(o => ({ desplazamiento: o, agentes: cuenta[o], ejemplo: ejemplos[o] }));
}

// Espera hasta ver al menos 3 NPC (o 20 minutos); luego recoge 5 s mas, retira el hook y mide.
const SALIDA = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/npc_observa.json';
function informar() {
  gancho.detach();
  const antes = foto();
  setTimeout(() => {
    const r = { llamadas, agentes: agentes.size, jugadores: [], npc: [], candidatos: movidos(antes, foto()) };
    for (const [k, p] of agentes) {
      if (tipo(p) === 2) { r.jugadores.push(k); continue; }
      let faccion = null, vtabla = null;
      try { faccion = p.add(0x488).readPointer().toString(); vtabla = p.readPointer().sub(base).toString(); } catch (e) { }
      r.npc.push({ p: k, faccion, vtabla });
    }
    const f = new File(SALIDA, 'w'); f.write(JSON.stringify(r, null, 1)); f.close();
    send(r);
  }, 2000);
}
const desde = Date.now();
const espera = setInterval(() => {
  const npc = Array.from(agentes.values()).filter(p => tipo(p) === 1).length;
  if (npc < 3 && Date.now() - desde < 20 * 60 * 1000) return;
  clearInterval(espera);
  setTimeout(informar, 5000);
}, 1000);
