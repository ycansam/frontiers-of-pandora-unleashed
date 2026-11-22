// Registra la primera excepción nativa (dirección RVA, tipo, registros clave) en work/excepcion.txt y deja que el juego siga su curso.
var f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/excepcion.txt', 'w'), B = Process.getModuleByName('afop.exe').base;
Process.setExceptionHandler(function(d){
  try{ var c = d.context, rva = d.address.sub(B);
    f.write('EXC ' + d.type + ' en afop+0x' + rva.toString(16) + ' op=' + (d.memory ? d.memory.operation + '@' + d.memory.address : '-') + '\n');
    f.write('rax=' + c.rax + ' rbx=' + c.rbx + ' rcx=' + c.rcx + ' rdx=' + c.rdx + ' rsi=' + c.rsi + ' rdi=' + c.rdi + ' rsp=' + c.rsp + '\n');
    var bt = Thread.backtrace(c, Backtracer.ACCURATE).map(function(a){ return 'afop+0x' + a.sub(B).toString(16); }); f.write('bt ' + bt.slice(0, 14).join(' ') + '\n'); f.flush();
  }catch(e){ f.write('err ' + e + '\n'); f.flush(); }
  return false;
});
send('excepcion activo');
