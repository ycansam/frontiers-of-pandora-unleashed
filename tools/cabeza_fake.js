// Cabeza falsa permanente: en cada 0x3737d40(A,item,0) cuyo slot sea gear/p_head_, el item devuelve otra ruta y sin texturas propias.
// Misma mecánica que rda_cabeza de la DLL, pero en cada registro (no una sola vez). Salida: work/cabeza_fake.txt
var VIVOS = [];  // evita que Frida libere las vtables copiadas
var B = Process.getModuleByName('afop.exe').base, RUTA = '__RUTA__';
var f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/cabeza_fake.txt', 'w'), t0 = Date.now();
function L(s){ f.write('[' + (Date.now() - t0) + '] ' + s + '\n'); f.flush(); }
var cs = Memory.allocUtf8String(RUTA), cb = new NativeCallback(function(){ return cs; }, 'pointer', ['pointer', 'uint', 'uint']);
function s16(e){ try{ var p = e.add(0xf).readU8() === 0 ? e : e.readPointer(); return p.readUtf8String(260); }catch(x){ return null; } }
function ruta(it){ try{ var vt = it.readPointer(), fn = new NativeFunction(vt.add(0x10).readPointer(), 'pointer', ['pointer', 'uint', 'uint']), p = fn(it, 0, 0), s = '';
  for(var i = 0; i < 160; i++){ var c = p.add(i).readU8(); if(!c) break; s += String.fromCharCode(c); } return s; }catch(x){ return ''; } }
function esCabeza(A, item){ return ruta(item).indexOf('gear/p_head_') >= 0 ? 0 : -1; }
Interceptor.attach(B.add(0x3737d40), { onEnter: function(a){
  try{ var A = a[0], it = a[1], i = esCabeza(A, it); if(i < 0) return;
    var vt = it.readPointer(), cp = Memory.alloc(65 * 8); Memory.copy(cp, vt.sub(8), 65 * 8);
    VIVOS.push(cp); cp.add(8 + 0x10).writePointer(cb); it.writePointer(cp.add(8)); it.add(0x48).writeU32(0);
    L('cabeza falsa (T+0x' + i.toString(16) + ')' + ' item=' + it + ' -> ' + RUTA);
  }catch(e){ L('error ' + e); } } });
send('cabeza_fake activo ' + RUTA);
