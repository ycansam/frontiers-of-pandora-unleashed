// Solo lectura. Engancha varias funciones identificadas y mira si algun argumento es una entidad
// (+0x514 = 1 NPC, 2 jugador). Escribe el recuento cada 3 s para saber cual sirve.
'use strict';
const base = Process.getModuleByName('afop.exe').base;
const SALIDA = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/npc_busca.json';
const FUNCIONES = {
  IsHostile: 0x1daba90, IsHostilePercepcion: 0xd13100, NacidoDeVirtual: 0x22adf30, IsInSafeZone: 0x1daabd0,
  TienePlayCAP: 0x11d7ce0, TieneMoveBase: 0x11f4720, HostilCercano: 0xcceeb0, TieneObjetivo: 0xcd4f90,
};
const llamadas = {}, entidades = new Map(), ganchos = [];

function mirar(p, origen) {
  try {
    const t = p.add(0x514).readU32();
    if (t !== 1 && t !== 2) return;
    p.add(0x488).readPointer().readU8();             // la faccion debe ser un puntero legible
    const k = p.toString();
    if (!entidades.has(k) && entidades.size < 128) entidades.set(k, { tipo: t, origen });
  } catch (e) { /* no es una entidad */ }
}
for (const [nombre, rva] of Object.entries(FUNCIONES)) {
  llamadas[nombre] = 0;
  try {
    ganchos.push(Interceptor.attach(base.add(rva), { onEnter(a) {
      llamadas[nombre]++;
      for (let i = 0; i < 4; i++) {
        mirar(a[i], nombre + ':arg' + i);
        try { mirar(a[i].readPointer(), nombre + ':[arg' + i + ']'); } catch (e) { /* no es puntero */ }
      }
    } }));
  } catch (e) {
    llamadas[nombre] = 'no enganchable';
  }
}
function escribir(fin) {
  const lista = Array.from(entidades, ([p, v]) => ({ p, tipo: v.tipo, origen: v.origen }));
  const f = new File(SALIDA, 'w');
  f.write(JSON.stringify({ fin, llamadas, npc: lista.filter(e => e.tipo === 1).length, entidades: lista }, null, 1));
  f.close();
}
const desde = Date.now();
const reloj = setInterval(() => {
  const npc = Array.from(entidades.values()).filter(e => e.tipo === 1).length;
  const fin = npc >= 3 || Date.now() - desde > 10 * 60 * 1000;
  escribir(fin);
  if (fin) { clearInterval(reloj); ganchos.forEach(g => g.detach()); }
}, 3000);
