// Marcas de acción por teclado numérico para correlacionar con los .anim que abre el juego (modloader_log.txt).
// Salida: work/anim_marcas.txt (epoch_ms<TAB>acción). Pulsar la tecla ANTES de empezar la acción.
var K = { 0x61: 'idle', 0x62: 'caminar', 0x63: 'correr', 0x64: 'esprintar', 0x65: 'saltar', 0x66: 'mirar',
          0x67: 'apuntar', 0x68: 'disparar', 0x69: 'agachar', 0x60: 'fin', 0x6B: 'extra', 0x6D: 'extra2' };
var f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/anim_marcas.txt', 'w');
var gks = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('GetAsyncKeyState'), 'int', ['int']), prev = {};
f.write(Date.now() + '\tinicio\n'); f.flush();
setInterval(function(){ Object.keys(K).forEach(function(k){ var d = (gks(parseInt(k)) & 0x8000) !== 0;
  if(d && !prev[k]){ f.write(Date.now() + '\t' + K[k] + '\n'); f.flush(); } prev[k] = d; }); }, 40);
send('anim_marcas activo');
