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
var keep = [], pend = [], P = null, parcheado = null;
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
