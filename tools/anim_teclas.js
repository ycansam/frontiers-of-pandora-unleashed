// Registra cada cambio del conjunto de teclas/botones pulsados (para deducir acciones sin marcas manuales).
// Salida: work/anim_teclas.txt (epoch_ms<TAB>teclas pulsadas).
var N = { 0x57:'W', 0x41:'A', 0x53:'S', 0x44:'D', 0x10:'Shift', 0x11:'Ctrl', 0x20:'Espacio', 0x01:'LMB', 0x02:'RMB', 0x04:'MMB',
          0x51:'Q', 0x45:'E', 0x52:'R', 0x46:'F', 0x43:'C', 0x58:'X', 0x5A:'Z', 0x47:'G', 0x56:'V', 0x09:'Tab', 0x31:'1', 0x32:'2', 0x33:'3', 0x34:'4' };
var f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/anim_teclas.txt', 'w');
var gks = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('GetAsyncKeyState'), 'int', ['int']), last = '';
f.write(Date.now() + '\tinicio\n'); f.flush();
setInterval(function(){ var s = []; Object.keys(N).forEach(function(k){ if(gks(parseInt(k)) & 0x8000) s.push(N[k]); }); var t = s.join('+');
  if(t !== last){ f.write(Date.now() + '\t' + (t || '-') + '\n'); f.flush(); last = t; } }, 30);
send('anim_teclas activo');
