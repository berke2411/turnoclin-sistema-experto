"""
tests.py  pruebas automaticas de TurnoClin
Ejecutar con   python tests.py

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  pyswip
    Fuera de Python  SWI-Prolog 9 de 64 bits instalado y en el PATH
"""
import itertools
import random

import bot
import complejidad
import turing
from engine import DIAS, TurnoClin

kb = TurnoClin()
ok = 0


def chequear(cond, nombre):
    global ok
    assert cond, f"FALLA  {nombre}"
    ok += 1
    print(f"ok  {nombre}")


# 1. conexion Python y Prolog tal como pide la consigna
from pyswip import Prolog
p = Prolog()
p.assertz("father(michael,john)")
p.assertz("father(michael,gina)")
chequear(list(p.query("father(michael,X)")) == [{"X": "john"}, {"X": "gina"}], "conexion PySwip de la consigna")

# 2. reglas del sistema experto, un caso por cada motivo de rechazo
kb.reiniciar()
chequear(kb.agendar("p01", "dr_garcia", "consulta_cardio", "lunes", 480)["ok"], "turno valido")
casos = {
    "profesional_ocupado": ("p02", "dr_garcia", "consulta_cardio", "lunes", 480),
    "no_cobertura":        ("p03", "dr_garcia", "ecocardiograma", "lunes", 540),
    "fuera_de_horario":    ("p01", "dr_garcia", "consulta_cardio", "martes", 540),
    "no_especialidad":     ("p01", "dr_sosa", "consulta_cardio", "lunes", 600),
    "paciente_ocupado":    ("p01", "dr_sosa", "consulta_clinica", "lunes", 495),
}
for motivo, args in casos.items():
    chequear(kb.agendar(*args) == {"ok": False, "motivo": motivo}, f"rechazo por {motivo}")

# recurso compartido, un solo ecografo para dos salas
chequear(kb.agendar("p02", "dr_garcia", "ecocardiograma", "lunes", 540)["ok"], "ecocardiograma usa el ecografo")
chequear(kb.agendar("p04", "dra_cruz", "ecografia_abdominal", "lunes", 570)["motivo"] == "sin_equipo", "ecografo compartido genera rechazo")
chequear(kb.agendar("p04", "dra_cruz", "ecografia_abdominal", "lunes", 600)["ok"], "respeta limpieza y entra despues")

# 3. ciclo de vida, AFD de estados
kb.reiniciar()
r = kb.agendar("p01", "dr_garcia", "consulta_cardio", "lunes", 480)
chequear(kb.cambiar_estado(r["id"], "atender") is None, "no se atiende un turno sin confirmar")
chequear(kb.cambiar_estado(r["id"], "confirmar") == "confirmado", "solicitado a confirmado")
chequear(kb.cambiar_estado(r["id"], "cancelar") == "cancelado", "confirmado a cancelado")
chequear(kb.agendar("p02", "dr_garcia", "consulta_cardio", "lunes", 480)["ok"], "un turno cancelado libera el recurso")

# 4. verificador NP, detecta un choque forzado
kb.reiniciar()
kb.agendar("p01", "dr_garcia", "consulta_cardio", "lunes", 480)
chequear(kb.verificar()["conflictos"] == [], "agenda sin choques verifica")
kb._consulta("assertz(turno(99,p02,dr_garcia,consulta_cardio,lunes,495,consultorio_2,ninguno)), assertz(estado(99,solicitado))")
v = kb.verificar()
chequear(len(v["conflictos"]) >= 1, "el verificador encuentra un choque")
kb.reiniciar()

# 5. lote por backtracking
pedidos = [("p01", "sesion_kine")] * 3 + [("p02", "sesion_kine")] * 2
res = kb.lote(pedidos, ["lunes"], 100000)
chequear(res["estado"] == "ok" and kb.verificar()["conflictos"] == [], "lote resuelto y verificado")
kb.reiniciar()
imposible = [(f"p0{i % 8 + 1}", "sesion_kine") for i in range(40)]
res = kb.lote(imposible, ["lunes"], 20000, validar=False)     # backtracking directo
chequear(res["estado"] in ("fallo", "limite") and kb.turnos() == [], "lote imposible no deja turnos a medias")
# un pedido que no tiene solucion por si solo se detecta antes de buscar
kb.reiniciar()
mezcla = [("p01", "sesion_kine"), ("p03", "infiltracion"), ("p02", "consulta_cardio"), ("p06", "ecocardiograma")]
res = kb.lote(mezcla, DIAS)
chequear(res["estado"] == "imposible" and res["nodos"] == 0 and kb.turnos() == [], "pedido sin cobertura se detecta sin buscar ni dejar turnos")
chequear({(x["pac"], x["pr"], x["motivo"]) for x in res["imposibles"]} ==
         {("p03", "infiltracion", "no_cobertura"), ("p06", "ecocardiograma", "no_cobertura")}, "informa cuales pedidos y por que")
