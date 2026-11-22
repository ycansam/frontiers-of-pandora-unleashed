// Jugador con grafo de NPC: el motor lee componentes de agente que el jugador no tiene (puntero nulo + desplazamiento).
// 1) 0x36f355c (lee [[obj+0x28]+0x690]): salta a la salida del propio código (0x36f35ad).
// 2) Resto de lecturas `mov reg,[mem]` a dirección < 0x10000: el registro destino pasa a 0 y se salta la instrucción.
// Todo se registra en work/salta_nulo.txt. Tope de 300 saltos.
var Z = Memory.alloc(0x6000), B = Process.getModuleByName('afop.exe').base, log = new File('C:/Users/yeray/Documents/Proyectos/avatar-fop-mod/work/salta_nulo.txt', 'w'), n = 0;
var R64 = { eax:'rax', ebx:'rbx', ecx:'rcx', edx:'rdx', esi:'rsi', edi:'rdi', ebp:'rbp', esp:'rsp' };
function L(s){ log.write(s + '\n'); log.flush(); }
Process.setExceptionHandler(function(d){
  try{
    var rva = d.address.sub(B).toInt32(), c = d.context;
    if(rva === 0x36f355c && c.rcx.isNull()){ c.rip = B.add(0x36f35ad); L('#' + (++n) + ' especifico 36f355c'); return true; }
    if(rva === 0x1c75493 && c.rax.isNull()){ c.rsi.add(0x740).writePointer(Z); c.rax = Z; L('#' + (++n) + ' 1c75493: [rsi+0x740] -> bloque de ceros'); return true; }
    if(d.type === 'access-violation' && d.memory && d.memory.operation === 'read' && d.memory.address.compare(ptr('0x10000')) < 0 && n < 3000){
      var ins = Instruction.parse(d.address), op = ins.operands;
      if(/^mov(zx|sx|sxd)?$/.test(ins.mnemonic) && op.length === 2 && op[0].type === 'reg' && op[1].type === 'mem'){
        var r = op[0].value; r = R64[r] || r; if(/^r(ax|bx|cx|dx|si|di|bp)$|^r(8|9|1[0-5])$/.test(r)){
          c[r] = ptr(0); c.rip = d.address.add(ins.size); L('#' + (++n) + ' generico afop+0x' + rva.toString(16) + ' ' + ins.toString() + ' -> ' + r + '=0'); return true; } }
      L('SIN REGLA afop+0x' + rva.toString(16) + ' ' + ins.toString() + ' addr=' + d.memory.address);
    } else L('EXC afop+0x' + rva.toString(16) + ' ' + d.type + ' ' + (d.memory ? d.memory.operation + '@' + d.memory.address : '-'));
  }catch(e){ L('err ' + e); }
  return false;
});
send('salta_nulo v2 activo');
