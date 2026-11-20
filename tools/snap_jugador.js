// Instantánea del objeto personaje jugador y de los objetos a los que apunta (para comparar tipos).
// Uso: sustituir NOMBRE por la etiqueta antes de cargarlo; escribe work/snap/NOMBRE.json
var NOMBRE = '__NOMBRE__', P = ptr('0x24925583000');
var W = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/snap/';
function rd(p, n){ try{ return p.readByteArray(n); }catch(e){ return null; } }
function hex(b){ if(!b) return null; var u = new Uint8Array(b), s = ''; for(var i = 0; i < u.length; i++) s += ('0' + u[i].toString(16)).slice(-2); return s; }
function ptrAt(o){ try{ return P.add(o).readPointer(); }catch(e){ return null; } }
var out = { nombre: NOMBRE, tipo: P.add(0x200).readS32(), P: hex(rd(P, 0x1200)), sub: {} };
// campos puntero del personaje cuyo destino se vuelca (offset -> tamano)
var campos = { 0xa88: 0x6b0, 0x9e0: 0x40, 0x9e8: 0x300, 0x1b8: 0x100, 0x210: 0x200, 0x540: 0x300, 0x1f8: 0x200, 0xd30: 0x200, 0x9d0: 0x200, 0x28: 0x200, 0xe8: 0x100, 0x390: 0x100, 0x1e0: 0x200, 0x1d0: 0x200, 0x7a8: 0x200 };
Object.keys(campos).forEach(function(k){ var o = parseInt(k), p = ptrAt(o); if(!p) return; var b = rd(p, campos[k]); if(b) out.sub['0x' + o.toString(16)] = { p: '' + p, d: hex(b) }; });
// apariencia: tabla de piezas
try{ var ap = P.add(0xa88).readPointer(), tb = ap.add(0x10).readPointer(); out.sub.tabla = { p: '' + tb, d: hex(rd(tb, 0x10 + 0xf0 * 10)) }; }catch(e){}
// cabeza del 1er puntero de [9e0]
try{ var h = P.add(0x9e0).readPointer(), i8 = h.add(0x8).readPointer(), i10 = h.add(0x10).readPointer();
  if(i8.compare(ptr('0x10000')) > 0) out.sub['9e0+8'] = { p: '' + i8, d: hex(rd(i8, 0x400)) };
  if(i10.compare(ptr('0x10000')) > 0) out.sub['9e0+10'] = { p: '' + i10, d: hex(rd(i10, 0x400)) }; }catch(e){}
var f = new File(W + NOMBRE + '.json', 'w'); f.write(JSON.stringify(out)); f.close();
send('snap ' + NOMBRE + ' tipo=' + out.tipo + ' campos=' + Object.keys(out.sub).length);