# con pedidos que si tienen solucion, el lote se acomoda siempre y sin vueltas
_rng = random.Random(3)
_ok = [(p, q) for p in ("p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08")
       for q in ("consulta_cardio", "consulta_trauma", "sesion_kine", "ecografia_abdominal", "consulta_clinica") if kb.cubre(p, q)]
_todos = True
for _ in range(20):
    kb.reiniciar()
    _r = kb.lote([_rng.choice(_ok) for _ in range(_rng.randint(3, 9))], DIAS)
    _todos = _todos and _r["estado"] == "ok" and _r["nodos"] <= 20 and kb.verificar()["conflictos"] == []
chequear(_todos, "20 lotes de 3 a 9 pedidos con solucion se acomodan sin choques")
kb.reiniciar()

# 6. TSP, Prolog contra fuerza bruta en Python
sedes = ["norte", "sur", "oeste", "este"]
D = {}
for a, b, m in kb.distancias():
    D[(a, b)] = D[(b, a)] = m
mejor = min(D[("central", q[0])] + sum(D[(q[i], q[i + 1])] for i in range(len(q) - 1)) + D[(q[-1], "central")]
            for q in itertools.permutations(sedes))
chequear(kb.mejor_ruta("central", sedes)["costo"] == mejor, "TSP de Prolog coincide con fuerza bruta")

# 7. maquina de Turing contra la definicion
chequear(all(turing.ejecutar(a, b)[0] == (a < b) for a in range(12) for b in range(12)), "MT decide a menor que b")
chequear(turing.turnos_se_solapan(480, 540, 510, 570) and not turing.turnos_se_solapan(480, 510, 510, 540), "MT detecta solapamientos")
chequear([turing.ejecutar(a, b)[1] for a, b in [(1, 2), (3, 5), (5, 3), (4, 4)]] == [10, 44, 58, 70], "MT cuenta los pasos que cita el informe")
chequear(all(turing.ejecutar(a, b, max_pasos=10 ** 9)[1] <= 2 * (a + b + 2) ** 2 for a in range(40) for b in range(40)),
         "MT nunca supera el limite de pasos que usa por defecto")

# 7b. la MT con horarios reales. Las practicas de 45 minutos exigen franjas de 5 minutos
chequear(turing.turnos_se_solapan(480, 525, 510, 540), "MT detecta solapamiento con practica de 45 minutos")
chequear(not turing.turnos_se_solapan(480, 525, 525, 570), "MT no marca choque si un turno empieza cuando otro termina")
chequear(turing.rango_valido(480, 540) and not turing.rango_valido(540, 540) and not turing.rango_valido(540, 480), "MT valida rangos horarios")
chequear(turing.ejecutar(24, 33)[0] and turing.rango_valido(600, 645) and not turing.rango_valido(645, 600), "MT valida un rango a media manana con base fija")
chequear(all(turing.turnos_se_solapan(a, a + d1, b, b + d2) == (a < b + d2 and b < a + d1)
            for a in (480, 510, 540) for b in (480, 495, 525, 600) for d1 in (30, 40, 45) for d2 in (30, 40, 45)),
         "MT coincide con la regla de solapamiento en todas las duraciones reales")
try:
    turing.rango_valido(481, 540)
    chequear(False, "MT rechaza horarios fuera de la franja")
except ValueError:
    chequear(True, "MT rechaza horarios fuera de la franja")

