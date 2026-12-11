// Apunta cada AnimationDatabaseEntry del planificador al leerse (lector 0x1f54110, rcx = entrada): direccion y myState (+0x10).
// Salida work/anim_estados.txt. Cargar antes de abrir la partida. Solo lee.
var B = Process.getModuleByName('afop.exe').base;
var f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/anim_estados.txt', 'w'), n = 0;
function texto(p) {      // cadena de 16 B del motor: en linea si el byte +0xf es 0; si no, puntero en +0
    try { return p.add(15).readU8() ? p.readPointer().readCString(80) : p.readCString(15); } catch (e) { return '?'; }
}
Interceptor.attach(B.add(0x1f54110), {
    onEnter: function (a) { this.e = a[0]; },
    onLeave: function () { f.write(this.e + ' ' + texto(this.e.add(0x10)) + '\n'); f.flush(); n++; }
});
setInterval(function () { send('entradas leidas: ' + n); }, 15000);
send('gancho de estados puesto');
