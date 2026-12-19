"""
engine.py  puente entre Python y SWI-Prolog para TurnoClin

Requisitos (instalar una sola vez)
    1. SWI-Prolog 9.x instalado y en el PATH   https://www.swi-prolog.org/Download.html
       En Windows conviene la version de 64 bits si Python es de 64 bits
    2. python -m pip install -r requirements.txt   (pyswip, streamlit, matplotlib, networkx)
    3. Para regenerar los diagramas (opcional) el programa Graphviz (comando dot)

Maquina de Turing
    turing.py se usa en los bordes y nunca dentro del backtracking, porque cuesta O(n^2)
    por comparacion. agendar() valida con ella el rango de cada turno y verificar() repite
    con ella la deteccion de choques de la agenda final, como segunda comprobacion
    independiente de la que hace Prolog.

Decision de diseno
    PySwip no es seguro entre hilos, y Streamlit ejecuta cada sesion en un hilo
    distinto. Por eso TODAS las llamadas a Prolog pasan por un unico hilo
    trabajador (ThreadPoolExecutor de un solo worker). Asi el motor Prolog
    vive y se usa siempre desde el mismo hilo.
"""
import itertools
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pyswip import Prolog

import datos
import turing

BASE = Path(__file__).resolve().parent
DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes"]

# Solo se aceptan atomos simples. Evita inyectar codigo Prolog en las consultas
_ATOMO = re.compile(r"^[a-z][a-z0-9_]*$")


def atomo(x) -> str:
    s = str(x)
    if not _ATOMO.match(s):
        raise ValueError(f"atomo invalido {s!r}")
    return s


def hhmm(minutos: int) -> str:
    """Minutos desde medianoche a texto de hora, por ejemplo 630 -> 10.30"""
    return f"{minutos // 60:02d}.{minutos % 60:02d}"


