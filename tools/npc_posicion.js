// Solo lectura. Con los objetos hallados por npc_clases.js busca el campo de posicion: tres floats que en
// casi todos los personajes caen a menos de 80 m entre si, lejos del origen y distintos entre ellos.
'use strict';
const WORK = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/';
const datos = JSON.parse(File.readAllText(WORK + 'npc_clases.json')).porClase;
const VENTANA = 0x1800;

function leer(p) { try { return new Float32Array(ptr(p).readByteArray(VENTANA)); } catch (e) { return null; } }
function u32(p, o) { try { return ptr(p).add(o).readU32(); } catch (e) { return null; } }
function mediana(v) { const s = v.slice().sort((a, b) => a - b); return s[s.length >> 1]; }

function candidatos(lista, fotos) {
  const res = [];
  for (let i = 0; i + 2 < VENTANA / 4; i++) {
    const pts = [];
    for (let k = 0; k < lista.length; k++) {
      const f = fotos[k];
      if (!f) continue;
      const v = [f[i], f[i + 1], f[i + 2]];
      if (v.every(n => Number.isFinite(n) && Math.abs(n) < 1e5) && Math.hypot(v[0], v[1], v[2]) > 50) pts.push(v);
    }
    if (pts.length < lista.length * 0.8) continue;
    const c = [0, 1, 2].map(j => mediana(pts.map(p => p[j])));
    const cerca = pts.filter(p => Math.hypot(p[0] - c[0], p[1] - c[1], p[2] - c[2]) < 80);
    if (cerca.length < lista.length * 0.75) continue;
    const distintos = new Set(cerca.map(p => p.map(n => n.toFixed(1)).join())).size;
    if (distintos < cerca.length * 0.6) continue;
    res.push({ o: '0x' + (i * 4).toString(16), cerca: cerca.length, distintos, centro: c.map(n => +n.toFixed(1)) });
  }
  return res.slice(0, 40);
}

const salida = {};
for (const clase of Object.keys(datos)) {
  const lista = datos[clase];
  const antes = lista.map(leer);
  salida[clase] = { objetos: lista.length, tipos: {}, candidatos: candidatos(lista, antes), antes };
  for (const p of lista) { const t = u32(p, 0x514); salida[clase].tipos[t] = (salida[clase].tipos[t] || 0) + 1; }
}
setTimeout(() => {
  for (const clase of Object.keys(datos)) {
    const s = salida[clase], lista = datos[clase], ahora = lista.map(leer);
    for (const c of s.candidatos) {
      const i = parseInt(c.o, 16) / 4;
      c.se_mueven = lista.filter((p, k) => s.antes[k] && ahora[k] && Math.hypot(ahora[k][i] - s.antes[k][i], ahora[k][i + 1] - s.antes[k][i + 1], ahora[k][i + 2] - s.antes[k][i + 2]) > 0.2).length;
    }
    delete s.antes;
  }
  const f = new File(WORK + 'npc_posicion.json', 'w'); f.write(JSON.stringify(salida, null, 1)); f.close();
  send('listo');
}, 4000);
