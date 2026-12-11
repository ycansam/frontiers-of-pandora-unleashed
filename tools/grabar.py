"""Graba la ventana del juego (fotogramas recortados al personaje) y las teclas pulsadas en cada uno; monta hojas de contacto.
Uso: python -I tools/grabar.py [segundos=40] [fps=8] [carpeta=work/grab] [titulo de ventana]   -> carpeta/f0000.jpg ... + teclas.txt + hoja_NN.jpg (20 fotogramas por hoja)
Solo lee teclas (GetAsyncKeyState); no envia ninguna."""
import ctypes, sys, time
from ctypes import wintypes
from pathlib import Path
from PIL import Image, ImageDraw, ImageGrab

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 40
fps = float(sys.argv[2]) if len(sys.argv) > 2 else 8
out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parent.parent / "work" / "grab"
out.mkdir(parents=True, exist_ok=True)
for f in out.glob("*.jpg"):
    f.unlink()
u = ctypes.windll.user32
u.SetProcessDPIAware()
TITULO = sys.argv[4] if len(sys.argv) > 4 else "Avatar: Frontiers of Pandora™"      # tambien vale la ventana de Avatar: The Game
hwnd = u.FindWindowW(None, TITULO)
if not hwnd:
    raise SystemExit("ventana del juego no encontrada")
KEYS = {"W": 0x57, "A": 0x41, "S": 0x53, "D": 0x44, "SH": 0x10, "AL": 0x12, "CT": 0x11, "SP": 0x20, "RM": 0x02, "LM": 0x01, "E": 0x45, "C": 0x43}
def keys():
    return "".join(k + " " for k, vk in KEYS.items() if u.GetAsyncKeyState(vk) & 0x8000) or "-"
class P(ctypes.Structure): _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
w0 = time.time()
while u.GetForegroundWindow() != hwnd and time.time() - w0 < 900:      # espera a que el juego tenga el foco
    time.sleep(0.2)
time.sleep(0.5)                                                        # el recorte se mide con la ventana ya delante (puede estar minimizada)
rc = wintypes.RECT(); u.GetClientRect(hwnd, ctypes.byref(rc)); p = P(0, 0); u.ClientToScreen(hwnd, ctypes.byref(p))
box = (p.x, p.y, p.x + rc.right, p.y + rc.bottom)
W, H = rc.right, rc.bottom
crop = (int(W * .28), int(H * .30), int(W * .72), int(H * .98))
t0 = time.time(); n = 0; log = []; horas = []
while n < secs * fps and time.time() - t0 < 900:                      # segundos de juego en primer plano, no de reloj
    t = time.time()
    if u.GetForegroundWindow() != hwnd:                                # fotogramas sin foco (terminal) se descartan
        time.sleep(0.1); continue
    k = keys()
    im = ImageGrab.grab(bbox=box, all_screens=True).crop(crop).resize((340, 340))
    im.save(out / f"f{n:04d}.jpg", quality=80)
    log.append(f"{n:04d} t={t - t0:6.2f} {k}")
    n += 1; horas.append(f"{t:.3f}")
    time.sleep(max(0, 1 / fps - (time.time() - t)))
(out / "horas.txt").write_text("\n".join(horas), encoding="utf8")
(out / "teclas.txt").write_text("\n".join(log), encoding="utf8")
per = 20; cols = 5
for s in range(0, n, per):
    ch = range(s, min(n, s + per)); rows = (len(ch) + cols - 1) // cols
    sh = Image.new("RGB", (cols * 340, rows * 358), "black"); d = ImageDraw.Draw(sh)
    for j, i in enumerate(ch):
        x, y = (j % cols) * 340, (j // cols) * 358
        sh.paste(Image.open(out / f"f{i:04d}.jpg"), (x, y + 18)); d.text((x + 3, y + 3), log[i][:44], fill="yellow")
    sh.save(out / f"hoja_{s // per:02d}.jpg", quality=80)
print(n, "fotogramas en", out)
