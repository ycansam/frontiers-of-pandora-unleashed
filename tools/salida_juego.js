// Registra quién cierra el proceso: ExitProcess, TerminateProcess, NtTerminateProcess, RaiseFailFastException y excepciones graves.
// Salida: work/salida_juego.txt (RVA de la pila en afop). Las excepciones 'system' repetidas se ignoran.
var B = Process.getModuleByName('afop.exe').base, f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/salida_juego.txt', 'w');
function L(s){ f.write(s + '\n'); f.flush(); }
function bt(c){ try{ return Thread.backtrace(c, Backtracer.ACCURATE).slice(0, 16).map(function(a){ var m = Process.findModuleByAddress(a); return m ? m.name + '+0x' + a.sub(m.base).toString(16) : '' + a; }).join(' '); }catch(e){ return 'bt err ' + e; } }
[['kernel32.dll', 'ExitProcess'], ['kernelbase.dll', 'TerminateProcess'], ['ntdll.dll', 'NtTerminateProcess'], ['kernelbase.dll', 'RaiseFailFastException'], ['ucrtbase.dll', 'abort'], ['ucrtbase.dll', '_exit'], ['ucrtbase.dll', 'exit']].forEach(function(p){
  try{ var a = Process.getModuleByName(p[0]).getExportByName(p[1]);
    Interceptor.attach(a, { onEnter: function(args){ L('>>> ' + p[1] + ' arg0=' + args[0] + ' arg1=' + args[1] + '\n    ' + bt(this.context)); } }); }catch(e){ L('no se pudo enganchar ' + p.join('!') + ' ' + e); } });
Process.setExceptionHandler(function(d){
  if(d.type !== 'system'){ L('EXC ' + d.type + ' ' + d.address + ' (afop+0x' + d.address.sub(B).toString(16) + ') ' + (d.memory ? d.memory.operation + '@' + d.memory.address : '') + '\n    ' + bt(d.context)); }
  return false; });
send('salida_juego activo');
