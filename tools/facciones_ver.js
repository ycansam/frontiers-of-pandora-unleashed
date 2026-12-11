// Solo lectura. Vuelca los objetos de faccion vistos por rda_bando.js (y sus vecinos) con las cadenas
// que contienen o a las que apuntan, para saber cual es cual.
'use strict';
const WORK = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/';
const d = JSON.parse(File.readAllText(WORK + 'rda_bando.json'));
const interes = new Set();
for (const c of Object.keys(d.cambiados)) { interes.add(d.cambiados[c].antes); interes.add(d.cambiados[c].ahora); }
for (const c of Object.keys(d.hostilesDespues)) for (const k of Object.keys(d.hostilesDespues[c])) interes.add(k);

function texto(p) {
  try { const s = p.readUtf8String(48); return (s && /^[A-Za-z][A-Za-z0-9_ ]{2,}$/.test(s)) ? s : null; } catch (e) { return null; }
}
const salida = {};
for (const k of interes) {
  const p = ptr(k), cadenas = [];
  try {
    for (let o = 0; o < 0x80; o += 4) {
      const s = texto(p.add(o));
      if (s) { cadenas.push('+0x' + o.toString(16) + ' ' + s); o += s.length & ~3; continue; }
      if (o % 8 === 0) {
        try { const t = texto(p.add(o).readPointer()); if (t) cadenas.push('+0x' + o.toString(16) + ' -> ' + t); } catch (e) { }
      }
    }
    const b = new Uint8Array(p.readByteArray(0x40));
    salida[k] = { cadenas, bytes: Array.from(b).map(x => x.toString(16).padStart(2, '0')).join('') };
  } catch (e) { salida[k] = { error: e.message }; }
}
const f = new File(WORK + 'facciones_ver.json', 'w'); f.write(JSON.stringify(salida, null, 1)); f.close();
