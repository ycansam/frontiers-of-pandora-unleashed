// Solo lectura. Elige los personajes que se mueven y graba 8 s de su objeto y de los objetos a los que
// apunta, para correlacionar campos con la velocidad (analisis en tools/npc_velocidad.py).
'use strict';
const WORK = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/';
const OBJ = 0x2000, HIJO = 0x400, PUNTEROS = 0x800, PASO = 100, MUESTRAS = 80;
const base = Process.getModuleByName('afop.exe').base;
const CLASES = [0x6193a80, 0x5975c38];

function bytes(p, n) { try { return p.readByteArray(n); } catch (e) { return null; } }
function pos(p) { try { return [p.add(0x70).readFloat(), p.add(0x74).readFloat(), p.add(0x78).readFloat()]; } catch (e) { return null; } }

// Un solo hook, en la ranura 43 de 0x5c48200 (la llaman las dos clases), mantiene la lista de personajes al dia.
const vistos = new Map();
const gancho = Interceptor.attach(base.add(0x5c48200 + 43 * 8).readPointer(), { onEnter(a) {
  const k = a[0].toString();
  if (vistos.has(k)) return;
  try {
    const vt = a[0].readPointer().sub(base).toUInt32();
    if (CLASES.includes(vt) && a[0].add(0x514).readU32() === 1) vistos.set(k, { c: '0x' + vt.toString(16), p: ptr(k), antes: null, seguidas: 0 });
  } catch (e) { /* no es un personaje */ }
} });

const desde = Date.now();
const espera = setInterval(() => {
  const andando = [];
  for (const [k, t] of vistos) {
    const b = pos(t.p);
    if (!b) { vistos.delete(k); continue; }
    const d = t.antes ? Math.hypot(b[0] - t.antes[0], b[2] - t.antes[2]) : 0;
    t.seguidas = (d > 0.8 && d < 4) ? t.seguidas + 1 : 0;        // ritmo de andar o trotar, sin saltos
    t.antes = b;
    if (t.seguidas >= 4) andando.push({ c: t.c, p: t.p, d });
  }
  const f = new File(WORK + 'npc_espera.txt', 'w');
  f.write('personajes ' + vistos.size + ', andando ' + andando.length + '\n'); f.close();
  if (!andando.length && Date.now() - desde < 30 * 60 * 1000) return;
  clearInterval(espera);
  gancho.detach();
  grabar(andando);
}, 1000);

function grabar(movidos) {
  movidos.sort((x, y) => y.d - x.d);
  const sel = movidos.slice(0, 8);
  const bloques = [];
  for (const m of sel) {
    bloques.push({ de: m.p, c: m.c, ruta: 'obj', p: m.p, n: OBJ });
    const vistos = new Set();
    for (let o = 0; o < PUNTEROS; o += 8) {
      try {
        const q = m.p.add(o).readPointer();
        if (vistos.has(q.toString()) || q.compare(ptr('0x10000')) < 0 || !bytes(q, HIJO)) continue;
        vistos.add(q.toString());
        bloques.push({ de: m.p, c: m.c, ruta: 'obj+0x' + o.toString(16), p: q, n: HIJO });
      } catch (e) { /* no es puntero */ }
    }
  }
  const salida = new File(WORK + 'npc_graba.bin', 'wb');
  const tiempos = [];
  let n = 0;
  const reloj = setInterval(() => {
    tiempos.push(Date.now());
    for (const b of bloques) salida.write(bytes(b.p, b.n) || new ArrayBuffer(b.n));
    if (++n < MUESTRAS) return;
    clearInterval(reloj);
    salida.close();
    const f = new File(WORK + 'npc_graba.json', 'w');
    f.write(JSON.stringify({ tiempos, bloques: bloques.map(b => ({ de: b.de.toString(), c: b.c, ruta: b.ruta, n: b.n })) }));
    f.close();
    send('grabado ' + sel.length + ' personajes, ' + bloques.length + ' bloques');
  }, PASO);
}
