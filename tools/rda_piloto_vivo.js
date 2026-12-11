// Piloto del animsys RDA del jugador (tipo 6). Los valores vivos de las variables del animsys estan en memoria: tabla de variables `tb`
// (2o argumento del enlazador 0x3e2b5f0), array en tb+0x98, 0x20 B por variable, valor en +0 (comprobado: speed idx5 y IsAiming idx23 coinciden con el controlador).
// Aqui se escriben las que el controlador nunca escribe: NPCState(6,int) NPC Position(8,int) CanStrafe(15,bool) StrafeAngle(18,float) NPC Weapon(19,int).
// Ordenes en work/piloto_cmd.json (se relee cada 500 ms): {"tb":"0x..","estado":-1,"arma":2,"pos":0,"strafe":-1,"angulo":1000}; -1/1000 = automatico.
// Registro work/piloto.txt. Solo lee teclas (GetAsyncKeyState); no envia ninguna.
var B = Process.getModuleByName('afop.exe').base;
var LOG = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/piloto2.txt', CMD = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/piloto2_cmd.json';
var f = new File(LOG, 'w'), t0 = Date.now(), last = 0;
function L(s) { f.write('[' + (Date.now() - t0) + '] ' + s + '\n'); f.flush(); }
var gk = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('GetAsyncKeyState'), 'int16', ['int']);
function key(vk) { return (gk(vk) & 0x8000) !== 0; }
var TR = { mov: false, arr: 0, par: 0, vmax: 3.8, ang: 0 };
var DUR = { est: -1, desde: Date.now() };
var MEM = { est: 0, hasta: 0, ang: 0, t: Date.now() };
var P = { fpos: 0, vel: -1, estado: -1, arma: 1, pos: 0, strafe: -1, angulo: 1000, off: 0 };
var TB = null, ARR = null, SPD = 0, AIM = 0, F9 = false, TC = false, AG = false, VAL = 1, ULT = {}, PISADAS = {};
function esTablaRda(t) { try { var a = t.add(0x98).readPointer(); return (a.add(6 * 0x20 + 0x1e).readU16() & 0xfff) === 2 && (a.add(18 * 0x20 + 0x1e).readU16() & 0xfff) === 3; } catch (e) { return false; } }
var ENLACE = null;   // el enlazador corre cada fotograma: se suelta en cuanto hay tabla (un remontaje pide recargar el script)
function fijar(t) { if (esTablaRda(t)) { if (ENLACE) { ENLACE.detach(); ENLACE = null; } TB = t; ARR = t.add(0x98).readPointer(); L('tabla RDA ' + t + ' arr=' + ARR); return true; } L('tabla no valida ' + t); return false; }
// RDA: [ctrl+0x2f0]==5 en el enlazador -> el 2o argumento es la tabla
ENLACE = Interceptor.attach(B.add(0x3e2b5f0), { onEnter: function (a) { this.th = a[0]; this.tb = a[1]; },
    onLeave: function () { try { if (this.th.add(0x2f0).readS32() === 5 && this.th.add(0x330).readS32() === 9) fijar(this.tb); } catch (e) {} } });
