"""Índice (tamaño, hash) del bloque ACL de cada .anim extraído -> nombres. Uso: python -I tools/anim_indice.py  (escribe work/anim_hash.json)
y, si existe work/clips_mem.txt, cuántos clips de la memoria se identifican."""
import os, re, json, struct, collections
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work')
idx = collections.defaultdict(list)
for dp, _, fs in os.walk(os.path.join(R, 'originals')):
    for f in fs:
        if not f.lower().endswith('.anim'): continue
        d = open(os.path.join(dp, f), 'rb').read()
        for m in re.finditer(b'\x10\xac\x10\xac', d):
            if m.start() >= 8:
                sz, h = struct.unpack_from('<II', d, m.start() - 8)
                idx[f'{sz}:{h}'].append(f[:-5]); break
json.dump(idx, open(os.path.join(R, 'anim_hash.json'), 'w'))
print('clips indexados', len(idx))
mem = os.path.join(R, 'clips_mem.txt')
if os.path.exists(mem):
    L = [l.split('\t') for l in open(mem) if l.count('\t') >= 2]
    hit = [l for l in L if f'{l[1]}:{l[2]}' in idx]
    print('memoria', len(L), 'identificados', len(hit))
    pref = collections.Counter(idx[f'{l[1]}:{l[2]}'][0].split('_')[0].lower() for l in hit)
    print(pref.most_common(12))
