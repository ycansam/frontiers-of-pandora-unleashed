// Tabla de piezas de la apariencia del jugador (A=[P+0xa88]; ranura i en A+0xc0+i*0x28: cadena 16 B, T en +0x10).
// Uso: sustituir __P__ y __NOMBRE__; escribe work/snap/piezas_NOMBRE.json (A completo, y por ranura nombre, T y bytes de T)
var P = ptr('__P__'), NOMBRE = '__NOMBRE__', W = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/snap/';
function rdp(p){ try{ return p.readPointer(); }catch(e){ return null; } }
function hex(b){ var u = new Uint8Array(b), s = ''; for(var i = 0; i < u.length; i++) s += ('0' + u[i].toString(16)).slice(-2); return s; }
function s16(e){ try{ var inl = e.add(0xf).readU8() === 0, p = inl ? e : e.readPointer(); return p.readUtf8String(260); }catch(x){ return null; } }
function cstr(p){ try{ var s = p.readUtf8String(200); return /^[\x20-\x7e]{4,}$/.test(s) ? s : null; }catch(e){ return null; } }
var out = { nombre: NOMBRE, tipo: P.add(0x200).readS32(), ranuras: [] };
var A = rdp(P.add(0xa88)), E = rdp(P.add(0x210));
out.A = '' + A; out.Adump = hex(A.readByteArray(0x6b0));
for(var i = 0; i <= 32; i++){
  var e = A.add(0xc0 + i * 0x28), t = s16(e); if(!t) continue;
  var T = rdp(e.add(0x10)), r = { i: i, nombre: t, T: '' + T, e: hex(e.readByteArray(0x28)), Td: null, cad: {} };
  try{ r.Td = hex(T.readByteArray(0x140));
    for(var o = 0; o < 0x140; o += 8){ var q = rdp(T.add(o)); if(q && q.compare(ptr('0x10000')) > 0){ var s = cstr(q); if(s) r.cad['+' + o.toString(16)] = s; } } }catch(x){}
  out.ranuras.push(r);
}
var f = new File(W + 'piezas_' + NOMBRE + '.json', 'w'); f.write(JSON.stringify(out)); f.close();
send('piezas ' + NOMBRE + ' tipo=' + out.tipo + ' ranuras=' + out.ranuras.length);
