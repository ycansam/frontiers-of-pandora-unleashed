// Script ligero para pruebas en vivo del jugador RDA (sin ganchos pesados). Ordenes: work/frida_vivo_cmd.txt; registro: work/frida_vivo.txt
//   rda | navi! | polilla (atajos) | localizar | tipo <n> | estado | piel [indice] | navi on|off
var base = Process.enumerateModules()[0].base, t0 = Date.now(), lines = [];
var W = 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/', OUT = W + 'frida_vivo.txt', CMD = W + 'frida_vivo_cmd.txt';
function log(s){ lines.push('[' + (Date.now() - t0) + '] ' + s); if(lines.length > 300) lines.shift(); try{ var f = new File(OUT, 'w'); f.write(lines.join('\n') + '\n'); f.close(); }catch(e){} }
function A(o){ return base.add(o); }
var VT = A(0x6193a80), SETTINGS = A(0x98adbb8);
var fTipo = new NativeFunction(A(0x3819ef0), 'void', ['pointer', 'pointer']);     // SetCharacterType(personaje, &tipo)
var fTex = new NativeFunction(A(0x381a770), 'void', ['pointer', 'int']);           // texturas de la apariencia: (apariencia, indice)
var fStr = new NativeFunction(A(0x32906c0), 'pointer', ['pointer', 'pointer']);    // cadena del motor (16 B) desde char*
var keep = [], pend = [], P = null, parcheado = null, G3, CLIPSAV = {}, CLIPBLOB = null;
function ajustes(){ var g = SETTINGS.readPointer(); return g.add(0xd0).readPointer(); }
function perfil(){ var t = P.add(0x200).readS32(); return ajustes().add((t === 1 && !P.add(0x204).readU8()) ? 0xc88 : 8 + t * 0x280); }
function setStr(p, s){ var c = Memory.allocUtf8String(s); keep.push(c); var nb = Memory.alloc(16); keep.push(nb); fStr(nb, c); Memory.copy(p, nb, 16); }
var SLOTS = [8, 20, 21, 22, 24, 32, 37, 38];
function localizar(){
  SLOTS.forEach(function(i){
    try{ Interceptor.attach(VT.add(8 * i).readPointer(), {onEnter: function(args){
      var t = args[0]; try{ if(!t.readPointer().equals(VT)) return; }catch(e){ return; }
      var tp = -1; try{ tp = t.add(0x200).readS32(); }catch(e){}
      if((tp === 1 || tp === 2 || tp === 6) && P === null){ P = t; log('PERSONAJE ' + t + ' tipo=' + tp); }
      if(pend.length){ var job = pend.shift(); try{ job(); }catch(e){ log('ERROR tarea: ' + e); } }
    }}); }catch(e){}
  });
}
function orden(l){
  var a = l.trim().split(/\s+/), c = a[0]; if(!c) return; log('> ' + l.trim());
  if(c === 'localizar') return localizar();
  if(c === 'navi'){ var s = A(0x3819efa); Memory.protect(s, 8, 'rwx'); if(a[1] === 'on'){ if(!parcheado) parcheado = s.readByteArray(8); s.writeByteArray([0x8b, 0x02, 0x48, 0x8b, 0xfa, 0x48, 0x8b, 0xd9]); log('navi on'); } else if(parcheado){ s.writeByteArray(parcheado); log('navi off'); } return; }
  if(c === 'pf'){   // pf <tipo> <desp> <largo>: vuelca bytes del perfil de ese tipo (tipo 1 = +0xc88 mujer/jugador)
    var t = parseInt(a[1], 10), pp = ajustes().add(t === 1 ? 0xc88 : 8 + t * 0x280).add(parseInt(a[2]));
    return log('pf' + t + '+' + a[2] + ': ' + hexdump(pp, {length: parseInt(a[3]), ansi: false}));
  }
  if(c === 'poke'){ var q = A(parseInt(a[1])); Memory.protect(q, 1, 'rwx'); q.writeU8(parseInt(a[2], 16)); return log('poke ' + a[1] + ' = ' + a[2]); }
  if(c === 'equipo6'){   // cuenta llamadas del montador de equipo y alta de piezas durante el cambio
    var cnt = {};
    [[0x4207320,'montadorEquipo'],[0x36f09d0,'altaPieza'],[0x3817e60,'3817e60'],[0x36a8230,'ctorApariencia'],[0x381b510,'montaje']].forEach(function(x){
      cnt[x[1]] = 0;
      try{ Interceptor.attach(A(x[0]), {onEnter: function(){ cnt[x[1]]++; log('LLAMADA ' + x[1] + ' (' + cnt[x[1]] + ')'); }}); }catch(e){ log('no gancho ' + x[1] + ' ' + e); }
    });
    return log('equipo6: contadores activos');
  }
  if(c === 'reset'){ P = null; return log('personaje olvidado: reenganchar con localizar al cargar'); }
  if(c === 'montador'){   // registra los argumentos del montador de equipo 0x4207320 (se llama al crear al jugador)
    Interceptor.attach(A(0x4207320), {onEnter: function(args){
      this.t = Date.now(); var ra = this.returnAddress;
      log('MONTADOR rcx=' + args[0] + ' rdx=' + args[1] + ' r8=' + args[2] + ' ret=' + ra.sub(base) + ' tid=' + this.threadId);
      try{ log('rcx[0..0x60]: ' + hexdump(args[0], {length: 0x60, ansi: false}).split(String.fromCharCode(10)).slice(1).join(' | ')); }catch(e){}
      try{ log('rdx[0..0x40]: ' + hexdump(args[1], {length: 0x40, ansi: false}).split(String.fromCharCode(10)).slice(1).join(' | ')); }catch(e){}
      try{ log('r8[0..0x40]: ' + hexdump(args[2], {length: 0x40, ansi: false}).split(String.fromCharCode(10)).slice(1).join(' | ')); }catch(e){}
    }});
    return log('montador: gancho puesto');
  }
  if(c === 'cabeza'){   // mide el montaje de la cabeza (item de personalizacion): montador ampliado y 0x41fb430
    var NL = String.fromCharCode(10);
    Interceptor.attach(A(0x4207320), {onEnter: function(args){
      try{ var S = args[0], ent = S.add(0xa8).readPointer(); var e2 = ent.isNull() ? ptr(0) : ent.add(0x28).readPointer();
        log('MONT2 S=' + S + ' f0=' + S.add(0xf0).readU32() + ' f8=' + S.add(0xf8).readU32() + ' a8=' + ent + ' ent=' + e2 + ' [rdx]=' + args[1].readPointer() + ' b101=' + S.add(0x101).readU8() + ' b102=' + S.add(0x102).readU8() + ' P=' + P + ' a88=' + (P ? P.add(0xa88).readPointer() : 0)); }catch(e){ log('MONT2 err ' + e); }
    }});
    Interceptor.attach(A(0x41fb430), {onEnter: function(args){
      try{ var H = args[1], T = H.add(8).readPointer();
        log('CUST rcx=' + args[0] + ' item=' + H + ' T=' + T + ' sexo=' + args[2].toInt32());
        log('T: ' + hexdump(T, {length: 0x200, ansi: false}).split(NL).slice(1).join(' | ')); }catch(e){ log('CUST err ' + e); }
    }});
    return log('cabeza: ganchos puestos');
  }
  if(c === 'cadena'){   // cuenta las funciones de montaje con su pila de llamadas (RVA) durante una recarga de partida
    [[0x3737d40,'gear3737d40'],[0x3817e60,'3817e60'],[0x36f09d0,'altaPieza'],[0x3737ff0,'3737ff0'],[0x36f2bf0,'36f2bf0'],[0x4207320,'montador'],[0x381b510,'montaje'],[0x37abbe0,'37abbe0'],[0x3818250,'3818250'],[0x381a770,'381a770']].forEach(function(x){
      try{ Interceptor.attach(A(x[0]), {onEnter: function(args){
        var bt = Thread.backtrace(this.context, Backtracer.FUZZY).slice(0, 6).map(function(a){ return a.sub(base).toString(16); }).join(' < ');
        log('FN ' + x[1] + ' rcx=' + args[0] + ' bt=' + bt);
      }}); }catch(e){ log('no gancho ' + x[1]); }
    });
    return log('cadena: ganchos puestos');
  }
  if(c === 'items'){   // 0x3737d40(apariencia, item, 0): registra la ruta de grafo de cada item de equipo montado
    var seen = {};
    Interceptor.attach(A(0x3737d40), {onEnter: function(args){
      try{
        var H = args[1], T = H.add(8).readPointer(), found = '';
        for(var o = 0; o < 0x300 && !found; o += 8){
          try{ var q = T.add(o).readPointer(); if(q.compare(ptr(0x10000)) < 0) continue; var st = q.readUtf8String(60); if(st && st.indexOf('blue/') === 0) found = o.toString(16) + ':' + q.readUtf8String(110); }catch(e){}
        }
        if(!seen[H]){ seen[H] = 1; log('ITEM app=' + args[0] + ' H=' + H + ' T=' + T + ' ' + found); }
      }catch(e){ log('ITEM err ' + e); }
    }});
    return log('items: gancho puesto');
  }
  if(c === 'tstr'){   // tstr <T>...: cadenas apuntadas desde un objeto (itemtype)
    a.slice(1).forEach(function(t){
      var T = ptr(t), out = [];
      for(var o = 0; o < 0x200; o += 8){
        try{ var q = T.add(o).readPointer(); if(q.compare(ptr(0x10000)) < 0) continue; var st = q.readUtf8String(100);
          if(st && st.length > 5 && /^[ -~]+$/.test(st)) out.push(o.toString(16) + '=' + st); }catch(e){}
      }
      log('TSTR ' + t + ': ' + out.join(' ; '));
    });
    return;
  }
  if(c === 'rutas'){   // engancha [vtable_item+0x10] (devuelve la ruta del grafo del item) y registra lo que devuelve
    var hooked = {};
    Interceptor.attach(A(0x3737d40), {onEnter: function(args){
      try{
        var H = args[1], vt = H.readPointer(), fn = vt.add(0x10).readPointer();
        if(hooked[fn]) return; hooked[fn] = 1;
        log('ITEMVT vt=' + vt.sub(base) + ' fn=' + fn.sub(base));
        Interceptor.attach(fn, {onEnter: function(a){ this.h = a[0]; this.sx = a[1].toInt32() & 0xff; }, onLeave: function(r){
          try{ var sp = r, s0 = ''; var cap = sp.add(0xf).readU8();
            s0 = cap ? sp.readPointer().readUtf8String(120) : sp.readUtf8String(15);
            log('RUTA vt=' + vt.sub(base) + ' item=' + this.h + ' sexo=' + this.sx + ' -> ' + s0); }catch(e){ log('RUTA err ' + e); }
        }});
      }catch(e){ log('rutas err ' + e); }
    }});
    return log('rutas: gancho puesto');
  }
  if(c === 'clipswap' || c === 'cliprest'){   // clipswap [paquete]: apunta +0x80 de cada clip tpp registrado a su versión humana (work/rda_clips_humanos.bin); cliprest: restaura
    var fBus2 = new NativeFunction(A(0x180b870), 'pointer', ['pointer', 'pointer']);
    if(c === 'cliprest'){ pend.push(function(){ var nr = 0; Object.keys(CLIPSAV).forEach(function(k){ ptr(k).add(0x80).writePointer(CLIPSAV[k]); nr++; }); CLIPSAV = {}; log('cliprest: ' + nr + ' clips restaurados'); }); return; }
    var pq = l.trim().substring(9).trim() || 'C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/rda_clips_humanos.bin';
    if(!CLIPBLOB){ var ab = File.readAllBytes(pq); CLIPBLOB = Memory.alloc(ab.byteLength); CLIPBLOB.writeByteArray(ab); keep.push(CLIPBLOB); log('clipswap: paquete leído ' + ab.byteLength + ' B'); }
    var BL = CLIPBLOB;
    pend.push(function(){
      var n = BL.add(4).readU32(), p = 8, ok = 0, ya = 0, noreg = 0, mal = 0;
      for(var i = 0; i < n; i++){
        var lr = BL.add(p).readU16(); p += 2; var rt = BL.add(p).readUtf8String(lr); p += lr;
        var off = BL.add(p).readU32(), ln = BL.add(p + 4).readU32(); p += 8; var data = BL.add(p); p += ln;
        var sl = fBus2(A(0x8de3ae8), Memory.allocUtf8String(rt)); if(sl.isNull()){ noreg++; continue; }
        var obj = sl.readPointer(), cur = obj.add(0x80).readPointer(), nq = data.add(off);
        if(cur.add(8).readU32() !== 0xac10ac10 || nq.add(8).readU32() !== 0xac10ac10 || cur.readU32() !== nq.readU32()){ mal++; continue; }
        if(CLIPSAV[obj.toString()]){ ya++; continue; }
        CLIPSAV[obj.toString()] = cur; obj.add(0x80).writePointer(nq); ok++;
      }
      log('clipswap: ' + ok + ' cambiados, ' + ya + ' ya cambiados, ' + noreg + ' no registrados, ' + mal + ' incoherentes de ' + n);
    });
    return;
  }
  if(c === 'clip'){   // clip <ruta>: busca el clip en el registro del motor (0x180b870 sobre la tabla 0x8de3ae8) y localiza los campos que apuntan a sus datos ACL
    var rutaC = l.trim().substring(5).trim(), sC = Memory.allocUtf8String(rutaC); keep.push(sC);
    var fBus = new NativeFunction(A(0x180b870), 'pointer', ['pointer', 'pointer']);
    pend.push(function(){
      var slot = fBus(A(0x8de3ae8), sC); log('clip ' + rutaC + ' slot=' + slot);
      if(slot.isNull()) return log('clip: NO registrado');
      var obj = slot.readPointer(); log('clip obj=' + obj + ' fmt(+70,+74,+78)=' + obj.add(0x70).readU32() + ',' + obj.add(0x74).readU32() + ',' + obj.add(0x78).readU32());
      log(hexdump(obj, { length: 0x100, ansi: false }));
      for(var o = 0; o < 0x100; o += 8){
        try{ var q = obj.add(o).readPointer(); if(q.compare(ptr('0x10000')) < 0) continue; if(!Process.findRangeByAddress(q)) continue;
          var tag = q.add(8).readU32(); if(tag === 0xac10ac10) log('  F=0x' + o.toString(16) + ': ACL en q=' + q + ' size=' + q.readU32() + ' hash=' + q.add(4).readU32() + ' hdr=' + hexdump(q.add(8), { length: 16, header: false, ansi: false }).split('\n')[0]);
        }catch(e){} }
    });
    return;
  }
  if(c === 'tabla'){   // volcado de las ranuras de equipo montadas en la apariencia actual (A+0xc0+idx*0x28) y su cabecera
    if(!P) return log('primero: localizar');
    var Ap = P.add(0xa88).readPointer(), outs = [];
    for(var i = 0; i <= 32; i++){
      try{ var e = Ap.add(0xc0 + i * 0x28), sp = e.add(0xf).readU8() ? e.readPointer().readUtf8String(100) : e.readUtf8String(15);
        if(sp) outs.push(i + '=' + sp + ' T=' + e.add(0x10).readPointer()); }catch(x){}
    }
    log('TABLA tipo=' + P.add(0x200).readS32() + ' A=' + Ap + ' b99=' + Ap.add(0x99).readU8() + ' n_piezas=' + Ap.add(0x18).readU32() + ' :: ' + outs.join(' ; '));
    return;
  }
  if(c === 'cabeza2'){   // monta la cabeza humana sobre la apariencia ACTUAL [P+0xa88] (item de cabeza del jugador con la ruta cambiada en su vtable)
    if(!P) return log('primero: localizar');
    var ruta = l.trim().substring(8).trim() || 'blue/graph objects/gear/g_rda_amppilothead_01_cau_m.mgraphobject';
    var rp = Memory.allocUtf8String(ruta); keep.push(rp);
    var fIt = new NativeFunction(A(0x28d3de0), 'pointer', ['pointer', 'pointer']);
    var fMt = new NativeFunction(A(0x3737d40), 'void', ['pointer', 'pointer', 'int']);
    var fFin = new NativeFunction(A(0x3737ff0), 'void', ['pointer']);
    var fLoad = new NativeFunction(A(0x36f2bf0), 'void', ['pointer']);
    var vfn = new NativeCallback(function(it, sx, v){ return rp; }, 'pointer', ['pointer', 'uint', 'uint']); keep.push(vfn);
    pend.push(function(){
      var Ap = P.add(0xa88).readPointer(), E = P.add(0x210).readPointer(), hi = Memory.alloc(4); keep.push(hi); hi.writeS32(16);
      var item = fIt(E, hi); log('cabeza2: A=' + Ap + ' E=' + E + ' item=' + item);
      if(item.isNull()) return log('cabeza2: sin item de cabeza');
      var ov = item.readPointer(), hv = Memory.alloc(8 * 66); keep.push(hv);
      Memory.copy(hv, ov.sub(8), 8 * 66); hv.add(8 * 3).writePointer(vfn);
      var n48 = item.add(0x48).readU32(); item.add(0x48).writeU32(0);
      item.writePointer(hv.add(8));
      try{ fMt(Ap, item, 0); fFin(Ap); }catch(e){ log('cabeza2 err ' + e); }
      item.writePointer(ov); item.add(0x48).writeU32(n48);
      log('cabeza2: montado en A; cargando piezas'); try{ fLoad(Ap); }catch(e){ log('cabeza2 load err ' + e); }
    });
    return;
  }
  if(c === 'piezas2'){   // entradas de piezas de la apariencia actual: [A+0x10]+0x10 + i*0xf0, cuenta en A+0x18
    if(!P) return log('primero: localizar');
    var A2 = P.add(0xa88).readPointer(), cnt = A2.add(0x18).readU32(), base0 = A2.add(0x10).readPointer().add(0x10), res = [];
    for(var i2 = 0; i2 < cnt && i2 < 40; i2++){
      var en = base0.add(i2 * 0xf0), nm = '';
      try{ nm = en.add(0xf).readU8() ? en.readPointer().readUtf8String(70) : en.readUtf8String(15); }catch(x){}
      res.push(i2 + ':' + nm + ' d0=' + en.add(0xd0).readU8() + ' d2=' + en.add(0xd2).readU8() + ' a4=' + en.add(0xa4).readU32());
    }
    log('PIEZAS tipo=' + P.add(0x200).readS32() + ' A=' + A2 + ' n=' + cnt + ' :: ' + res.join(' | '));
    return;
  }
  if(c === 'cabeza3' || c === 'cabeza0'){   // cabeza3: vtable del item cambiada de forma persistente; cabeza0: restaura
    if(!P) return log('primero: localizar');
    if(c === 'cabeza0'){ pend.push(function(){ if(G.item){ G.item.writePointer(G.ov); G.item.add(0x48).writeU32(G.n48); log('cabeza0: restaurado'); } }); return; }
    var G = (typeof G3 !== 'undefined') ? G3 : (G3 = {});
    var rutaN = l.trim().substring(8).trim() || 'blue/graph objects/gear/g_rda_amppilothead_01_cau_m.mgraphobject';
    if(!G.buf){ G.buf = Memory.alloc(300); keep.push(G.buf); }
    G.buf.writeUtf8String(rutaN); var rp3 = G.buf; log('cabeza3 ruta=' + rutaN);
    var fIt3 = new NativeFunction(A(0x28d3de0), 'pointer', ['pointer', 'pointer']);
    var fMt3 = new NativeFunction(A(0x3737d40), 'void', ['pointer', 'pointer', 'int']);
    var fFin3 = new NativeFunction(A(0x3737ff0), 'void', ['pointer']);
    var fLoad3 = new NativeFunction(A(0x36f2bf0), 'void', ['pointer']);
    var vfn3 = new NativeCallback(function(it, sx, v){ return rp3; }, 'pointer', ['pointer', 'uint', 'uint']); keep.push(vfn3);
    pend.push(function(){
      var Ap = P.add(0xa88).readPointer(), E = P.add(0x210).readPointer(), hi = Memory.alloc(4); keep.push(hi); hi.writeS32(16);
      var item = fIt3(E, hi); if(item.isNull()) return log('cabeza3: sin item');
      if(!G.item){ G.item = item; G.ov = item.readPointer(); G.n48 = item.add(0x48).readU32();
        var mb = Process.enumerateModules()[0], cur = G.ov;
        if(cur.compare(mb.base) < 0 || cur.compare(mb.base.add(mb.size)) >= 0){   // vtable fuera del exe: viene de un script descargado; copiar la de otro item (ranura 14)
          var h14 = Memory.alloc(4); keep.push(h14); h14.writeS32(14); var it14 = fIt3(E, h14);
          if(!it14.isNull()){ G.ov = it14.readPointer(); G.n48 = it14.add(0x48).readU32(); log('cabeza3: vtable original recuperada de la ranura 14 n48=' + G.n48); } }
        G.hv = Memory.alloc(8 * 66); keep.push(G.hv); Memory.copy(G.hv, G.ov.sub(8), 8 * 66); G.hv.add(8 * 3).writePointer(vfn3); }
      item.add(0x48).writeU32(0); item.writePointer(G.hv.add(8));
      try{ fMt3(Ap, item, 0); fFin3(Ap); fLoad3(Ap); log('cabeza3: montada en A=' + Ap + ' (vtable persistente)'); }catch(e){ log('cabeza3 err ' + e); }
    });
    return;
  }
  if(c === 'expr'){   // alta de piezas del perfil Na'vi en la apariencia actual: 0x36f09d0(A, {ptr lista, cuenta}) y carga 0x36f2bf0(A)
    if(!P) return log('primero: localizar');
    var rs2 = l.trim().substring(5).split('|').map(function(x){ return x.trim(); }).filter(function(x){ return x; });
    if(!rs2.length) rs2 = ['blue/graph objects/gear/p_eyeexpression.mgraphobject'];
    var arr = Memory.alloc(16 * rs2.length), hdr = Memory.alloc(16); keep.push(arr); keep.push(hdr);
    rs2.forEach(function(r, i){ setStr(arr.add(16 * i), r); });
    hdr.writePointer(arr); hdr.add(8).writeU32(rs2.length); hdr.add(12).writeU32(rs2.length);
    var fAlta = new NativeFunction(A(0x36f09d0), 'void', ['pointer', 'pointer']), fL2 = new NativeFunction(A(0x36f2bf0), 'void', ['pointer']);
    pend.push(function(){ var Ap = P.add(0xa88).readPointer(); try{ fAlta(Ap, hdr); fL2(Ap); log('expr: alta ' + rs2.join(',') + ' en A=' + Ap + ' n=' + Ap.add(0x18).readU32()); }catch(e){ log('expr err ' + e); } });
    return;
  }
  if(c === 'marca'){ return log('MARCA ' + a.slice(1).join(' ')); }
  if(c === 'trazar'){   // traza de alta/baja/carga de piezas con sus rutas
    function cs(p){ try{ return p.readUtf8String(110); }catch(e){ return '?'; } }
    [[0x36f0b50, 2, 'REG'], [0x37fe9c0, 1, 'DEL'], [0x3818d40, 2, 'g3818d40'], [0x3818500, 2, 'g3818500'], [0x38173f0, 2, 'g38173f0'], [0x36f0ce0, 3, 'tex36f0ce0']].forEach(function(x){
      try{ Interceptor.attach(A(x[0]), {onEnter: function(args){ log('TR ' + x[2] + ' ' + cs(args[x[1]])); }}); }catch(e){ log('no gancho ' + x[2]); }
    });
    [[0x36f09d0, 'altaPiezas'], [0x3817e60, '3817e60'], [0x3737ff0, '3737ff0'], [0x36f2bf0, 'cargaPiezas'], [0x381b510, 'montaje'], [0x4207320, 'montador'], [0x41fb430, 'custom41fb430'], [0x3737d40, 'equipo3737d40']].forEach(function(x){
      try{ Interceptor.attach(A(x[0]), {onEnter: function(args){ log('TR ' + x[1]); }}); }catch(e){ log('no gancho ' + x[1]); }
    });
    return log('trazar: ganchos puestos');
  }
  if(c === 'vts'){   // vtables de los items de las ranuras 0..20 del jugador (RVA) para identificar clases; 'vts fix' copia la de la ranura 18 (pelo, personalizacion) a la 16
    if(!P) return log('primero: localizar');
    var fI = new NativeFunction(A(0x28d3de0), 'pointer', ['pointer', 'pointer']), Ev = P.add(0x210).readPointer(), outv = [];
    for(var si = 0; si <= 20; si++){ var hh = Memory.alloc(4); hh.writeS32(si); var it = fI(Ev, hh); if(!it.isNull()){ var vv = it.readPointer(); outv.push(si + ':' + (vv.compare(base) >= 0 && vv.compare(base.add(0xa000000)) < 0 ? vv.sub(base).toString(16) : 'HEAP' + vv) + ' n48=' + it.add(0x48).readU32()); } }
    log('VTS ' + outv.join(' | '));
    if(a[1] === 'fix'){ var h16 = Memory.alloc(4); h16.writeS32(16); var h18 = Memory.alloc(4); h18.writeS32(18); var i16 = fI(Ev, h16), i18 = fI(Ev, h18);
      if(!i16.isNull() && !i18.isNull()){ i16.writePointer(i18.readPointer()); log('vts: vtable de la ranura 16 = la de la 18 (' + i18.readPointer().sub(base).toString(16) + ')'); } }
    return;
  }
  if(c === 'rva'){ return log('rva ' + a[1] + ': ' + hexdump(A(parseInt(a[1])), {length: parseInt(a[2]), ansi: false})); }
  if(c === 'mem'){ try{ return log('mem ' + a[1] + ': ' + hexdump(ptr(a[1]), {length: parseInt(a[2]), ansi: false})); }catch(e){ return log('ERR ' + e); } }
  if(c === 'piezas'){   // piezas <ruta>|<ruta>...: lista myAdditionalGraphObjects del perfil 6 (entradas de 16 B = cadenas del motor)
    var rs = l.trim().substring(6).split('|').map(function(x){ return x.trim(); }), lst = Memory.alloc(16 * Math.max(rs.length, 1)); keep.push(lst);
    rs.forEach(function(r, i){ setStr(lst.add(16 * i), r); });
    var q = ajustes().add(8 + 6 * 0x280); q.add(0x30).writePointer(lst); q.add(0x38).writeU32(rs.length); q.add(0x3c).writeU32(rs.length);
    return log('piezas perfil 6: ' + rs.length);
  }
  if(c === 'grafo'){   // grafo <ruta>: myGraphObject del perfil 6
    setStr(ajustes().add(8 + 6 * 0x280 + 0x260), l.trim().substring(6).trim()); return log('grafo perfil 6 = ' + l.trim().substring(6).trim());
  }
  if(c === 'tabla6'){   // tabla6 mount|solo: entrada 6 de la tabla de SetCharacterType -> 0x3819ff5 (monta) o 0x3819ffd
    var e = A(0x381a03c); Memory.protect(e, 4, 'rwx'); e.writeS32((a[1] === 'mount' ? 0x3819ff5 : 0x3819ffd) - 0x2d6a4b0 * 0 - 0); return log('tabla6 ' + a[1]);
  }
  if(c === 'rda'){ setStr(ajustes().add(8 + 6 * 0x280 + 0x260), 'blue/graph objects/character/rda_amp_pilot_01_m.mgraphobject'); a = ['tipo', '6']; c = 'tipo'; }
  else if(c === 'navi!'){ a = ['tipo', '1']; c = 'tipo'; } else if(c === 'polilla'){ a = ['tipo', '2']; c = 'tipo'; }
  if(c === 'montar'){ if(!P) return log('primero: localizar'); var fM = new NativeFunction(A(0x381b510), 'void', ['pointer']); pend.push(function(){ fM(P); log('montaje llamado a mano'); }); return; }
  if(!P) return log('primero: localizar');
  try{
    if(c === 'tipo'){ var n = parseInt(a[1], 10), b = Memory.alloc(4); keep.push(b); b.writeS32(n); pend.push(function(){ fTipo(P, b); log('SetCharacterType(' + n + ') -> +0x200=' + P.add(0x200).readS32()); }); }
    else if(c === 'estado'){ log('estado tipo=' + P.add(0x200).readS32() + ' 9d0=' + P.add(0x9d0).readPointer() + ' a88=' + P.add(0xa88).readPointer()); }
    else if(c === 'piel'){   // pone texturas de cabeza humana en el perfil actual y las aplica a la apariencia
      var pf = perfil(), d = 'blue/baked/characterart/npc/human/head/male/hmn_head_01_m/textures/hmn_head_01_m_';
      setStr(pf.add(0x1f0), d + 'd.dds'); setStr(pf.add(0x200), d + 'n.dds'); setStr(pf.add(0x210), d + 'm.dds');
      var idx = a[1] ? parseInt(a[1], 10) : 0;
      pend.push(function(){ fTex(P.add(0xa88).readPointer(), idx); log('piel aplicada idx=' + idx); }); }
    else log('orden desconocida');
  }catch(e){ log('ERROR ' + e); }
}
setInterval(function(){
  var s = ''; try{ s = File.readAllText(CMD); }catch(e){ return; }
  if(s && s.trim()){ try{ var g = new File(CMD, 'w'); g.close(); }catch(e){} s.split('\n').forEach(orden); }
}, 1000);
log('frida_vivo activo'); send('frida_vivo activo');
