"""Secuencia GUIADA POR VOZ (voz es-ES) + grabacion de la ventana del juego, idéntica para Na'vi y RDA: cada fotograma queda etiquetado con su accion.
Uso: python -I tools/guion_grabar.py <carpeta> [fps=15]  -> <carpeta>/f*.jpg, teclas.txt (n t accion teclas), cues/NN_accion.jpg (hoja por accion, 20 fotogramas repartidos).
El usuario solo obedece la voz. Solo lee teclas; no envia ninguna."""
import ctypes, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path
from PIL import Image, ImageDraw, ImageGrab

GUION = [  # (segundos, texto hablado / etiqueta)
    (4, "Quieto"), (5, "Alt y W: andar"), (5, "W solo: trote"), (5, "Shift y W: correr"), (3, "Parar, quieto"),
    (5, "Gira la cámara hacia atrás y pulsa W"), (3, "Parar"), (3, "A: paso lateral izquierdo"), (3, "D: paso lateral derecho"),
    (3, "S: retroceder"), (4, "W y A: diagonal"), (4, "W y D: diagonal"), (3, "Parar"),
    (3, "Espacio: salto parado"), (4, "Mantén Espacio y suelta: salto cargado"), (5, "Shift, W y Espacio: salto corriendo"), (3, "Parar"),
    (4, "Control: agachado quieto"), (5, "Control y W: andar agachado"), (3, "Suelta W: parar agachado"), (3, "Levántate"),
    (4, "Clic derecho: apuntar quieto"), (3, "Apuntando, W"), (3, "Apuntando, A"), (3, "Apuntando, D"), (3, "Apuntando, S"), (3, "Suelta el clic, quieto"),
]
fps = float(sys.argv[2]) if len(sys.argv) > 2 else 15
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for f in list(out.glob("*.jpg")) + list((out / "cues").glob("*.jpg")) if (out / "cues").exists() else out.glob("*.jpg"):
    f.unlink()
(out / "cues").mkdir(exist_ok=True)
u = ctypes.windll.user32; u.SetProcessDPIAware()
hwnd = u.FindWindowW(None, "Avatar: Frontiers of Pandora™")
if not hwnd:
    raise SystemExit("ventana del juego no encontrada")
KEYS = {"W": 0x57, "A": 0x41, "S": 0x53, "D": 0x44, "SH": 0x10, "AL": 0x12, "CT": 0x11, "SP": 0x20, "RM": 0x02, "LM": 0x01}
def keys(): return "".join(k + " " for k, vk in KEYS.items() if u.GetAsyncKeyState(vk) & 0x8000) or "-"
class P(ctypes.Structure): _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
rc = wintypes.RECT(); u.GetClientRect(hwnd, ctypes.byref(rc)); p = P(0, 0); u.ClientToScreen(hwnd, ctypes.byref(p))
box = (p.x, p.y, p.x + rc.right, p.y + rc.bottom); W, H = rc.right, rc.bottom
crop = (int(W * .28), int(H * .30), int(W * .72), int(H * .98))
def decir(t):
    ps = ("Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          "$s.SelectVoice('Microsoft Helena Desktop'); $s.Rate=1; $s.Speak('%s')" % t.replace("'", ""))
    subprocess.Popen(["powershell", "-NoProfile", "-Command", ps], creationflags=0x08000000)
w0 = time.time()
while u.GetForegroundWindow() != hwnd and time.time() - w0 < 30: time.sleep(0.2)
decir("Preparados. Empieza en tres segundos"); time.sleep(4.5)
t0 = time.time(); n = 0; log = []; cue_frames = {}
ini = 0.0
for ci, (dur, txt) in enumerate(GUION):
    decir(txt)
    fin = ini + dur
    while time.time() - t0 < fin:
        t = time.time()
        if u.GetForegroundWindow() == hwnd:
            im = ImageGrab.grab(bbox=box, all_screens=True).crop(crop).resize((340, 340))
            im.save(out / f"f{n:04d}.jpg", quality=80)
            log.append(f"{n:04d} t={t - t0:6.2f} [{ci:02d} {txt}] {keys()}"); cue_frames.setdefault(ci, []).append(n); n += 1
        time.sleep(max(0, 1 / fps - (time.time() - t)))
    ini = fin
(out / "teclas.txt").write_text("\n".join(log), encoding="utf8")
for ci, fr in cue_frames.items():
    if not fr: continue
    sel = [fr[int(i * (len(fr) - 1) / 19)] for i in range(20)] if len(fr) > 20 else fr
    sh = Image.new("RGB", (5 * 340, ((len(sel) + 4) // 5) * 358), "black"); d = ImageDraw.Draw(sh)
    for j, i in enumerate(sel):
        x, y = (j % 5) * 340, (j // 5) * 358
        sh.paste(Image.open(out / f"f{i:04d}.jpg"), (x, y + 18)); d.text((x + 3, y + 3), log[i][:52], fill="yellow")
    sh.save(out / "cues" / f"{ci:02d}_{GUION[ci][1][:28].replace(' ', '_').replace(':', '').replace(',', '')}.jpg", quality=80)
print(n, "fotogramas;", len(cue_frames), "acciones en", out)
