"""Bucle de pruebas del motor RDA sin reiniciar el juego.
  python -I tools/rda.py estado quieto|andar|correr|esprintar|apuntar|salto|lado   fuerza ese estado en el juego abierto
  python -I tools/rda.py ciclo | normal        guion de 31 s / modo del ini
  python -I tools/rda.py congelar 0|1|2        0 normal, 1 fija la ultima pose del motor, 2 el motor no escribe nada
  python -I tools/rda.py recargar              regenera las animaciones (rda_motor_flujos.py) y el juego las recarga en caliente
  python -I tools/rda.py foto [nombre]         captura la ventana y recorta el personaje
  python -I tools/rda.py hoja                  recorre los estados y monta work/capturas/hoja.png
  python -I tools/rda.py aplicar               compila rda_mod.dll y el juego abierto la recarga (codigo, parches, paquetes, [rda])
  python -I tools/rda.py instalar              solo si cambia la base afopkit.c y el usuario ha cerrado el juego
  python -I tools/rda.py log                   ultimas lineas del motor"""
from __future__ import annotations
import os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"; LIVE = WORK / "rda_live.txt"; CAPS = WORK / "capturas"
JUEGO = Path(r"C:\Program Files (x86)\Steam\steamapps\common\AFOP")
ESTADOS = {"quieto": {}, "andar": {"v": 1.5}, "correr": {"v": 4.0}, "esprintar": {"v": 7.0}, "apuntar": {"apuntar": 1},
           "lado": {"apuntar": 1, "v": 1.5, "angulo": 90}, "salto": {"aire": 1, "sube": 1}}


def leer() -> dict:
    if not LIVE.exists():
        return {"modo": "ini", "recargar": "0"}
    return dict(l.split("=", 1) for l in LIVE.read_text().split() if "=" in l)


def escribir(d: dict) -> None:
    tmp = LIVE.with_suffix(".tmp"); tmp.write_text("".join(f"{k}={v}\n" for k, v in d.items()))
    for _ in range(50):
        try:
            os.replace(tmp, LIVE); return
        except PermissionError:
            time.sleep(0.02)


def poner(modo: str, extra: dict | None = None) -> None:
    escribir({"modo": modo, "recargar": leer().get("recargar", "0"), **(extra or {})})


def foto(nombre: str) -> Path:
    from PIL import Image
    CAPS.mkdir(exist_ok=True); full = CAPS / f"{nombre}_full.png"; out = CAPS / f"{nombre}.png"
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "tools" / "captura.ps1"), "-Salida", str(full)], check=True, capture_output=True)
    im = Image.open(full); w, h = im.size
    im.crop((int(w * .27), int(h * .30), int(w * .65), h)).save(out)
    return out


def hoja() -> Path:
    from PIL import Image, ImageDraw
    fotos = []
    for nombre, e in ESTADOS.items():
        poner("manual", e); time.sleep(3.5); fotos.append((nombre, Image.open(foto(nombre))))
    poner("ini")
    w, h = fotos[0][1].size; m = Image.new("RGB", (w * 4, h * 2))
    for i, (n, im) in enumerate(fotos):
        m.paste(im, ((i % 4) * w, (i // 4) * h)); ImageDraw.Draw(m).text(((i % 4) * w + 12, (i // 4) * h + 12), n, fill=(255, 255, 0))
    out = CAPS / "hoja.png"; m.save(out)
    return out


def abierto() -> bool:
    return b"afop.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq afop.exe"], capture_output=True).stdout


def aplicar() -> None:
    """Compila rda_mod.dll: el juego abierto la recarga solo (codigo, parches, paquetes, flujos y [rda]). Nunca cierra el juego."""
    subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "kit.py"), "rt", "mod"], check=True)


def instalar() -> None:
    """Solo cuando cambia la BASE (afopkit.c). Con el juego cerrado POR EL USUARIO; conserva [rda]. No cierra nada."""
    if abierto():
        print("el juego esta abierto: no se cierra. Pide al usuario que lo cierre antes de instalar la base."); return
    ini = JUEGO / "afopkit.ini"; texto = ini.read_text(errors="replace")
    i = texto.find("[rda]"); rda = texto[i:] if i >= 0 else (WORK / "rda_seccion.ini").read_text()
    (WORK / "rda_seccion.ini").write_text(rda)
    for paso in ("build", "install"):
        subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "kit.py"), "rt", paso], check=True)
    t = ini.read_text(errors="replace")
    if "[rda]" not in t:
        ini.write_text(t.rstrip() + chr(10) * 2 + rda)
    print("base instalada")


def main() -> None:
    a = sys.argv[1:]
    if not a:
        print(__doc__); return
    if a[0] == "estado" and len(a) > 1 and a[1] in ESTADOS:
        poner("manual", ESTADOS[a[1]]); print("estado", a[1])
    elif a[0] in ("ciclo", "normal"):
        poner("ciclo" if a[0] == "ciclo" else "ini"); print(a[0])
    elif a[0] == "congelar" and len(a) > 1 and a[1] in ("0", "1", "2"):
        d = leer(); d["congelar"] = a[1]; escribir(d); print("congelar", a[1])
    elif a[0] == "recargar":
        subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "rda_motor_flujos.py")], check=True, capture_output=True)
        d = leer(); d["recargar"] = str(int(d.get("recargar", "0")) + 1); escribir(d); print("animaciones regeneradas; recarga pedida")
    elif a[0] == "foto":
        print(foto(a[1] if len(a) > 1 else "foto"))
    elif a[0] == "hoja":
        print(hoja())
    elif a[0] == "aplicar":
        aplicar()
    elif a[0] == "instalar":
        instalar()
    elif a[0] == "log":
        lineas = (JUEGO / "afopkit_log.txt").read_text(errors="replace").splitlines()
        print("\n".join([l for l in lineas if l.startswith(("motor:", "rda: clips"))][-8:]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
