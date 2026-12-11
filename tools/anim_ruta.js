// Busca la ruta desde el personaje hasta el controlador del animsys del jugador (ctrl) y su tabla de variables (tb), y vuelca las variables vivas.
// Engancha 0x3e2b610(this=ctrl, rdx=tb) como anim_bind.js; se queda con el ctrl cuyo [ctrl+736+0x10] (MovementSpeed) esta en [0,1000).
// Rutas: puntero del personaje = ultima linea 'rda: PERSONAJE 0x...' de afopkit_log.txt; profundidad 3 (nivel 1: qwords en P+0..0x2000; niveles 2-3: +0..0x800).
// Tambien busca tb dentro de ctrl+0..0x4000. Registro del script: work/anim_ruta.txt. Variables a 10 Hz: work/anim_vars.txt (se reescribe).
// Valor de la variable i: ARR = [tb+0x98]; entrada = ARR + i*0x20; tipo = u16 en +0x1e & 0xfff (2 entero, 3 float); valor en +0.
var B = Process.getModuleByName('afop.exe').base;
var W = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/', LOG = W + 'anim_ruta.txt', VARS = W + 'anim_vars.txt';
var GAMELOG = 'C:/Program Files (x86)/Steam/steamapps/common/AFOP/afopkit_log.txt';
var t0 = Date.now(), lines = [];
function L(s) { lines.push('[' + (Date.now() - t0) + '] ' + s); if (lines.length > 400) lines.shift(); try { var f = new File(LOG, 'w'); f.write(lines.join('\n') + '\n'); f.close(); } catch (e) {} }
// nombre -> desplazamiento en ctrl (anim_bind.js SL / anim_bind.txt linea 3)
var VARS_OFF = { MovementSpeed: 736, IsInJump: 4872, HeightToGround: 1936, IsZoomingIn: 4968, AimVector: 248, PoseMode: 4496, RateOfTurn: 768, TurnAngle: 800, Acceleration: 216 };
var CTRL = null, TB = null, buscado = false;
function ok(p) { try { return p.compare(ptr('0x10000')) > 0 && p.compare(ptr('0x7fffffffffff')) < 0; } catch (e) { return false; } }
Interceptor.attach(B.add(0x3e2b610), {
    onEnter: function (a) { this.th = a[0]; this.tb = a[1]; },
    onLeave: function () {
        try {
            var i = this.th.add(736 + 0x10).readS32();
            if (i >= 0 && i < 1000 && (!CTRL || !CTRL.equals(this.th))) { CTRL = this.th; TB = this.tb; buscado = false; L('ctrl=' + CTRL + ' tb=' + TB + ' idxMovementSpeed=' + i); setTimeout(buscar, 500); }
        } catch (e) { L('err enlace ' + e); }
    }
});
function personaje() {
    try {
        var f = new File(GAMELOG, 'r'), s = f.readText(), m = null, r = /rda: PERSONAJE (0x[0-9a-fA-F]+)/g, x; f.close();
        while ((x = r.exec(s)) !== null) m = x[1];
        return m ? ptr(m) : null;
    } catch (e) { L('no se lee el log del juego: ' + e); return null; }
}
function leerQ(p, n) { try { return p.readByteArray(n); } catch (e) { return null; } }
function buscar() {
    if (buscado || !CTRL) return; buscado = true;
    var P = personaje();
    if (!P) { L('sin puntero del personaje (no hay linea rda: PERSONAJE)'); } else L('personaje=' + P);
    // tb dentro del controlador
    var found = 0, b = leerQ(CTRL, 0x4000);
    if (b) { var u = new BigUint64Array(b); for (var k = 0; k < u.length; k++) if (u[k] === BigInt(TB.toString())) { L('tb en ctrl+0x' + (k * 8).toString(16)); found++; } }
    if (!found) L('tb no aparece en ctrl+0..0x4000');
    if (!P) return;
    var objs = [[CTRL, 'ctrl'], [TB, 'tb']], res = {}, vis = {}, tIni = Date.now(), nlec = 0;
    var tgt = {}; tgt[CTRL.toString()] = 'ctrl'; tgt[TB.toString()] = 'tb';
    function barrer(base, lim, ruta, prof) {
        var b2 = leerQ(base, lim); if (!b2) return []; nlec++;
        var u = new BigUint64Array(b2), hijos = [];
        for (var k = 0; k < u.length; k++) {
            var v = u[k]; if (v < 0x10000n || v > 0x7fffffffffffn) continue;
            var s = '0x' + v.toString(16), nm = tgt[s] || tgt['0x' + v.toString(16)];
            var q = ptr(s);
            if (tgt[q.toString()]) { var nn = tgt[q.toString()]; if (!res[nn] || res[nn].length > ruta.length + 1) { res[nn] = ruta.concat([k * 8]); L('RUTA a ' + nn + ': P' + res[nn].map(function (o) { return '+0x' + o.toString(16); }).join(' -> ')); } continue; }
            if (prof < 3 && !vis[s]) { vis[s] = 1; hijos.push([q, k * 8]); }
        }
        return hijos;
    }
    var n1 = barrer(P, 0x2000, [], 1), n2 = [];
    L('nivel1: ' + n1.length + ' punteros');
    var cola = n1.map(function (h) { return [h[0], [h[1]], 2]; }), tope = 60000;
    function paso() {
        var t = Date.now();
        while (cola.length && Date.now() - t < 20) {
            var it = cola.shift(); var ch = barrer(it[0], 0x800, it[1], it[2]);
            if (it[2] < 3) ch.forEach(function (h) { cola.push([h[0], it[1].concat([h[1]]), it[2] + 1]); });
            if (cola.length > tope) cola.length = tope;
        }
        if (cola.length && Date.now() - tIni < 120000) setTimeout(paso, 5);
        else { L('busqueda terminada: ' + nlec + ' lecturas, ' + (Date.now() - tIni) + ' ms, resultados: ctrl=' + (res.ctrl ? 'si' : 'NO') + ' tb=' + (res.tb ? 'si' : 'NO') + (cola.length ? ' (cortada por tiempo/limite)' : '')); if (!res.ctrl && !res.tb) L('NO aparece ruta desde el personaje'); }
    }
    paso();
}
function leerVar(nombre) {
    var ctrl = CTRL, tb = TB, off = VARS_OFF[nombre], idx = ctrl.add(off + 0x10).readS32();
    if (idx < 0 || idx > 100000) return 'sin enlace(' + idx + ')';
    var arr = tb.add(0x98).readPointer(), e = arr.add(idx * 0x20), ty = e.add(0x1e).readU16() & 0xfff;
    if (nombre === 'AimVector') return [e.readFloat(), e.add(4).readFloat(), e.add(8).readFloat(), e.add(12).readFloat()].map(function (x) { return x.toFixed(3); }).join(',') + ' t' + ty;
    if (ty === 2) return e.readS32() + ' t2';
    if (ty === 3) return e.readFloat().toFixed(3) + ' t3';
    return 'u8=' + e.readU8() + ' s32=' + e.readS32() + ' t' + ty;
}
setInterval(function () {
    if (!CTRL) return;
    var out = ['t=' + (Date.now() - t0) + ' ctrl=' + CTRL + ' tb=' + TB];
    for (var n in VARS_OFF) { try { out.push(n + '=' + leerVar(n)); } catch (e) { out.push(n + '=err ' + e); } }
    try { var f = new File(VARS, 'w'); f.write(out.join('\n') + '\n'); f.close(); } catch (e) {}
}, 100);
send('anim_ruta activo');
