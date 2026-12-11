"""Visor 3D del motor de pose en el navegador (solo escucha en 127.0.0.1). Ctrl+C para parar.
  python -I tools/sim/servidor.py [puerto]        (por defecto 8765 o el siguiente libre)"""
from __future__ import annotations
import sys, threading, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import juego, paquete, repetir, simulacion  # noqa: E402,E401

ESTATICOS = {"/": ("visor.html", "text/html; charset=utf-8"), "/visor.js": ("visor.js", "text/javascript; charset=utf-8"),
             "/dibujo3d.js": ("dibujo3d.js", "text/javascript; charset=utf-8"), "/jugar": ("jugar.html", "text/html; charset=utf-8"),
             "/comparar": ("comparar.html", "text/html; charset=utf-8")}
CERROJO = threading.Lock()


class Peticion(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _enviar(self, codigo, tipo, datos: bytes):
        self.send_response(codigo); self.send_header("Content-Type", tipo); self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(datos)

    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path in ESTATICOS:
                f, tipo = ESTATICOS[u.path]; return self._enviar(200, tipo, (AQUI / f).read_bytes())
            if u.path == "/malla":
                with CERROJO: return self._enviar(200, "application/octet-stream", paquete.de_malla())
            if u.path == "/grabar":
                repetir.grabar(float(q.get("s", 30))); return self._enviar(200, "text/plain", b"grabando")
            if u.path == "/repeticion":
                with CERROJO: return self._enviar(200, "application/json", repetir.preparar())
            if u.path == "/foto":
                return self._enviar(200, "image/jpeg", repetir.foto(int(q.get("i", 0))))
            if u.path == "/pose":
                with CERROJO: return self._enviar(200, "application/octet-stream", repetir.pose(int(q.get("i", 0))))
            if u.path == "/vivo":
                with CERROJO: return self._enviar(200, "application/octet-stream", juego.paso(int(q.get("k", 0)), int(q.get("n", 1)), float(q.get("g", 0)), q.get("r") == "1", q.get("m") != "0"))
            if u.path == "/sim":
                estado = q.get("estado", "quieto")
                if estado not in simulacion.NOMBRES: return self._enviar(400, "text/plain", b"estado desconocido")
                extra = {k: float(q[k]) for k in ("v", "pitch", "angulo", "apuntar") if k in q}
                with CERROJO: return self._enviar(200, "application/octet-stream", paquete.de_simulacion(estado, int(q.get("arma", 1)) & 3, extra))
            self._enviar(404, "text/plain", b"no existe")
        except Exception as e:  # el error se ve en el visor en vez de cortar la conexion
            traceback.print_exc(); self._enviar(500, "text/plain; charset=utf-8", repr(e).encode())


def main() -> None:
    primero = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    ThreadingHTTPServer.allow_reuse_address = False               # en Windows reutilizar permitiria pisar un puerto ocupado
    for puerto in range(primero, primero + 20):
        try: srv = ThreadingHTTPServer(("127.0.0.1", puerto), Peticion); break
        except OSError: continue
    else: raise SystemExit("no hay puerto libre")
    print(f"visor en http://127.0.0.1:{puerto}/  (Ctrl+C para parar)", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass


if __name__ == "__main__":
    main()
