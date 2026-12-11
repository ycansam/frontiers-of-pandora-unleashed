"""Control de animaciones del soldado SIN Frida (mismo criterio que tools/rda_piloto_vivo.js): escribe desde fuera las
variables del animsys que en un NPC pone la IA. Solo lee teclas con la ventana del juego delante.
  python -I tools/rda_piloto_ext.py <tabla> <jugador>     (direcciones en hex; registro: work/piloto_ext.txt)"""
from __future__ import annotations
import ctypes as C, math, struct, sys, time
from ctypes import wintypes as W
from pathlib import Path

REGISTRO = Path(__file__).resolve().parent.parent / "work" / "piloto_ext.txt"
REPOSO = REGISTRO.with_name("piloto_reposo.txt")   # estado de pie quieto: 0 relajado, 1 alerta, 2 combate
k, u = C.WinDLL("kernel32"), C.WinDLL("user32")
k.OpenProcess.restype = W.HANDLE; u.GetForegroundWindow.restype = W.HWND
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
k.WriteProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
u.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]


class Juego:
    def __init__(self, tabla: int, jugador: int):
        import subprocess
        s = subprocess.run(["tasklist", "/FI", "IMAGENAME eq afop.exe", "/NH", "/FO", "CSV"], capture_output=True, text=True).stdout
        if "afop.exe" not in s:
            sys.exit("el juego no esta abierto")
        self.pid = int(s.split('","')[1])
        self.h = k.OpenProcess(0x0400 | 0x0010 | 0x0020 | 0x0008 | 0x00100000, False, self.pid)
        self.jugador = jugador
        self.arr = struct.unpack("<Q", self.leer(tabla + 0x98, 8))[0]
        tipo = lambda i: struct.unpack("<H", self.leer(self.arr + i * 0x20 + 0x1e, 2))[0] & 0xfff
        if (tipo(6), tipo(18)) != (2, 3):
            sys.exit("la tabla no es la del soldado")

    def leer(self, d: int, n: int) -> bytes:
        b = C.create_string_buffer(n)
        if not k.ReadProcessMemory(self.h, d, b, n, None):
            raise OSError(f"no se lee {d:#x}")
        return b.raw

    def poner(self, var: int, fmt: str, *v) -> None:
        d = struct.pack(fmt, *v)
        k.WriteProcessMemory(self.h, self.arr + var * 0x20, d, len(d), None)

    def delante(self) -> bool:
        pid = W.DWORD()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), C.byref(pid))
        return pid.value == self.pid

    def vivo(self) -> bool:
        return k.WaitForSingleObject(self.h, 0) == 0x102


