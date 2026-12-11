// En vivo: pone el grafo del soldado (samson_gunner_character) y pide el remontaje a la DLL instalada,
// sin teclas. 0x16bb4 = bandera "convertir a RDA" de la version.dll instalada (29/11 portada al exe actual).
'use strict';
const dll = Process.enumerateModules().find((m) => m.name.toLowerCase() === 'version.dll' && m.path.indexOf('AFOP') >= 0);
const DE = 'blue/graph objects/character/rda_jugador_gunner1.mgraphobject';
const A = 'blue/graph objects/character/samson_gunner_character.mgraphobject';
const patron = Array.from(DE, (c) => c.charCodeAt(0).toString(16).padStart(2, '0')).join(' ') + ' 00';
let n = 0;
for (const r of dll.enumerateRanges('rw-')) {
  for (const h of Memory.scanSync(r.base, r.size, patron)) { h.address.writeUtf8String(A); n++; }
}
if (n === 1) dll.base.add(0x16bb4).writeU32(1);
send('textos cambiados=' + n + (n === 1 ? ', remontaje pedido' : ', sin remontar'));