function angulo() {
    var x = (key(0x44) ? 1 : 0) - (key(0x41) ? 1 : 0), y = (key(0x57) ? 1 : 0) - (key(0x53) ? 1 : 0);
    return (!x && !y) ? 0 : Math.round(Math.atan2(x, y) * 180 / Math.PI);
}
var ENT = NULL, HIST = [], DESV = 0, LADO = false;
// el objeto del jugador cambia en cada partida: se toma de la ultima linea PERSONAJE del registro del mod
function buscarJugador() {
    try {
        var l = File.readAllText('C:/Program Files (x86)/Steam/steamapps/common/AFOP/afopkit_log.txt').match(/PERSONAJE ([0-9A-Fa-f]+)/g);
        if (l) { var p = ptr('0x' + l[l.length - 1].split(' ')[1]); if (!p.equals(ENT)) { ENT = p; HIST = []; L('jugador ' + p); } }
    } catch (e) { L('jugador: ' + e); }
}
buscarJugador();
setInterval(buscarJugador, 3000);
function desvio(ahora) {
    try {
        var m = ENT.add(0x40), x = m.add(48).readFloat(), z = m.add(56).readFloat();
        HIST.push([ahora, x, z]); while (HIST.length && ahora - HIST[0][0] > 200) HIST.shift();
        var dx = x - HIST[0][1], dz = z - HIST[0][2];
        if (dx * dx + dz * dz < 0.04) return DESV;
        var r = dx * m.readFloat() + dz * m.add(8).readFloat(), f = dx * m.add(32).readFloat() + dz * m.add(40).readFloat();
        DESV = Math.round(Math.atan2(r, f) * 180 / Math.PI);
    } catch (e) { DESV = 0; }
    return DESV;
}
function tick() {
    if (!ARR) return;
    try {
        if (P.off) { var n0 = Date.now(); if (n0 - last > 1000) { last = n0; L('DEF spd=' + ARR.add(5*0x20).readFloat().toFixed(2) + ' st=' + ARR.add(6*0x20).readS32() + ' pos=' + ARR.add(8*0x20).readS32() + ' cs=' + ARR.add(15*0x20).readU8() + ' ang=' + ARR.add(18*0x20).readFloat() + ' arm=' + ARR.add(19*0x20).readS32() + ' aim=' + ARR.add(23*0x20).readU8() + ' st68=' + ARR.add(68*0x20).readS32()); } return; }
        var c = key(0x43); if (c && !TC) { AG = !AG; L('C agachado=' + AG); } TC = c;                       // C: agacharse si/no
        SPD = ARR.add(5 * 0x20).readFloat(); AIM = key(0x02) ? 1 : 0;
        // quien nos pisa: lo escrito en el ciclo anterior ya no esta
        for (var k in ULT) { var q = ARR.add(k * 0x20); var v = ULT[k][1] ? q.readU8() : q.readS32(); if (v !== ULT[k][0]) PISADAS[k] = (PISADAS[k] || 0) + 1; }
        // Politica (solo combinaciones con clip RDA existente): estados 0 pasivo, 1 alerta, 2 combate; arma 2 fusil
        var mov = SPD > 0.2, ang0 = angulo(), est, st = 0, ang = 0;
        if (!AIM) est = SPD >= 4 ? 2 : 0;                       // correr en modo tranquilo deja al soldado sin arma y con los brazos abiertos
        else if (!mov) est = 2;                                 // apuntar quieto
        else if (ang0 === 0) est = 1;                           // apuntar andando de frente: alerta walk
        else { est = 2; st = 1; ang = ang0; }                   // lateral / retroceso: strafe de combate
        // diagonal y lateral sin apuntar: si el cuerpo no mira hacia donde se mueve, las piernas van aparte
        var dv = mov ? desvio(Date.now()) : 0; if (!mov) { HIST = []; DESV = 0; }
        LADO = mov && !AIM && Math.abs(dv) > (LADO ? 12 : 22);
        if (LADO) { est = 2; st = 1; ang = dv; }
        var arm = 2, pos = P.fpos < 0 ? 0 : (!mov && P.fpos > 0) ? P.fpos : ((!mov && AG) ? VAL : 0);
        var ahora = Date.now(), dt = Math.min(ahora - MEM.t, 50) / 1000; MEM.t = ahora;
        // modo: subir al instante; bajar solo parado y pasado 0,7 s (no cambia de arbol en plena carrera)
        if (est >= MEM.est || AIM) { MEM.est = est; MEM.hasta = ahora + 700; } else if (!mov && ahora > MEM.hasta) { MEM.est = est; } est = MEM.est;
        // angulo de piernas: por el camino corto, a 420 grados por segundo
        var d = ((ang - MEM.ang + 540) % 360) - 180, paso = 420 * dt; MEM.ang += Math.max(-paso, Math.min(paso, d)); MEM.ang = ((MEM.ang + 540) % 360) - 180; ang = MEM.ang;
        if (P.estado >= 0) est = P.estado; if (P.arma >= 0) arm = P.arma; if (P.strafe >= 0) st = P.strafe; if (P.angulo !== 1000) ang = P.angulo;
        if (P.vel >= 0) ARR.add(5 * 0x20).writeFloat(P.vel);
        ARR.add(6 * 0x20).writeS32(est);
        ARR.add(8 * 0x20).writeS32(pos);
        ARR.add(15 * 0x20).writeU8(st);
        ARR.add(18 * 0x20).writeFloat(-ang);   // StrafeAngle: positivo hacia la izquierda
        ARR.add(23 * 0x20).writeU8(AIM);
        // arranque y parada como los NPC: se decide con las teclas, que van por delante de la velocidad
        var anda = key(0x57) || key(0x41) || key(0x53) || key(0x44);
        if (anda && !TR.mov) { TR.arr = ahora + 900; TR.par = 0; TR.ang = angulo(); TR.vmax = 3.8; }
        if (!anda && TR.mov) { TR.par = ahora + 900; TR.arr = 0; }
        TR.mov = anda; if (anda && SPD > 1) TR.vmax = Math.min(SPD, 5.7);
        var enA = ahora < TR.arr && !AIM, enP = ahora < TR.par && !AIM && TR.vmax > 2;
        ARR.add(9 * 0x20).writeFloat(enA ? -TR.ang : 0);
        ARR.add(22 * 0x20).writeFloat(enA ? 3.8 : 0);
        ARR.add(30 * 0x20).writeFloat(enP ? TR.vmax : 0);
        ARR.add(48 * 0x20).writeFloat(enP ? 2.8 : 0);
        // como los soldados NPC: -1 = sin orden (44, 59, 81); 35 = segundos en el estado actual
        ARR.add(44 * 0x20).writeS32(-1); ARR.add(59 * 0x20).writeS32(-1); ARR.add(81 * 0x20).writeS32(-1);
        if (est !== DUR.est) { DUR.est = est; DUR.desde = ahora; }
        // 35 = DistanceToLocalPlayer (el propio jugador); 40 = AimDistanceToTarget; 0 y 4 = direcciones (al frente sin apuntar, como los NPC)
        ARR.add(35 * 0x20).writeFloat(0); ARR.add(40 * 0x20).writeFloat(5.3);
        if (!AIM && !mov) [0, 4].forEach(function (i) { var v = ARR.add(i * 0x20); v.writeFloat(0); v.add(4).writeFloat(0); v.add(8).writeFloat(1); });
        ULT = { 6: [est, 0], 8: [pos, 0], 15: [st, 1], 23: [AIM, 1] };
        if (P.arma >= 0) ARR.add(19 * 0x20).writeS32(arm);      // sin orden, el arma no se toca (forzar fusil daba pose en T)
        var n = Date.now();
        if (n - last > 1000) { last = n; L('spd=' + SPD.toFixed(2) + ' aim=' + AIM + ' estado=' + est + ' strafe=' + st + ' ang=' + Math.round(ang) + ' desvio=' + dv + ' arma=' + ARR.add(19 * 0x20).readS32() + ' pos=' + pos + ' pisadas=' + JSON.stringify(PISADAS)); PISADAS = {}; }
    } catch (e) { L('err ' + e); ARR = null; }
}
setInterval(tick, 16);
setInterval(function () {
    try {
        var t = new File(CMD, 'r'); var s = t.readText(); t.close(); var j = JSON.parse(s), ch = false;
        for (var k in j) { if (k === 'tb') { if (j.tb && (!TB || TB.toString() !== j.tb)) fijar(ptr(j.tb)); } else if (P[k] !== j[k]) { P[k] = j[k]; ch = true; } }
        if (ch) L('cmd ' + JSON.stringify(P));
    } catch (e) {}
}, 500);
send('piloto activo');
