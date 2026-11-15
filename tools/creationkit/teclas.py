"""Entrada al juego: enfoca la ventana de afop.exe y envía teclas por código de escaneo (SendInput)."""
import ctypes
import time
from ctypes import wintypes

U = ctypes.windll.user32
KEYUP, SCAN = 0x2, 0x8
ESCANEO = {"enter": 0x1C, "space": 0x39, "esc": 0x01, "up": 0x48, "down": 0x50, "left": 0x4B, "right": 0x4D,
           "tab": 0x0F, "e": 0x12, "f": 0x21}
EXTENDIDAS = {"up", "down", "left", "right"}


class _KI(ctypes.Structure):
    _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class _IN(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("ki", _KI), ("pad", ctypes.c_byte * 32)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def ventana_juego() -> int:
    """Handle de la ventana (clase AFOPClass) o 0."""
    return U.FindWindowW("AFOPClass", None) or 0


def enfocar(hwnd: int) -> bool:
    """Trae la ventana al frente (truco Alt + AttachThreadInput) y comprueba que lo logra."""
    U.ShowWindow(hwnd, 9)
    fg = U.GetForegroundWindow()
    hilo_fg = U.GetWindowThreadProcessId(fg, None)
    hilo_yo = ctypes.windll.kernel32.GetCurrentThreadId()
    U.keybd_event(0x12, 0, 0, 0)  # Alt: desbloquea SetForegroundWindow
    U.AttachThreadInput(hilo_yo, hilo_fg, True)
    U.SetForegroundWindow(hwnd)
    U.AttachThreadInput(hilo_yo, hilo_fg, False)
    U.keybd_event(0x12, 0, KEYUP, 0)
    time.sleep(0.3)
    return U.GetForegroundWindow() == hwnd


def pulsar(tecla: str, mantener: float = 0.12) -> None:
    code = ESCANEO[tecla]
    ext = 0x1 if tecla in EXTENDIDAS else 0
    for flags in (SCAN | ext, SCAN | ext | KEYUP):
        entrada = _IN(type=1)
        entrada.ki = _KI(0, code, flags, 0, 0)
        U.SendInput(1, ctypes.byref(entrada), ctypes.sizeof(_IN))
        time.sleep(mantener)
