// Solo lectura. Engancha por tandas las funciones virtuales de las clases hermanas del jugador y apunta
// los objetos (this) que las llaman, por tabla virtual. Cada tanda se retira antes de la siguiente.
'use strict';
const modulo = Process.getModuleByName('afop.exe');
const base = modulo.base, fin = base.add(modulo.size);
const SALIDA = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/npc_clases.json';
const CLASES = [0x6193a80, 0x5c48200, 0x5975c38];
const TANDA = 6, DURA = 1500;

function dentro(p) { return p.compare(base) > 0 && p.compare(fin) < 0; }
function enganchable(f) {
  try {
    const b = new Uint8Array(f.readByteArray(16));
    return !b.some((x, i) => i < 14 && (x === 0xc3 || x === 0xcc)) && b[0] !== 0xe9;
  } catch (e) { return false; }
}
const funciones = new Map();
for (const vt of CLASES) {
  for (let n = 1; n < 64; n++) {
    try {
      const f = base.add(vt).add(n * 8).readPointer();
      if (dentro(f) && !funciones.has(f.toString()) && enganchable(f)) funciones.set(f.toString(), { f, vt, n });
    } catch (e) { /* fin de tabla */ }
  }
}
const cola = Array.from(funciones.values());
const objetos = new Map(), utiles = [];
let hechas = 0;

function escribir(terminado) {
  const porClase = {};
  for (const [p, o] of objetos) (porClase[o.vt] = porClase[o.vt] || []).push(p);
  const f = new File(SALIDA, 'w');
  f.write(JSON.stringify({ terminado, funciones: funciones.size, probadas: hechas, porClase, utiles }, null, 1));
  f.close();
}
function tanda() {
  const lote = cola.splice(0, TANDA);
  if (!lote.length) { escribir(true); return; }
  const ganchos = [];
  for (const x of lote) {
    x.llamadas = 0;
    x.vistos = {};
    try {
      ganchos.push(Interceptor.attach(x.f, { onEnter(a) {
        x.llamadas++;
        if (x.llamadas > 4000) return;
        try {
          const t = a[0].readPointer();
          if (!dentro(t)) return;
          const vt = '0x' + t.sub(base).toString(16).replace('0x', '');
          const k = a[0].toString();
          x.vistos[vt] = (x.vistos[vt] || 0) + 1;
          if (CLASES.some(c => '0x' + c.toString(16) === vt) && !objetos.has(k) && objetos.size < 200) objetos.set(k, { vt });
        } catch (e) { /* no es un objeto */ }
      } }));
    } catch (e) { /* no enganchable */ }
  }
  setTimeout(() => {
    ganchos.forEach(g => g.detach());
    hechas += lote.length;
    for (const x of lote) {
      if (x.llamadas) utiles.push({ clase: '0x' + x.vt.toString(16), ranura: x.n, llamadas: x.llamadas, vistos: x.vistos });
    }
    escribir(false);
    setTimeout(tanda, 200);
  }, DURA);
}
tanda();
