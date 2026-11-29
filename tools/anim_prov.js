// P3: al terminar el enlazador del jugador 0x3e2b610, vuelca el mapa de proveedores (ctrl+0x10d8) y los tipos de la tabla RDA.
// Salida work/anim_prov.txt. Solo ganchos al enlazador (pocas llamadas); sin Stalker ni barridos.
var B = Process.getModuleByName('afop.exe').base;
var f = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/anim_prov.txt', 'w'), t0 = Date.now();
function L(s){ f.write('[' + (Date.now() - t0) + '] ' + s + '\n'); f.flush(); }
function rd(fn){ try { return fn(); } catch (e) { return 'ERR'; } }
function hx(p, n){ var o = []; for (var i = 0; i < n; i++) o.push(('0' + p.add(i).readU8().toString(16)).slice(-2)); return o.join(' '); }
function rva(p){ var d = p.sub(B); return (d.compare(ptr(0x10000000)) < 0 && d.compare(ptr(0)) >= 0) ? '+0x' + d.toString(16) : p.toString(); }
Interceptor.attach(B.add(0x3e2b610), { onEnter: function(a){ this.th = a[0]; this.tb = a[1]; },
  onLeave: function(r){
    var th = this.th, tb = this.tb;
    L('ENLACE ctrl=' + th + ' tabla=' + tb + ' [2f0]=' + rd(function(){ return th.add(0x2f0).readS32(); }) + ' [1a0]=' + rd(function(){ return th.add(0x1a0).readS32(); }) + ' [330]=' + rd(function(){ return th.add(0x330).readS32(); }));
    rd(function(){
      var m = th.add(0x10d8), ents = m.readPointer(), n = m.add(8).readU32(), cap = m.add(0xc).readU32();
      L('mapa entradas=' + ents + ' n=' + n + ' cap=' + cap);
      for (var i = 0; i < n && i < 200; i++) {
        var e = ents.add(i * 24);
        var idx = e.readU32(), fa = e.add(8).readPointer(), fb = e.add(16).readPointer();
        var ty = rd(function(){ return tb.add(0x98).readPointer().add(idx * 0x20 + 0x1e).readU16() & 0xfff; });
        L('  ent' + i + ' idx=' + idx + ' fnA=' + rva(fa) + ' fnB=' + rva(fb) + ' tipo=' + ty);
      }
      // tipo de las primeras 100 variables de la tabla
      var ts = [];
      for (var k = 0; k < 100; k++) ts.push(k + ':' + rd(function(){ return tb.add(0x98).readPointer().add(k * 0x20 + 0x1e).readU16() & 0xfff; }));
      L('tipos ' + ts.join(' '));
      // llamar a fnB de MovementSpeed(5) y volcar la variante de 24 B
      for (var i2 = 0; i2 < n; i2++) {
        var e2 = ents.add(i2 * 24);
        if (e2.readU32() === 5 || e2.readU32() === 42) {
          var buf = Memory.alloc(64); buf.writeByteArray(new Array(64).fill(0));
          var fn = new NativeFunction(e2.add(16).readPointer(), 'pointer', ['pointer', 'pointer']);
          fn(buf, th);
          L('  fnB idx=' + e2.readU32() + ' -> ' + hx(buf, 32) + '  f32=' + buf.readFloat());
        }
      }
    });
  } });
send('anim_prov activo');
