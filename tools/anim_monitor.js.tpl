// Vigila el acceso a la memoria de los clips ACL identificados. Re-arma cada segundo (el monitor avisa una vez por página)
// y escribe epoch_ms<TAB>índice de rango en work/anim_acceso.txt. Generado por tools/anim_monitor_gen.py (rangos de esta sesión).
var R = __RANGOS__;
var f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/anim_acceso.txt', 'w'), rg = R.map(function(r){ return { base: ptr(r[0]), size: r[1] }; }), cuenta = 0;
function arma(){ try{ MemoryAccessMonitor.enable(rg, { onAccess: function(d){ cuenta++; f.write(Date.now() + '\t' + d.rangeIndex + '\n'); } }); }catch(e){ f.write('ERR ' + e + '\n'); } f.flush(); }
arma(); setInterval(function(){ try{ MemoryAccessMonitor.disable(); }catch(e){} arma(); }, 1000);
send('anim_monitor activo: ' + rg.length + ' clips');
