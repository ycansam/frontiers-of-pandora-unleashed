// En vivo: apunta cada clip del jugador al de un paquete RDAC (mismo intercambio que rda_clips_swap de la DLL).
// Para la base instalada sin recarga en caliente. Al descargar, restaura. Resultado: work/rda_clips_vivo.json
'use strict';
const base = Process.getModuleByName('afop.exe').base;
const ROOT = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/';
const TABLA = base.add(0x8de3ae8);
const buscar = new NativeFunction(base.add(0x180b890), 'pointer', ['pointer', 'pointer']);
const datos = File.readAllBytes(ROOT + 'rda_mezcla.bin');
const blob = Memory.alloc(datos.byteLength);
blob.writeByteArray(datos);
const puestos = [];
const r = { total: 0, cambiados: 0, sin_registrar: 0, incoherentes: 0 };

function legible(p, n) {
  const m = Process.findRangeByAddress(p);
  return m !== null && p.add(n).compare(m.base.add(m.size)) <= 0;
}

function cambiar() {
  r.total = blob.add(4).readU32();
  let p = blob.add(8);
  for (let i = 0; i < r.total; i++) {
    const largo = p.readU16();
    const ruta = Memory.allocUtf8String(p.add(2).readUtf8String(largo));
    p = p.add(2 + largo);
    const off = p.readU32(), tam = p.add(4).readU32(), nuevo = p.add(8).add(off);
    p = p.add(8 + tam);
    const ranura = buscar(TABLA, ruta);
    const obj = ranura.isNull() ? ranura : ranura.readPointer();
    if (obj.isNull() || !legible(obj, 0x100)) { r.sin_registrar++; continue; }
    const actual = obj.add(0x80).readPointer();
    // mismo formato, numero de huesos y de muestras que el bloque que hay puesto
    if (actual.isNull() || !legible(actual, 48) || actual.add(8).readU32() !== 0xac10ac10 || nuevo.add(8).readU32() !== 0xac10ac10
        || actual.add(16).readU16() !== nuevo.add(16).readU16() || actual.add(28).readU32() !== nuevo.add(28).readU32()) {
      r.incoherentes++; continue;
    }
    obj.add(0x80).writePointer(nuevo);
    puestos.push({ obj, actual, nuevo });
    r.cambiados++;
  }
  const f = new File(ROOT + 'rda_clips_vivo.json', 'w');
  f.write(JSON.stringify(r)); f.close();
}

// El registro de clips solo se consulta desde un hilo del juego: se entra por la funcion de hostilidad (muy frecuente).
let hecho = false;
const gancho = Interceptor.attach(base.add(0x1dabab0), {
  onEnter() {
    if (hecho) return;
    hecho = true;
    gancho.detach();
    try { cambiar(); } catch (e) { send({ error: e.message }); }
  },
});

rpc.exports = {
  dispose() {
    for (const c of puestos) {
      try { if (c.obj.add(0x80).readPointer().equals(c.nuevo)) c.obj.add(0x80).writePointer(c.actual); } catch (e) { /* clip liberado */ }
    }
  },
};
