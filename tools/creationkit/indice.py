"""Índice de TODO lo extraído (work/originals) en SQLite con búsqueda de texto completo: work/indice.db.
Guarda, por archivo, solo sus palabras distintas (identificadores, rutas, nombres; sin números ni geometría).
Es incremental: solo indexa lo nuevo o cambiado. Las búsquedas son instantáneas y no hace falta volver a extraer."""
import re
import sqlite3
from pathlib import Path

from .config import Config
from .log import get

_WORD = re.compile(rb"[A-Za-z_][A-Za-z0-9_]{2,60}")
_MAX = 4_000_000  # bytes leídos por archivo


def words_of(data: bytes) -> str:
    """Palabras distintas de un archivo (texto, binjuice con NUL o binario con cadenas)."""
    found = {w.decode("latin-1").lower() for w in _WORD.findall(data[:_MAX].replace(b"\0", b" "))}
    return " ".join(sorted(found))


class Indice:
    def __init__(self, config: Config):
        self._c = config
        self._root = config.work / "originals"
        self._db = config.work / "indice.db"

    def _con(self) -> sqlite3.Connection:
        con = sqlite3.connect(self._db)
        con.executescript("""
            CREATE TABLE IF NOT EXISTS archivos(id INTEGER PRIMARY KEY, asset TEXT UNIQUE, ext TEXT, size INTEGER, mtime REAL);
            CREATE INDEX IF NOT EXISTS ix_ext ON archivos(ext);
            CREATE VIRTUAL TABLE IF NOT EXISTS contenido USING fts5(texto, content='', contentless_delete=1,
                detail='none', tokenize="unicode61 tokenchars '_'");""")
        return con

    def add(self, con: sqlite3.Connection, path: Path) -> None:
        asset = path.relative_to(self._root).as_posix()
        st = path.stat()
        row = con.execute("SELECT id, size, mtime FROM archivos WHERE asset=?", (asset,)).fetchone()
        if row and row[1] == st.st_size and abs(row[2] - st.st_mtime) < 1:
            return
        if row:
            con.execute("DELETE FROM contenido WHERE rowid=?", (row[0],))
            con.execute("DELETE FROM archivos WHERE id=?", (row[0],))
        cur = con.execute("INSERT INTO archivos(asset, ext, size, mtime) VALUES (?,?,?,?)",
                          (asset, path.suffix.lower(), st.st_size, st.st_mtime))
        con.execute("INSERT INTO contenido(rowid, texto) VALUES (?,?)", (cur.lastrowid, words_of(path.read_bytes())))

    def actualizar(self, rehacer: bool = False) -> int:
        """Indexa lo nuevo o cambiado de work/originals; con `rehacer` borra el índice y empieza de cero."""
        if rehacer and self._db.exists():
            self._db.unlink()
        con = self._con()
        n = 0
        for path in self._root.rglob("*"):
            if path.is_file():
                before = con.total_changes
                self.add(con, path)
                if con.total_changes != before:
                    n += 1
                    if n % 3000 == 0:
                        con.commit()
                        get().info("indexados %d archivos...", n)
        con.commit()
        total = con.execute("SELECT COUNT(*) FROM archivos").fetchone()[0]
        con.close()
        get().ok("índice: %d archivos nuevos o cambiados; %d en total -> %s (%.0f MB)", n, total, self._db,
                 self._db.stat().st_size / 1e6)
        return n

    def agregar(self, path: Path) -> None:
        """Indexa un archivo recién extraído (lo llama `kit get`)."""
        if self._db.exists() and path.is_relative_to(self._root):
            con = self._con()
            self.add(con, path)
            con.commit()
            con.close()

    def buscar(self, terminos: list[str], ext: str = "", limite: int = 40) -> list[tuple[str, int]]:
        if not self._db.exists():
            raise FileNotFoundError("no hay índice: ejecuta 'kit indice build'")
        query = " AND ".join('"%s"%s' % (t.rstrip("*").replace('"', ""), "*" if t.endswith("*") else "") for t in terminos)
        sql = ("SELECT a.asset, a.size FROM contenido c JOIN archivos a ON a.id=c.rowid WHERE contenido MATCH ?"
               + (" AND a.ext=?" if ext else "") + " ORDER BY a.size LIMIT ?")
        con = self._con()
        rows = con.execute(sql, (query, *([ext.lower()] if ext else []), limite)).fetchall()
        con.close()
        return rows

    def contar(self, terminos: list[str], ext: str = "") -> int:
        query = " AND ".join('"%s"' % t.replace('"', "") for t in terminos)
        con = self._con()
        sql = ("SELECT COUNT(*) FROM contenido c JOIN archivos a ON a.id=c.rowid WHERE contenido MATCH ?"
               + (" AND a.ext=?" if ext else ""))
        n = con.execute(sql, (query, *([ext.lower()] if ext else []))).fetchone()[0]
        con.close()
        return n

    def contexto(self, asset: str, termino: str, ancho: int = 70) -> str:
        """Fragmento del archivo alrededor del término (lee el archivo extraído)."""
        data = (self._root / asset).read_bytes()[:_MAX].replace(b"\0", b" ")
        m = re.search(re.escape(termino.rstrip("*")).encode(), data, re.I)
        if not m:
            return ""
        s = data[max(0, m.start() - ancho):m.end() + ancho].decode("latin-1")
        return " ".join(s.split())

    def stats(self) -> list[tuple[str, int]]:
        con = self._con()
        rows = con.execute("SELECT ext, COUNT(*) FROM archivos GROUP BY ext ORDER BY 2 DESC LIMIT 15").fetchall()
        con.close()
        return rows
