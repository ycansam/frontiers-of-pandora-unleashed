"""Cruza work/anim_teclas.txt (teclas pulsadas) y work/anim_marcas.txt con los .anim que abre el juego (modloader_log.txt).
Uso: python -I tools/anim_analiza.py [juego_dir]  ->  work/anim_sesion.md (acciones deducidas y clips nuevos por tramo)."""
import re, sys, os
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work')
G = sys.argv[1] if len(sys.argv) > 1 else r'C:\Program Files (x86)\Steam\steamapps\common\AFOP'
ce, ct = map(int, open(os.path.join(W, 'anim_calib.txt')).read().split()[:2])
clips = []   # (epoch_ms, ruta)
for l in open(os.path.join(G, 'modloader_log.txt'), encoding='utf8', errors='replace'):
    m = re.match(r'\[t=(\d+)\] (\S+\.anim)$', l.strip())
    if m: clips.append((ce + int(m.group(1)) - ct, m.group(2).split('/')[-1]))
teclas = [(int(a), b.strip()) for a, b in (l.split('\t') for l in open(os.path.join(W, 'anim_teclas.txt')) if '\t' in l)]
def accion(s):
    k = set(s.split('+')) if s != '-' else set()
    mov = k & set('WASD'); a = []
    if 'Espacio' in k: a.append('saltar')
    if 'Ctrl' in k: a.append('agachar')
    if 'RMB' in k: a.append('apuntar')
    if 'LMB' in k and 'RMB' in k: a.append('disparar')
    if mov: a.append(('esprintar' if 'Shift' in k else 'mover') + ':' + ''.join(sorted(mov)))
    return '+'.join(a) or ('quieto' if not k else 'otra:' + s)
seg, prev = [], None
for t, s in teclas[1:]:
    acc = accion(s)
    if acc != prev: seg.append([t, acc, s]); prev = acc
seg.append([teclas[-1][0] + 1500, 'fin', '-'])
vistos, out = set(), ['# Sesión de animaciones del jugador Na\'vi (deducida de teclas)\n']
for i in range(len(seg) - 1):
    t0, t1 = seg[i][0], seg[i + 1][0]
    nuevos = [c for e, c in clips if t0 - 300 <= e < t1 + 400 and c not in vistos]
    vistos.update(nuevos)
    out.append(f'- {(t0 - teclas[0][0]) / 1000:7.1f}s {seg[i][1]:<22} ({(t1 - t0) / 1000:.1f}s) teclas={seg[i][2]}  clips nuevos: {len(nuevos)}')
    if nuevos: out.append('    ' + ', '.join(nuevos))
res = {}
for e, c in clips:
    if e >= teclas[0][0] - 500: res.setdefault(c, e)
out.append(f'\nTotal clips abiertos durante la sesión: {len(res)}')
open(os.path.join(W, 'anim_sesion.md'), 'w', encoding='utf8').write('\n'.join(out))
print('\n'.join(out))