class TurnoClin:
    def __init__(self, archivo: Path = BASE / "turnoclin.pl", almacen=None):
        """Con almacen, los pacientes y la agenda se guardan y se recuperan entre ejecuciones"""
        self._ex = ThreadPoolExecutor(max_workers=1)
        self._ex.submit(self._iniciar, archivo).result()
        self.almacen = almacen
        self._nombres = {}      # nombre completo con tildes, solo para mostrar

    # -- infraestructura ------------------------------------------------
    def _iniciar(self, archivo: Path):
        self._p = Prolog()
        self._p.consult(archivo.as_posix())

    def _consulta(self, goal: str, todas=False):
        """Ejecuta una consulta en el hilo del motor y devuelve una lista de soluciones"""
        def tarea():
            if todas:
                return list(self._p.query(goal))
            return list(self._p.query(goal, maxresult=1))
        return self._ex.submit(tarea).result()

    def _una(self, goal: str):
        r = self._consulta(goal)
        return r[0] if r else None

    # -- datos del dominio ----------------------------------------------
    def profesionales(self):
        r = self._consulta("profesional(I,N,E)", todas=True)
        return [{"id": x["I"], "nombre": x["N"], "esp": x["E"]} for x in r]

    def pacientes(self):
        r = self._consulta("paciente(I,N,O)", todas=True)
        return [{"id": x["I"], "nombre": self._nombres.get(x["I"], x["N"]), "os": x["O"]} for x in r]

    # -- registro y persistencia ---------------------------------------
    def _alta_en_prolog(self, id_, nombre, os):
        # En Prolog el nombre va sin tildes (ver nota de codificacion). El nombre real se guarda aparte
        nombre_p = datos.sin_tildes(nombre).replace("\\", "").replace("'", "")
        self._una(f"assertz(paciente({atomo(id_)},'{nombre_p}',{atomo(os)}))")
        self._nombres[id_] = nombre

    def registrar_paciente(self, nombre, dni, os, telefono=""):
        """Da de alta un paciente nuevo. Lanza DatoInvalido si algo no es valido o el DNI ya existe"""
        nombre = datos.limpiar_nombre(nombre)
        dni = datos.normalizar_dni(dni)
        if not datos._DNI.match(dni):
            raise datos.DatoInvalido("El DNI debe tener 7 u 8 números.")
        if os not in datos.OBRAS_SOCIALES:
            raise datos.DatoInvalido("Elegí una obra social de la lista.")
        telefono = " ".join(str(telefono or "").split())
        if telefono and not datos._TEL.match(telefono):
            raise datos.DatoInvalido("El teléfono no parece válido.")
        if self.almacen is None:
            raise RuntimeError("el motor no tiene almacen")
        if self.almacen.por_dni(dni):
            raise datos.DatoInvalido("Ese DNI ya está registrado. Ingresá con tu DNI.")
        id_ = self.almacen.proximo_id()
        self.almacen.agregar(id_, dni, nombre, os, telefono)
        self._alta_en_prolog(id_, nombre, os)
        return {"id": id_, "nombre": nombre, "os": os}

    def paciente_por_dni(self, dni):
        """Busca un paciente registrado. Devuelve None si el DNI no existe"""
        f = self.almacen.por_dni(dni) if self.almacen else None
        return {"id": f["id"], "nombre": f["nombre"], "os": f["obra_social"]} if f else None

    def cargar(self):
        """Recupera de la base los pacientes registrados y la agenda guardada"""
        existentes = {p["id"] for p in self.pacientes()}
        for f in self.almacen.pacientes():
            if f["id"] not in existentes:
                self._alta_en_prolog(f["id"], f["nombre"], f["obra_social"])
            else:
                self._nombres[f["id"]] = f["nombre"]
        for t in self.almacen.turnos():
            self._una(f"restaurar({int(t['id'])},{atomo(t['pac'])},{atomo(t['prof'])},{atomo(t['pr'])},"
                      f"{atomo(t['dia'])},{int(t['ini'])},{atomo(t['sala'])},{atomo(t['equipo'])},{atomo(t['estado'])})")

    def _guardar(self):
        if self.almacen is not None:
            self.almacen.guardar_turnos(self.turnos())

    def practicas(self):
        r = self._consulta("practica(I,N,E,D,S,Q)", todas=True)
        return [{"id": x["I"], "esp": x["E"], "dur": x["D"], "sala": x["S"], "equipo": x["Q"]} for x in r]

    def sedes(self):
        return [x["I"] for x in self._consulta("sede(I,_)", todas=True)]

    def distancias(self):
        r = self._consulta("dist(A,B,M)", todas=True)
        return [(x["A"], x["B"], x["M"]) for x in r]

    def horarios(self):
        """Devuelve {profesional: {dia: (desde, hasta)}} a partir de horario/4"""
        out = {}
        for x in self._consulta("horario(P,Dias,D,H)", todas=True):
            for dia in x["Dias"]:
                out.setdefault(x["P"], {})[dia] = (x["D"], x["H"])
        return out

    def rota(self, prof):
        r = self._una(f"rota({atomo(prof)},L)")
        return r["L"] if r else []

    def profes_que_atienden(self, pr):
        r = self._consulta(f"puede_atender(P,{atomo(pr)})", todas=True)
        return [x["P"] for x in r]

    def cubre(self, pac, pr) -> bool:
        return self._una(f"cubre({atomo(pac)},{atomo(pr)})") is not None

    # -- turnos ---------------------------------------------------------
    def proponer(self, pac, pr, dias=None, n=5):
        dias = dias or DIAS
        lista = ",".join(atomo(d) for d in dias)
        r = self._una(f"proponer({atomo(pac)},{atomo(pr)},[{lista}],{int(n)},Ops)")
        return [{"prof": o[0], "dia": o[1], "ini": o[2]} for o in (r["Ops"] if r else [])]

    def _tiempos(self):
        """Duracion de cada practica y minutos de limpieza, leidos una vez de Prolog"""
        if not hasattr(self, "_dur"):
            self._dur = {p["id"]: p["dur"] for p in self.practicas()}
            self._limpieza = self._una("limpieza(L)")["L"]
            self._base = self._una("inicio_jornada(B)")["B"]
        return self._dur, self._limpieza

    def agendar(self, pac, prof, pr, dia, ini):
        """Intenta dar el turno. Devuelve {"ok": True, ...} o {"ok": False, "motivo": ...}.
        Antes de consultar a Prolog, la maquina de Turing controla que el horario caiga en una franja
        de 5 minutos y que el rango tenga sentido. Si no, rechaza con el motivo horario_invalido"""
        dur, _ = self._tiempos()
        ini = int(ini)
        if ini % turing.PASO or not turing.rango_valido(ini, ini + dur[atomo(pr)], base=min(self._base, ini)):
            return {"ok": False, "motivo": "horario_invalido"}
        r = self._una(f"agendar({atomo(pac)},{atomo(prof)},{atomo(pr)},{atomo(dia)},{ini},Res)")
        res = r["Res"]
        if res[0] == "ok":
            self._guardar()
            return {"ok": True, "id": res[1], "sala": res[2], "equipo": res[3]}
        return {"ok": False, "motivo": res[1]}

    def motivo(self, pac, prof, pr, dia, ini):
        r = self._una(f"rechazo({atomo(pac)},{atomo(prof)},{atomo(pr)},{atomo(dia)},{int(ini)},M)")
        return r["M"] if r else None

    def cambiar_estado(self, id_turno, evento):
        r = self._una(f"cambiar_estado({int(id_turno)},{atomo(evento)},N)")
        self._guardar()
        return r["N"] if r else None

    def turnos(self):
        r = self._una("lista_turnos(L)")
        claves = ["id", "pac", "prof", "pr", "dia", "ini", "sala", "equipo", "estado"]
        return [dict(zip(claves, fila)) for fila in r["L"]]

    def verificar(self, con_mt=True):
        """Verificador polinomial. Devuelve conflictos y violaciones y el tiempo en segundos.
        Con con_mt=True repite la deteccion de choques con la maquina de Turing y agrega la
        clave "mt" con {"coincide", "pares", "segundos"}"""
        t0 = time.perf_counter()
        r = self._una("verificar(Res)")
        dt = time.perf_counter() - t0
        conf, viol = r["Res"]
        out = {"conflictos": conf, "violaciones": viol, "segundos": dt}
        if con_mt:
            out["mt"] = self._choques_mt(conf)
        return out

    def _choques_mt(self, conflictos_prolog):
        """Mismos choques que conflicto/3 de Prolog, pero decididos por la maquina de Turing.
        Solo se comparan los pares que comparten dia y algun recurso, no todos contra todos"""
        t0 = time.perf_counter()
        dur, limp = self._tiempos()
        ts = [t for t in self.turnos() if t["estado"] not in ("cancelado", "ausente")]
        hallados, pares = set(), 0
        for a, b in itertools.combinations(sorted(ts, key=lambda t: t["id"]), 2):
            if a["dia"] != b["dia"]:
                continue
            ra, rb = a["ini"] + dur[a["pr"]], b["ini"] + dur[b["pr"]]
            comparten = [("profesional", a["prof"], a["ini"], ra, b["ini"], rb) if a["prof"] == b["prof"] else None,
                         ("paciente", a["pac"], a["ini"], ra, b["ini"], rb) if a["pac"] == b["pac"] else None,
                         ("sala", a["sala"], a["ini"], ra + limp, b["ini"], rb + limp) if a["sala"] == b["sala"] else None,
                         ("equipo", a["equipo"], a["ini"], ra + limp, b["ini"], rb + limp)
                         if a["equipo"] == b["equipo"] and a["equipo"] != "ninguno" else None]
            for c in comparten:
                if c is None:
                    continue
                pares += 1
                tipo, quien, i1, f1, i2, f2 = c
                if turing.turnos_se_solapan(i1, f1, i2, f2):
                    hallados.add((a["id"], b["id"], tipo, quien))
        prolog = {(c[0], c[1], c[2][0], c[2][1]) for c in conflictos_prolog}
        return {"coincide": hallados == prolog, "pares": pares, "segundos": time.perf_counter() - t0}

    def reiniciar(self):
        self._una("reiniciar")
        self._guardar()

    # -- lote (backtracking) -------------------------------------------
    def lote(self, pedidos, dias=None, limite=200000, validar=True):
        """Acomoda una lista de pedidos [(paciente, practica)] sin que ninguno choque.

        Con validar=True (lo normal) primero se detectan los pedidos que no tienen ningun horario
        posible ni solos, por ejemplo por falta de cobertura. Si hay alguno, no se busca nada y el
        resultado es estado "imposible" con la lista en "imposibles".
        Con validar=False se usa el backtracking directo, que sirve para medirlo.
        """
        dias = dias or DIAS
        ped = ",".join(f"[{atomo(p)},{atomo(q)}]" for p, q in pedidos)
        lista = ",".join(atomo(d) for d in dias)
        t0 = time.perf_counter()
        pred = "lote_validado" if validar else "lote"
        r = self._una(f"{pred}([{ped}],[{lista}],{int(limite)},Res)")
        dt = time.perf_counter() - t0
        estado, ids, nodos = r["Res"]
        self._guardar()
        if estado == "imposible":
            imp = [{"pac": p, "pr": q, "motivo": m} for p, q, m in ids]
            return {"estado": estado, "ids": [], "imposibles": imp, "nodos": nodos, "segundos": dt}
        return {"estado": estado, "ids": ids, "nodos": nodos, "segundos": dt}

    # -- sedes (TSP) ----------------------------------------------------
    def mejor_ruta(self, origen, sedes):
        lista = ",".join(atomo(s) for s in sedes)
        t0 = time.perf_counter()
        r = self._una(f"mejor_ruta({atomo(origen)},[{lista}],Ruta,Costo)")
        dt = time.perf_counter() - t0
        return {"ruta": r["Ruta"], "costo": r["Costo"], "segundos": dt}