# 7c. verificacion cruzada Prolog contra MT sobre la agenda final
kb.reiniciar()
chequear(kb.verificar()["mt"]["coincide"], "verificacion cruzada con agenda vacia")
res = kb.lote([("p01", "consulta_cardio"), ("p02", "ecocardiograma"), ("p03", "consulta_trauma"), ("p04", "ecografia_abdominal")], DIAS)
v = kb.verificar()
chequear(res["estado"] == "ok" and v["conflictos"] == [] and v["mt"]["coincide"], "lote sin choques coincide en Prolog y MT")
# choques fabricados con restaurar/9, para que ambas verificaciones vean los mismos
kb.reiniciar()
kb._una("restaurar(1,p01,dr_sosa,ecocardiograma,lunes,480,sala_eco_1,ecografo,confirmado)")
kb._una("restaurar(2,p02,dr_sosa,consulta_cardio,lunes,510,consultorio_1,ninguno,confirmado)")
kb._una("restaurar(3,p03,dra_cruz,ecografia_abdominal,lunes,525,sala_eco_1,ecografo,confirmado)")
v = kb.verificar()
chequear(len(v["conflictos"]) >= 2 and v["mt"]["coincide"], "choques fabricados detectados igual por Prolog y MT")
# 7d. horarios que no caen en una franja o que quedan muy tarde no rompen el motor ni el chat
kb.reiniciar()
chequear(kb.agendar("p01", "dr_garcia", "consulta_cardio", "lunes", 487) == {"ok": False, "motivo": "horario_invalido"}
         and kb.turnos() == [], "un horario fuera de la franja de 5 minutos se rechaza sin romper")
chequear(kb.agendar("p01", "dr_garcia", "consulta_cardio", "lunes", 1435) == {"ok": False, "motivo": "fuera_de_horario"},
         "un horario muy tarde llega a Prolog y se rechaza por fuera de horario")
chequear(turing.rango_valido(1435, 1465), "MT valida un rango de fin de jornada sin quedarse corta de pasos")
r = bot.responder(kb, "quiero cardiologia martes 10.07", "p01")
chequear("terminan en 0 o en 5" in r["texto"] and kb.turnos() == [], "el chat explica que el horario debe terminar en 0 o en 5")
r = bot.responder(kb, "quiero kinesiologia martes 10.07", "p01")
chequear(r["texto"].count("porque") == 1, "con dos profesionales posibles el motivo se dice una sola vez")
kb.reiniciar()

# 8. AFD del bot
for frase, esperado in [("quiero cardiologia martes 10.30", "agendar"), ("horarios de kinesiologia", "proponer"),
                        ("cancelar turno 3", "cancelar"), ("agenda del lunes", "ver_dia"), ("hola", "ayuda"),
                        ("martes cardiologia 11", "agendar"), ("cardiologia martes", "proponer_dia"),
                        ("turno el martes a las 10", "falta_practica"), ("cardiologia 10", "falta_dia"),
                        ("cancelar", "falta_id_cancelar"), ("ver mis turnos", "ver"), ("xyz", "nada"),
                        ("cardiologia martes lunes", None), ("kine jueves a las 3 de la tarde", "agendar")]:
    chequear(bot.ejecutar_afd(frase)["intencion"] == esperado, f"AFD frase {frase!r}")

# 9. el texto que ve la persona no usa punto y coma, dos puntos ni guiones largos
kb.reiniciar()
frases = ["hola", "quiero cardiologia martes 10.30", "quiero cardiologia lunes 8", "quiero cardiologia martes 10.07",
          "ecocardiograma lunes 9", "horarios de kinesiologia", "cancelar turno 1", "agenda del lunes", "blabla",
          "cancelar", "quiero oftalmologia", "cardiologia martes lunes", "turno el martes a las 10", "cardiologia 10"]
for f in frases:
    for voz in ("paciente", "recepcion"):
        t = bot.responder(kb, f, "p03", voz=voz)["texto"]
        chequear(not any(c in t for c in ";:—–"), f"texto limpio para {f!r} ({voz})")
kb.reiniciar()

# 9b. el bot recuerda lo ya dicho
kb.reiniciar()
r1 = bot.responder(kb, "quiero turno el martes a las 10", "p01")
chequear(r1["contexto"] and "especialidad" in r1["texto"], "pregunta la especialidad que falta")
r2 = bot.responder(kb, "dermatologia", "p01", r1["contexto"])
chequear(r2["intencion"] == "agendar" and r2["contexto"] is None, "completa el pedido con lo que ya dijo")
r3 = bot.responder(kb, "quiero oftalmologia", "p01")
chequear("no hay oftalmología" in r3["texto"], "avisa de una especialidad que no existe")
kb.reiniciar()

# 9c. perfiles, el paciente solo ve y toca lo suyo y le hablan en segunda persona
kb.reiniciar()
r = bot.responder(kb, "quiero cardiologia martes 10.30", "p02", voz="paciente")
chequear(r["opciones"] or "turno" in r["texto"], "el paciente puede pedir su turno")
ver_p = bot.responder(kb, "mis turnos", "p02", voz="paciente")["texto"]
chequear("Todavía no tenés" in ver_p or "Tenés" in ver_p, "el paciente ve sus turnos en segunda persona")
ver_r = bot.responder(kb, "ver turnos", "p02", voz="recepcion")["texto"]
chequear("tenés" not in ver_r.lower(), "recepción habla del paciente en tercera persona")
dist = bot.responder(kb, "quiero cardiologia martes 10.30", "p01", voz="paciente")
if dist["opciones"]:
    o = dist["opciones"][0]
    kb.agendar("p01", o["prof"], o["pr"], o["dia"], o["ini"])