class Piloto:
    def __init__(self, j: Juego):
        self.j = j
        self.hist: list[tuple[float, float, float]] = []
        self.desv = self.est_mem = self.hasta = self.ang_mem = 0.0
        self.lado = self.agachado = self.c_antes = self.andaba = False
        self.arr_hasta = self.par_hasta = self.ang_arranque = 0.0
        self.vmax, self.t = 3.8, time.monotonic()

    def desvio(self, ahora: float) -> float:
        m = struct.unpack("<16f", self.j.leer(self.j.jugador + 0x40, 64))
        x, z = m[12], m[14]
        self.hist = [h for h in self.hist + [(ahora, x, z)] if ahora - h[0] <= 0.2]
        dx, dz = x - self.hist[0][1], z - self.hist[0][2]
        if dx * dx + dz * dz >= 0.04:
            self.desv = round(math.degrees(math.atan2(dx * m[0] + dz * m[2], dx * m[8] + dz * m[10])))
        return self.desv

    def paso(self) -> str:
        j, ahora = self.j, time.monotonic()
        activo = j.delante()
        tecla = lambda vk: activo and bool(u.GetAsyncKeyState(vk) & 0x8000)
        spd = struct.unpack("<f", j.leer(j.arr + 5 * 0x20, 4))[0]
        w, a, s, d = tecla(0x57), tecla(0x41), tecla(0x53), tecla(0x44)
        x, y = d - a, w - s
        ang_teclas = 0 if not x and not y else round(math.degrees(math.atan2(x, y)))
        apunta, c, mov = tecla(0x02), tecla(0x43), spd > 0.2
        if c and not self.c_antes:
            self.agachado = not self.agachado
        self.c_antes = c
        st, ang = 0, 0
        if not apunta:
            est = 2 if spd >= 4 else 0
        elif not mov:
            est = 2
        elif ang_teclas == 0:
            est = 1
        else:
            est, st, ang = 2, 1, ang_teclas
        dv = self.desvio(ahora) if mov else 0
        if not mov:
            self.hist, self.desv = [], 0
        self.lado = mov and not apunta and abs(dv) > (12 if self.lado else 22)
        if self.lado:
            est, st, ang = 2, 1, dv
        dt, self.t = min(ahora - self.t, 0.05), ahora
        if est >= self.est_mem or apunta:                       # subir al instante; bajar parado y pasado 0,7 s
            self.est_mem, self.hasta = est, ahora + 0.7
        elif not mov and ahora > self.hasta:
            self.est_mem = est
        est = int(self.est_mem)
        if not mov and not apunta and REPOSO.exists():
            est = int(REPOSO.read_text().strip() or est)
        giro = (ang - self.ang_mem + 540) % 360 - 180           # por el camino corto, a 420 grados/s
        self.ang_mem = (self.ang_mem + max(-420 * dt, min(420 * dt, giro)) + 540) % 360 - 180
        ang = self.ang_mem
        j.poner(6, "<i", est); j.poner(8, "<i", 1 if not mov and self.agachado else 0)
        j.poner(15, "<B", st); j.poner(18, "<f", -ang); j.poner(23, "<B", int(apunta))
        anda = w or a or s or d                                 # arranque y parada como los NPC
        if anda and not self.andaba:
            self.arr_hasta, self.par_hasta, self.ang_arranque, self.vmax = ahora + 0.9, 0.0, ang_teclas, 3.8
        if not anda and self.andaba:
            self.par_hasta, self.arr_hasta = ahora + 0.9, 0.0
        self.andaba = anda
        if anda and spd > 1:
            self.vmax = min(spd, 5.7)
        arranca = ahora < self.arr_hasta and not apunta
        para = ahora < self.par_hasta and not apunta and self.vmax > 2
        j.poner(9, "<f", -self.ang_arranque if arranca else 0); j.poner(22, "<f", 3.8 if arranca else 0)
        j.poner(30, "<f", self.vmax if para else 0); j.poner(48, "<f", 2.8 if para else 0)
        for var in (44, 59, 81):
            j.poner(var, "<i", -1)                              # sin orden
        j.poner(35, "<f", 0.0); j.poner(40, "<f", 5.3)
        if not apunta and not mov:
            j.poner(0, "<3f", 0, 0, 1); j.poner(4, "<3f", 0, 0, 1)
        return f"spd={spd:.2f} estado={est} strafe={st} ang={ang:.0f} desvio={dv}"


def main() -> None:
    C.windll.kernel32.CreateMutexW(None, False, "avatar-fop-rda-piloto")
    if C.windll.kernel32.GetLastError() == 183:
        return
    p = Piloto(Juego(int(sys.argv[1], 16), int(sys.argv[2], 16)))
    ultimo = 0.0
    C.windll.winmm.timeBeginPeriod(1)
    with REGISTRO.open("w", encoding="utf-8") as f:
        try:
            while p.j.vivo():
                estado = p.paso()
                if time.monotonic() - ultimo > 1:
                    ultimo = time.monotonic(); f.write(estado + "\n"); f.flush()
                time.sleep(0.012)
        except OSError as e:
            f.write(f"fin: {e}\n")


if __name__ == "__main__":
    main()
