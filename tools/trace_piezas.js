// Traza ligera de registro de piezas: 0x3737d40(A,item,0), 0x3737ff0(A), 0x37fe9c0(A,ruta). Salida: work/trace_piezas.txt
var B = Process.getModuleByName('afop.exe').base, f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/trace_piezas.txt', 'w'), t0 = Date.now();
function L(s){ f.write('[' + (Date.now() - t0) + '] ' + s + '\n'); f.flush(); }
function ruta(it){ try{ var vt = it.readPointer(); var fn = new NativeFunction(vt.add(0x10).readPointer(), 'pointer', ['pointer', 'uint', 'uint']);
  var r = fn(it, 0, 0); return r.readUtf8String(200); }catch(e){ return '?'; } }
Interceptor.attach(B.add(0x3737d40), { onEnter: function(a){ L('registrar item=' + a[1] + ' ruta=' + ruta(a[1])); } });
Interceptor.attach(B.add(0x3737ff0), { onEnter: function(a){ L('aplicar A=' + a[0]); } });
Interceptor.attach(B.add(0x37fe9c0), { onEnter: function(a){ var s; try{ s = a[1].readUtf8String(200); }catch(e){ s = '?'; } L('desmontar ' + s); } });
send('trace_piezas activo');