aj = bot.responder(kb, "cancelar turno 1", "p02", voz="paciente")["texto"]
chequear("No encontré" in aj, "un paciente no puede cancelar el turno de otro")
vp = bot.responder(kb, "mis turnos", "p03", voz="paciente")["texto"]
chequear("Todavía no tenés" in vp, "un paciente sin turnos no ve los de otros")
kb.reiniciar()

# 9d. registro de pacientes y persistencia (en procesos separados, como un reinicio real)
import os
import subprocess
import sys
import tempfile

import datos

chequear(datos.normalizar_dni("30.123.456") == "30123456", "el DNI acepta puntos")
chequear(datos.limpiar_nombre("  jose   nuñez ") == "Jose Nuñez", "el nombre se ordena y se capitaliza")
for malo in ["Ana", "Ana123 Gomez", "", "A; DROP TABLE x"]:
    try:
        datos.limpiar_nombre(malo)
        chequear(False, f"rechaza el nombre {malo!r}")
    except datos.DatoInvalido:
        chequear(True, f"rechaza el nombre {malo!r}")

_script = r"""
import sys, bot, demo
from datos import Almacen, DatoInvalido
from engine import DIAS, TurnoClin
alm = Almacen(); kb = TurnoClin(almacen=alm)
if alm.es_nuevo():
    demo.sembrar_pacientes(kb); demo.sembrar(kb)
else:
    kb.cargar()
paso = sys.argv[1]
if paso == "alta":
    p = kb.registrar_paciente("josé núñez", "33.444.555", "osde", "11 5555-1234")
    print("ID", p["id"], kb.pacientes()[-1]["nombre"])
    for dni in ("123", "33444555"):
        try: kb.registrar_paciente("Otra Persona", dni, "osde")
        except DatoInvalido as e: print("RECHAZO", dni, e)
    try: kb.registrar_paciente("Otra Persona", "40111222", "inexistente")
    except DatoInvalido as e: print("RECHAZO os", e)
    o = bot.responder(kb, "quiero cardiologia lunes 8", p["id"])["opciones"][0]
    r = kb.agendar(p["id"], o["prof"], o["pr"], o["dia"], o["ini"]); kb.cambiar_estado(r["id"], "confirmar")
    print("TURNO", r["id"])
else:
    q = kb.paciente_por_dni("33444555")
    print("PAC", q["id"], q["nombre"], q["os"])
    print("TURNOS", [(t["id"], t["estado"]) for t in kb.turnos() if t["pac"] == q["id"]], len(kb.turnos()))
    print("OTRO", kb.agendar("p03", "dr_perez", "consulta_trauma", "miercoles", 600)["id"])
"""
_bd = tempfile.mkdtemp() + "/prueba.db"
_env = {**os.environ, "TURNOCLIN_DB": _bd, "PYTHONIOENCODING": "utf-8"}
_run = lambda paso: subprocess.run([sys.executable, "-c", _script, paso], capture_output=True, text=True,
                                    encoding="utf-8", env=_env, cwd=os.path.dirname(os.path.abspath(__file__))).stdout
_a, _b = _run("alta"), _run("reinicio")
chequear("ID p09 José Núñez" in _a, "registra un paciente nuevo y conserva sus tildes")
chequear("RECHAZO 123" in _a and "RECHAZO 33444555" in _a and "RECHAZO os" in _a, "rechaza DNI invalido, DNI repetido y obra social inexistente")
chequear("PAC p09 José Núñez osde" in _b, "después de reiniciar el programa reconoce al paciente por su DNI")
chequear("(9, 'confirmado')" in _b and "TURNOS" in _b, "después de reiniciar conserva sus turnos y su estado")
chequear("OTRO 10" in _b, "los números de turno siguen sin repetirse tras reiniciar")

# 10. complejidad, coloreo y certificado
rng = random.Random(1)
ar = complejidad.grafo_aleatorio(12, 3, rng)
col, _ = complejidad.backtracking(12, ar, 3)
chequear(col in (None, "limite") or complejidad.verificar(12, ar, col), "backtracking devuelve coloreo valido")
print(f"\nTodo en orden, {ok} comprobaciones")
