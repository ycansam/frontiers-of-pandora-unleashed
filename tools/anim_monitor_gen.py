"""Genera work/anim_monitor.js con los rangos de memoria de los clips identificados (work/clips_mem.txt + work/anim_hash.json).
Filtro opcional por prefijo de nombre: python -I tools/anim_monitor_gen.py [prefijo,...]; guarda work/anim_rangos.json (índice -> nombre)."""
import os, json, sys
T = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(T, '..', 'work')
idx = json.load(open(os.path.join(R, 'anim_hash.json'))); pref = tuple(p.lower() for p in sys.argv[1].split(',')) if len(sys.argv) > 1 else ()
rang, nom = [], []
for l in open(os.path.join(R, 'clips_mem.txt')):
    p = l.rstrip('\n').split('\t')
    if len(p) < 3: continue
    n = idx.get(f'{p[1]}:{p[2]}')
    if not n or (pref and not n[0].lower().startswith(pref)): continue
    rang.append([p[0], int(p[1])]); nom.append(n[0])
open(os.path.join(R, 'anim_monitor.js'), 'w', encoding='utf8').write(open(os.path.join(T, 'anim_monitor.js.tpl'), encoding='utf8').read().replace('__RANGOS__', json.dumps(rang)))
json.dump(nom, open(os.path.join(R, 'anim_rangos.json'), 'w'))
print(len(rang), 'rangos')
