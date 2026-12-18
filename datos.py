"""
datos.py  almacenamiento persistente de TurnoClin

Guarda en una base SQLite los pacientes registrados y la agenda de turnos, de modo que
sobreviven al cierre del programa. Prolog sigue siendo el motor que razona. Esta capa solo
recuerda los datos entre una ejecucion y la siguiente.

Ubicacion de la base
    carpeta datos/turnoclin.db, o la ruta de la variable de entorno TURNOCLIN_DB

Nota de privacidad
    El archivo contiene datos personales (nombre, DNI, telefono). En un producto real iria
    en un servidor con acceso restringido, copias de respaldo y cifrado.

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  ninguna, usa sqlite3 que ya viene con Python
"""
import os
import re
import sqlite3
import threading
import unicodedata
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
OBRAS_SOCIALES = ["osde", "swiss", "pami", "particular"]

_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ'\- ]{2,60}$")
_DNI = re.compile(r"^\d{7,8}$")
_TEL = re.compile(r"^[\d +()\-]{6,20}$")


class DatoInvalido(ValueError):
    """El dato ingresado no es valido. El mensaje se puede mostrar al usuario"""


def normalizar_dni(texto: str) -> str:
    """Acepta 30.123.456 o 30123456 y devuelve solo los digitos"""
    return re.sub(r"[.\s]", "", str(texto or ""))


def limpiar_nombre(texto: str) -> str:
    n = " ".join(str(texto or "").split())
    if not _NOMBRE.match(n) or len(n.split()) < 2:
        raise DatoInvalido("Escribí tu nombre y apellido completos, solo con letras.")
    return " ".join(p[:1].upper() + p[1:].lower() if p.islower() or p.isupper() else p for p in n.split())


def sin_tildes(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")


class Almacen:
    def __init__(self, ruta=None):
        ruta = Path(ruta or os.environ.get("TURNOCLIN_DB") or BASE / "datos" / "turnoclin.db")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(ruta, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        with self._lock, self._db:
            self._db.executescript("""
                CREATE TABLE IF NOT EXISTS pacientes (
                    id TEXT PRIMARY KEY,
                    dni TEXT UNIQUE NOT NULL,
                    nombre TEXT NOT NULL,
                    obra_social TEXT NOT NULL,
                    telefono TEXT,
                    creado TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS turnos (
                    id INTEGER PRIMARY KEY,
                    pac TEXT NOT NULL, prof TEXT NOT NULL, pr TEXT NOT NULL,
                    dia TEXT NOT NULL, ini INTEGER NOT NULL,
                    sala TEXT, equipo TEXT, estado TEXT NOT NULL);
            """)

    # -- pacientes ------------------------------------------------------
    def es_nuevo(self) -> bool:
        with self._lock:
            return self._db.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0] == 0

    def pacientes(self):
        with self._lock:
            return [dict(r) for r in self._db.execute("SELECT * FROM pacientes ORDER BY id")]

    def por_dni(self, dni):
        with self._lock:
            r = self._db.execute("SELECT * FROM pacientes WHERE dni = ?", (normalizar_dni(dni),)).fetchone()
        return dict(r) if r else None

    def agregar(self, id_, dni, nombre, obra_social, telefono=""):
        with self._lock, self._db:
            self._db.execute("INSERT INTO pacientes VALUES (?,?,?,?,?,?)",
                             (id_, dni, nombre, obra_social, telefono or "", datetime.now().isoformat(timespec="seconds")))

    def proximo_id(self) -> str:
        with self._lock:
            filas = [r[0] for r in self._db.execute("SELECT id FROM pacientes")]
        n = max([int(re.sub(r"\D", "", i) or 0) for i in filas] + [0]) + 1
        return f"p{n:02d}"

    # -- turnos ---------------------------------------------------------
    def turnos(self):
        with self._lock:
            return [dict(r) for r in self._db.execute("SELECT * FROM turnos ORDER BY id")]

    def guardar_turnos(self, lista):
        """Reemplaza la agenda guardada por la agenda actual del motor"""
        filas = [(t["id"], t["pac"], t["prof"], t["pr"], t["dia"], t["ini"], t["sala"], t["equipo"], t["estado"])
                 for t in lista]
        with self._lock, self._db:
            self._db.execute("DELETE FROM turnos")
            self._db.executemany("INSERT INTO turnos VALUES (?,?,?,?,?,?,?,?,?)", filas)
