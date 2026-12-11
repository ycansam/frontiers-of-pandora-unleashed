// Piloto del animsys RDA del jugador (tipo 6). Los valores vivos de las variables del animsys estan en memoria: tabla de variables `tb`
// (2o argumento del enlazador 0x3e2b5f0), array en tb+0x98, 0x20 B por variable, valor en +0 (comprobado: speed idx5 y IsAiming idx23 coinciden con el controlador).
// Aqui se escriben las que el controlador nunca escribe: NPCState(6,int) NPC Position(8,int) CanStrafe(15,bool) StrafeAngle(18,float) NPC Weapon(19,int).
// Ordenes en work/piloto_cmd.json (se relee cada 500 ms): {"tb":"0x..","estado":-1,"arma":2,"pos":0,"strafe":-1,"angulo":1000}; -1/1000 = automatico.
// Registro work/piloto.txt. Solo lee teclas (GetAsyncKeyState); no envia ninguna.
var B = Process.getModuleByName('afop.exe').base;
var LOG = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/piloto.txt', CMD = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/piloto_cmd.json';
var f = new File(LOG, 'w'), t0 = Date.now(), last = 0;
function L(s) { f.write('[' + (Date.now() - t0) + '] ' + s + '\n'); f.flush(); }
var gk = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('GetAsyncKeyState'), 'int16', ['int']);
function key(vk) { return (gk(vk) & 0x8000) !== 0; }
var P = { vel: -1, estado: -1, arma: -1, pos: 0, strafe: -1, angulo: 1000, off: 0 };
var TB = null, ARR = null, SPD = 0, AIM = 0;
function esTablaRda(t) { try { var a = t.add(0x98).readPointer(); return (a.add(6 * 0x20 + 0x1e).readU16() & 0xfff) === 2 && (a.add(18 * 0x20 + 0x1e).readU16() & 0xfff) === 3; } catch (e) { return false; } }
function fijar(t) { if (esTablaRda(t)) { TB = t; ARR = t.add(0x98).readPointer(); L('tabla RDA ' + t + ' arr=' + ARR); return true; } L('tabla no valida ' + t); return false; }
// RDA: [ctrl+0x2f0]==5 en el enlazador -> el 2o argumento es la tabla
Interceptor.attach(B.add(0x3e2b5f0), { onEnter: function (a) { this.th = a[0]; this.tb = a[1]; },
    onLeave: function () { try { if (this.th.add(0x2f0).readS32() === 5 && this.th.add(0x330).readS32() === 9) fijar(this.tb); } catch (e) {} } });
function angulo() {
    var x = (key(0x44) ? 1 : 0) - (key(0x41) ? 1 : 0), y = (key(0x57) ? 1 : 0) - (key(0x53) ? 1 : 0);
    return (!x && !y) ? 0 : Math.round(Math.atan2(x, y) * 180 / Math.PI);
}
function tick() {
    if (!ARR) return;
    try {
        if (P.off) { var n0 = Date.now(); if (n0 - last > 1000) { last = n0; L('DEF spd=' + ARR.add(5*0x20).readFloat().toFixed(2) + ' st=' + ARR.add(6*0x20).readS32() + ' pos=' + ARR.add(8*0x20).readS32() + ' cs=' + ARR.add(15*0x20).readU8() + ' ang=' + ARR.add(18*0x20).readFloat() + ' arm=' + ARR.add(19*0x20).readS32() + ' aim=' + ARR.add(23*0x20).readU8() + ' st68=' + ARR.add(68*0x20).readS32()); } return; }
        SPD = ARR.add(5 * 0x20).readFloat(); AIM = ARR.add(23 * 0x20).readU8();
        // Politica (solo combinaciones con clip RDA existente): estados 0 pasivo, 1 alerta, 2 combate; arma 2 fusil
        var mov = SPD > 0.2, ang0 = angulo(), est, st = 0, ang = 0;
        if (!AIM) est = SPD >= 4 ? 2 : 0;                       // pasivo: idle/walk/jog; correr: combate run/sprint
        else if (!mov) est = 2;                                 // apuntar quieto
        else if (ang0 === 0) est = 1;                           // apuntar andando de frente: alerta walk
        else { est = 2; st = 1; ang = ang0; }                   // lateral / retroceso: strafe de combate
        var arm = 2, pos = mov ? 0 : P.pos;
        if (P.estado >= 0) est = P.estado; if (P.arma >= 0) arm = P.arma; if (P.strafe >= 0) st = P.strafe; if (P.angulo !== 1000) ang = P.angulo;
        if (P.vel >= 0) ARR.add(5 * 0x20).writeFloat(P.vel);
        ARR.add(6 * 0x20).writeS32(est);
        ARR.add(8 * 0x20).writeS32(pos);
        ARR.add(15 * 0x20).writeU8(st);
        ARR.add(18 * 0x20).writeFloat(ang);
        if (P.arma >= 0) ARR.add(19 * 0x20).writeS32(arm);      // sin orden, el arma no se toca (forzar fusil daba pose en T)
        var n = Date.now();
        if (n - last > 1000) { last = n; L('spd=' + SPD.toFixed(2) + ' aim=' + AIM + ' estado=' + est + ' strafe=' + st + ' ang=' + ang + ' arma=' + arm + ' pos=' + pos); }
    } catch (e) { L('err ' + e); ARR = null; }
}
setInterval(tick, 8);
setInterval(function () {
    try {
        var t = new File(CMD, 'r'); var s = t.readText(); t.close(); var j = JSON.parse(s), ch = false;
        for (var k in j) { if (k === 'tb') { if (j.tb && (!TB || TB.toString() !== j.tb)) fijar(ptr(j.tb)); } else if (P[k] !== j[k]) { P[k] = j[k]; ch = true; } }
        if (ch) L('cmd ' + JSON.stringify(P));
    } catch (e) {}
}, 500);
send('piloto activo');
