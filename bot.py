"""
bot.py  asistente de TurnoClin

El bot NO usa IA generativa. Interpreta cada mensaje con un AFD (automata
finito determinista) y delega el razonamiento al sistema experto en Prolog.

AFD de comprension  M = (Q, S, d, q0, F)

  S  clases de tokens
       AGENDAR TURNO PRACTICA DIA HORA NUM CANCELAR CONFIRMAR VER AYUDA
       SALUDO NODISP FILL OTRO
     FILL son palabras de relleno que no cambian nada (el, para, de, por favor).
     OTRO es cualquier palabra desconocida, el automata la ignora y la anota.

  Q  q0 g h c1 c2 k1 k2 v1 v2  y los estados de pedido de turno.
     Los estados de pedido recuerdan QUE DATOS llegaron entre practica (p),
     dia (d) y hora (h), en cualquier orden. Son 8 estados
         s  sp  sd  sh  spd  sph  sdh  spdh
     Son 17 estados explicitos. El estado muerto qm, que completa Q hasta 18 y hace que
     delta sea total, queda implicito. En el codigo se llama "muerto" y se alcanza cuando
     DELTA no tiene la transicion. Un dato repetido, por ejemplo dos dias, lleva a el.

  F  sp spd spdh c2 k2 v1 v2 h g
     Los estados que no son finales y no son muertos significan que el pedido
     quedo incompleto. El bot usa el estado para saber QUE le falta y lo pregunta.

Ademas el bot recuerda lo ya dicho. Si alguien escribe martes 10 y el bot pregunta
la especialidad, la proxima respuesta cardiologia completa el pedido.

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  ninguna, solo biblioteca estandar de Python
"""
import itertools
import re
import unicodedata

from engine import DIAS, TurnoClin, hhmm

# ---------------------------------------------------------------------
# 1. Vocabulario  palabra -> clase
# ---------------------------------------------------------------------
LEXICO = {
    "AGENDAR":  {"quiero", "necesito", "agendar", "sacar", "reservar", "pedir", "solicitar",
                 "horarios", "horario", "disponibilidad", "disponible", "disponibles", "busco",
                 "quisiera", "queria", "gustaria", "necesitaria", "conseguir", "tomar",
                 "agendame", "reservame", "dame", "tienen", "hay"},
    "TURNO":    {"turno", "turnos", "cita", "citas"},
    "CANCELAR": {"cancelar", "anular", "borrar", "cancela", "anula", "cancelame"},
    "CONFIRMAR": {"confirmar", "confirmo", "confirma", "confirmame"},
    "VER":      {"agenda", "mostrar", "ver", "mis", "muestrame", "mostrame"},
    "AYUDA":    {"ayuda", "help", "comandos", "ayudame"},
    "SALUDO":   {"hola", "buenas", "buen", "dia", "tardes", "noches", "buenos"},
    "FILL":     {"un", "una", "el", "la", "los", "las", "para", "de", "del", "a", "con", "al", "por",
                 "favor", "me", "que", "hs", "h", "en", "mi", "numero", "n", "tengo", "tiene",
                 "gracias", "y", "e", "media", "tarde", "noche", "manana", "este", "ese", "esa",
                 "consulta", "consultas", "sesion", "sesiones", "estudio", "con", "si", "puede",
                 "poder", "podria", "seria", "es", "lo", "mas", "temprano", "primer", "primero"},
}
PRACTICAS = {
    "cardiologia": "consulta_cardio", "cardiologo": "consulta_cardio", "cardiologa": "consulta_cardio",
    "cardiologica": "consulta_cardio", "cardio": "consulta_cardio", "corazon": "consulta_cardio",
    "ecocardiograma": "ecocardiograma", "eco": "ecocardiograma", "ecocardio": "ecocardiograma",
    "traumatologia": "consulta_trauma", "traumatologo": "consulta_trauma", "traumatologa": "consulta_trauma",
    "trauma": "consulta_trauma", "huesos": "consulta_trauma", "infiltracion": "infiltracion",
    "infiltraciones": "infiltracion",
    "dermatologia": "consulta_derma", "dermatologo": "consulta_derma", "dermatologa": "consulta_derma",
    "derma": "consulta_derma", "piel": "consulta_derma",
    "clinico": "consulta_clinica", "clinica": "consulta_clinica", "medico": "consulta_clinica",
    "generalista": "consulta_clinica", "control": "consulta_clinica",
    "kinesiologia": "sesion_kine", "kinesiologo": "sesion_kine", "kinesiologa": "sesion_kine",
    "kine": "sesion_kine", "kinesio": "sesion_kine", "rehabilitacion": "sesion_kine",
    "ecografia": "ecografia_abdominal", "ecografias": "ecografia_abdominal", "ecografo": "ecografia_abdominal",
}
# especialidades que la clinica no tiene, para avisar en lugar de decir que no se entendio
NO_DISPONIBLES = {
    "oftalmologia": "oftalmología", "oculista": "oftalmología", "pediatria": "pediatría",
    "ginecologia": "ginecología", "urologia": "urología", "psicologia": "psicología",
    "psicologo": "psicología", "nutricion": "nutrición", "nutricionista": "nutrición",
    "odontologia": "odontología", "dentista": "odontología", "neurologia": "neurología",
    "otorrino": "otorrinolaringología", "otorrinolaringologia": "otorrinolaringología",
    "psiquiatria": "psiquiatría", "endocrinologia": "endocrinología", "gastroenterologia": "gastroenterología",
    "fonoaudiologia": "fonoaudiología", "oncologia": "oncología", "reumatologia": "reumatología",
}
DIAS_ALIAS = {"lun": "lunes", "mar": "martes", "mie": "miercoles", "mier": "miercoles",
              "jue": "jueves", "vie": "viernes"}

NOMBRE_PRACTICA = {
    "consulta_cardio": "consulta cardiológica", "ecocardiograma": "ecocardiograma",
    "consulta_trauma": "consulta de traumatología", "infiltracion": "infiltración",
    "consulta_derma": "consulta dermatológica", "consulta_clinica": "consulta clínica",
    "sesion_kine": "sesión de kinesiología", "ecografia_abdominal": "ecografía abdominal",
}
NOMBRE_DIA = {"lunes": "lunes", "martes": "martes", "miercoles": "miércoles",
              "jueves": "jueves", "viernes": "viernes"}

# lo que se ofrece como respuesta rapida cuando falta la especialidad
SUGERENCIAS_ESPECIALIDAD = ["cardiología", "traumatología", "dermatología", "clínica médica",
                            "kinesiología", "ecografía"]

MOTIVOS = {
    "no_especialidad":     "ese profesional no atiende esa práctica",
    "no_cobertura":        "la obra social del paciente no cubre esa práctica",
    "fuera_de_horario":    "cae fuera del horario de atención del profesional",
    "profesional_ocupado": "el profesional ya tiene un turno que se cruza",
    "paciente_ocupado":    "el paciente ya tiene otro turno a esa hora",
    "sin_sala":            "no queda sala libre del tipo que hace falta",
    "sin_equipo":          "el equipo necesario está ocupado a esa hora",
    "horario_invalido":    "los turnos se dan en horarios que terminan en 0 o en 5",
    "desconocido":         "no se pudo determinar el motivo",
}

# lo mismo, dicho a quien pide su propio turno
MOTIVOS_PACIENTE = {**MOTIVOS,
    "no_cobertura":        "tu obra social no cubre esa práctica",
    "paciente_ocupado":    "ya tenés otro turno a esa hora",
}


def motivos(voz="paciente"):
    """Frases de rechazo segun quien lee. voz es paciente o recepcion"""
    return MOTIVOS_PACIENTE if voz == "paciente" else MOTIVOS


def normalizar(txt: str) -> str:
    t = unicodedata.normalize("NFD", txt.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _hora_laboral(minutos: int) -> int:
    """Una clinica no atiende de madrugada. Si dicen 3 se entiende 15"""
    return minutos + 720 if minutos < 8 * 60 else minutos


def clasificar(palabra: str):
    """Devuelve (clase, valor). El valor lleva el dato semantico del token"""
    if palabra in PRACTICAS:
        return "PRACTICA", PRACTICAS[palabra]
    if palabra in NO_DISPONIBLES:
        return "NODISP", NO_DISPONIBLES[palabra]
    palabra_dia = DIAS_ALIAS.get(palabra, palabra)
    if palabra_dia in DIAS:
        return "DIA", palabra_dia
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})(?:hs|h)?", palabra)
    if m and int(m.group(1)) < 24 and int(m.group(2)) < 60:
        return "HORA", _hora_laboral(int(m.group(1)) * 60 + int(m.group(2)))
    m = re.fullmatch(r"(\d{1,2})(?:hs|h)", palabra)
    if m and int(m.group(1)) < 24:
        return "HORA", _hora_laboral(int(m.group(1)) * 60)
    if re.fullmatch(r"\d+", palabra):
        return "NUM", int(palabra)
    for clase in ("AGENDAR", "CANCELAR", "CONFIRMAR", "VER", "AYUDA", "SALUDO", "TURNO", "FILL"):
        if palabra in LEXICO[clase]:
            return clase, palabra
    return "OTRO", palabra


# ---------------------------------------------------------------------
# 2. El AFD  funcion de transicion  DELTA[(estado, clase)] -> estado
#    Lo que no aparece en la tabla lleva al estado muerto
# ---------------------------------------------------------------------
LETRA = {"PRACTICA": "p", "DIA": "d", "HORA": "h", "NUM": "h"}
NEUTRAS = ("FILL", "OTRO")


def _slot(subconjunto: str) -> str:
    return "s" + "".join(sorted(subconjunto, key="pdh".index))


def _construir_delta():
    d = {}
    # estados iniciales. g es q0 despues de un saludo
    for base in ("q0", "g"):
        for c in NEUTRAS:
            d[(base, c)] = base
        d[(base, "SALUDO")] = "g"
        d[(base, "NUM")] = base                         # un numero suelto se ignora
        d[(base, "AGENDAR")] = "s"
        d[(base, "TURNO")] = "s"
        d[(base, "PRACTICA")] = "sp"
        d[(base, "DIA")] = "sd"
        d[(base, "HORA")] = "sh"
        d[(base, "NODISP")] = base
        d[(base, "CANCELAR")] = "c1"
        d[(base, "CONFIRMAR")] = "k1"
        d[(base, "VER")] = "v1"
        d[(base, "AYUDA")] = "h"
    # estados de pedido de turno, recuerdan que datos llegaron
    for n in range(4):
        for sub in itertools.combinations("pdh", n):
            est = _slot("".join(sub))
            for c in NEUTRAS + ("AGENDAR", "TURNO", "SALUDO", "NODISP"):
                d[(est, c)] = est
            for clase, letra in LETRA.items():
                if letra not in sub:                   # un dato repetido va al estado muerto
                    d[(est, clase)] = _slot("".join(sub) + letra)
    # cancelar, confirmar y ver
    for pre, mid, fin in (("c1", "c1", "c2"), ("k1", "k1", "k2")):
        for c in NEUTRAS + ("TURNO", "SALUDO"):
            d[(mid, c)] = mid
        d[(mid, "NUM")] = fin
        for c in NEUTRAS + ("TURNO", "SALUDO"):
            d[(fin, c)] = fin
    for c in NEUTRAS + ("TURNO", "SALUDO", "VER"):
        d[("v1", c)] = "v1"
        d[("v2", c)] = "v2"
    d[("v1", "DIA")] = "v2"
    for c in NEUTRAS + ("SALUDO", "AYUDA"):
        d[("h", c)] = "h"
    return d


DELTA = _construir_delta()
ESTADO_INICIAL = "q0"
FINALES = {"sp": "proponer", "spd": "proponer_dia", "spdh": "agendar", "c2": "cancelar",
           "k2": "confirmar", "v1": "ver", "v2": "ver_dia", "h": "ayuda", "g": "ayuda"}
# estados no finales que significan pedido incompleto, y que le falta
INCOMPLETOS = {"s": "falta_practica", "sd": "falta_practica", "sh": "falta_practica",
               "sdh": "falta_practica", "sph": "falta_dia", "c1": "falta_id_cancelar",
               "k1": "falta_id_confirmar", "q0": "nada"}


def intencion_desde_datos(d: dict):
    """Con los datos acumulados, cual es el pedido"""
    if "practica" not in d:
        return "falta_practica"
    if "dia" in d and "hora" in d:
        return "agendar"
    if "dia" in d:
        return "proponer_dia"
    if "hora" in d:
        return "falta_dia"
    return "proponer"


def ejecutar_afd(texto: str) -> dict:
    """Corre el AFD sobre el mensaje. Devuelve un diccionario con el resultado y la traza"""
    palabras = re.findall(r"[a-z0-9:.]+", normalizar(texto))
    estado, datos, traza = ESTADO_INICIAL, {}, []
    res = {"intencion": None, "datos": datos, "traza": traza, "estado": estado,
           "ignoradas": [], "no_disponible": None, "muerto_por": None}
    for pal in palabras:
        pal = pal.strip(".:")
        if not pal:
            continue
        clase, valor = clasificar(pal)
        # palabras de saludo dentro de un pedido son relleno
        if clase == "SALUDO" and estado not in ("q0", "g"):
            clase = "FILL"
        if clase == "OTRO":
            res["ignoradas"].append(pal)
        if clase == "NODISP":
            res["no_disponible"] = valor
        # ajustes de hora hablada, 10 y media, 3 de la tarde
        if pal == "media" and "hora" in datos:
            datos["hora"] += 30
        if pal in ("tarde", "noche") and "hora" in datos and datos["hora"] < 720:
            datos["hora"] += 720
        nuevo = DELTA.get((estado, clase))
        traza.append((pal, clase, estado, nuevo or "muerto"))
        if nuevo is None:
            res["estado"], res["muerto_por"] = "muerto", (pal, clase)
            return res
        en_cancelacion = estado in ("c1", "k1", "c2", "k2")
        estado = nuevo
        if clase == "PRACTICA": datos["practica"] = valor
        if clase == "DIA":      datos["dia"] = valor
        if clase == "HORA":     datos["hora"] = valor
        if clase == "NUM":
            if en_cancelacion:                datos["id"] = valor
            elif estado.startswith("s"):      datos["hora"] = _hora_laboral(valor * 60)
    res["estado"] = estado
    if estado in FINALES:
        res["intencion"] = FINALES[estado]
    elif estado in INCOMPLETOS:
        res["intencion"] = INCOMPLETOS[estado]
    if estado.startswith("s"):            # estados de pedido, se resuelve con los datos
        res["intencion"] = intencion_desde_datos(datos)
    return res


# ---------------------------------------------------------------------
# 3. Respuestas del bot
# ---------------------------------------------------------------------
# la ayuda cambia segun quien escribe. voz = "paciente" es quien pide su propio turno,
# voz = "recepcion" es el personal de la clinica cargando el pedido de un paciente
AYUDA = ("Puedo darte turnos, cancelarlos, confirmarlos y mostrarte la agenda. "
         "Escribí por ejemplo quiero cardiología martes 10.30, horarios de kinesiología, "
         "cancelar turno 3 o agenda del lunes.")
AYUDA_PACIENTE = ("Puedo darte turnos, cancelarlos, confirmarlos y mostrarte los que ya tenés. "
                  "Escribí por ejemplo quiero cardiología martes 10.30, horarios de kinesiología, "
                  "cancelar turno 3 o mis turnos.")


def _lista(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " y " + items[-1]


def _txt_hora(m):
    return hhmm(m)


def explicar_rechazos(kb: TurnoClin, pac, pr, dia, ini, voz="paciente"):
    """Para cada profesional que atiende la practica, el motivo por el que no se puede"""
    res = []
    for prof in kb.profes_que_atienden(pr):
        m = kb.motivo(pac, prof, pr, dia, ini)
        if m:
            res.append((prof, motivos(voz)[m]))
    return res


def _mensaje_dead(res):
    pal, clase = res["muerto_por"]
    if clase == "PRACTICA":
        return "Mencionaste dos especialidades. Pedime un turno por vez, por ejemplo cardiología martes 10.30."
    if clase == "DIA":
        return "Mencionaste dos días. Decime uno solo y buscamos ese, por ejemplo cardiología martes."
    if clase in ("HORA", "NUM"):
        return "Mencionaste dos horarios. Decime uno solo, por ejemplo cardiología martes 10.30."
    return ("Parece que pediste dos cosas a la vez. Probá con una sola por mensaje, "
            "por ejemplo quiero cardiología el martes o cancelar turno 3.")


def _turnos_vigentes(kb, paciente):
    ts = [t for t in kb.turnos() if t["pac"] == paciente and t["estado"] in ("solicitado", "confirmado")]
    return sorted(ts, key=lambda t: (DIAS.index(t["dia"]), t["ini"]))


def _desc_turno(t):
    return f"turno {t['id']} de {NOMBRE_PRACTICA[t['pr']]} el {NOMBRE_DIA[t['dia']]} a las {hhmm(t['ini'])}"


def responder(kb: TurnoClin, texto: str, paciente: str, contexto=None, voz="paciente"):
    """
    Devuelve un dict con
        texto        la respuesta
        opciones     horarios para elegir con un toque
        sugerencias  respuestas rapidas que la persona puede tocar
        lineas       lista de renglones para mostrar debajo
        contexto     lo que el bot ya sabe del pedido en curso
        intencion    para pruebas
        traza        recorrido del automata para pruebas
    """
    yo = voz == "paciente"
    ayuda = AYUDA_PACIENTE if yo else AYUDA
    nombres = {p["id"]: p["nombre"] for p in kb.profesionales()}
    res = ejecutar_afd(texto)
    out = {"texto": "", "opciones": [], "sugerencias": [], "lineas": [], "contexto": None,
           "intencion": res["intencion"], "traza": res["traza"]}
    datos, estado = dict(res["datos"]), res["estado"]

    # especialidad que la clinica no tiene
    if res["no_disponible"] and "practica" not in datos:
        out["texto"] = (f"En esta clínica no hay {res['no_disponible']}. "
                        f"Atendemos {_lista(SUGERENCIAS_ESPECIALIDAD)}.")
        out["sugerencias"] = SUGERENCIAS_ESPECIALIDAD[:4]
        out["intencion"] = "no_disponible"
        return out

    # el mensaje mezclo cosas que no van juntas
    if estado == "muerto":
        out["texto"] = _mensaje_dead(res)
        out["intencion"] = "muerto"
        return out

    # se completa con lo que la persona ya habia dicho
    if contexto and estado.startswith("s") and datos:
        datos = {**contexto, **datos}
        out["intencion"] = intencion_desde_datos(datos)
    intencion = out["intencion"]

    # ------------------------------------------------------------ incompletos
    if intencion == "falta_practica":
        saber = []
        if "dia" in datos:  saber.append(f"el {NOMBRE_DIA[datos['dia']]}")
        if "hora" in datos: saber.append(f"a las {_txt_hora(datos['hora'])}")
        previo = f"Anoté {' '.join(saber)}. " if saber else ""
        out["texto"] = previo + "¿Para qué especialidad querés el turno?"
        out["sugerencias"] = SUGERENCIAS_ESPECIALIDAD
        out["contexto"] = datos
        return out
    if intencion == "falta_dia":
        out["texto"] = (f"Perfecto, {NOMBRE_PRACTICA[datos['practica']]} a las {_txt_hora(datos['hora'])}. "
                        "¿Qué día te queda bien?")
        out["sugerencias"] = [NOMBRE_DIA[d] for d in DIAS]
        out["contexto"] = datos
        return out
    if intencion == "nada":
        out["texto"] = ("No pude entender tu mensaje. "
                        "Podés escribir por ejemplo quiero cardiología el martes a las 10.30.")
        out["sugerencias"] = ["quiero cardiología martes 10.30", "horarios de kinesiología",
                              "mis turnos" if yo else "agenda del lunes"]
        return out
    if intencion in ("falta_id_cancelar", "falta_id_confirmar"):
        verbo = "cancelar" if intencion == "falta_id_cancelar" else "confirmar"
        ts = _turnos_vigentes(kb, paciente)
        if not ts:
            out["texto"] = (f"No tenés turnos para {verbo}." if yo
                            else f"Este paciente no tiene turnos para {verbo}.")
        else:
            out["texto"] = f"¿Cuál turno querés {verbo}? Tocá uno o decime el número."
            out["sugerencias"] = [f"{verbo} turno {t['id']}" for t in ts[:5]]
            out["lineas"] = [_desc_turno(t) for t in ts[:5]]
        return out

    if intencion == "ayuda":
        out["texto"] = ayuda
        return out

    # ------------------------------------------------------------ pedidos completos
    if intencion in ("proponer", "proponer_dia"):
        pr = datos["practica"]
        dias = [datos["dia"]] if "dia" in datos else None
        if not kb.cubre(paciente, pr):
            quien = "Tu obra social" if yo else "La obra social de este paciente"
            out["texto"] = f"{quien} no cubre {NOMBRE_PRACTICA[pr]}. Se puede reservar como particular."
            return out
        ops = kb.proponer(paciente, pr, dias, 4)
        if not ops:
            out["texto"] = "No quedan horarios libres para eso. Probá con otro día."
            if dias:
                out["sugerencias"] = [f"{NOMBRE_PRACTICA[pr].split()[-1]} {NOMBRE_DIA[d]}" for d in DIAS if d != dias[0]][:3]
            return out
        cuando = f" el {NOMBRE_DIA[dias[0]]}" if dias else ""
        out["texto"] = f"Encontré {len(ops)} horarios para {NOMBRE_PRACTICA[pr]}{cuando}. Elegí el que te quede mejor."
        out["opciones"] = [{"pr": pr, **o, "nombre": nombres[o["prof"]]} for o in ops]
        return out

    if intencion == "agendar":
        pr, dia, ini = datos["practica"], datos["dia"], datos["hora"]
        motivos_, MOTIVOS_VOZ = [], motivos(voz)
        for prof in kb.profes_que_atienden(pr):
            r = kb.agendar(paciente, prof, pr, dia, ini)
            if r["ok"]:
                out["texto"] = (f"Listo, quedó el turno {r['id']} con {nombres[prof]} el {NOMBRE_DIA[dia]} "
                                f"a las {hhmm(ini)} en {r['sala'].replace('_', ' ')}.")
                return out
            if r["motivo"] == "horario_invalido":        # no depende del profesional, se dice una sola vez
                motivos_ = None
                break
            motivos_.append((prof, MOTIVOS_VOZ[r["motivo"]]))
        if motivos_ is None:
            out["texto"] = f"El {NOMBRE_DIA[dia]} a las {hhmm(ini)} no se puede porque {MOTIVOS_VOZ['horario_invalido']}."
        elif len(motivos_) == 1:
            p, m = motivos_[0]
            out["texto"] = f"El {NOMBRE_DIA[dia]} a las {hhmm(ini)} no se puede con {nombres[p]} porque {m}."
        else:
            detalle = ", ".join(f"con {nombres[p]} porque {m}" for p, m in motivos_)
            out["texto"] = f"El {NOMBRE_DIA[dia]} a las {hhmm(ini)} no se puede. {detalle[0].upper() + detalle[1:]}."
        alt = kb.proponer(paciente, pr, [dia], 3) or kb.proponer(paciente, pr, None, 3)
        if alt:
            out["texto"] += " Te dejo las alternativas más cercanas."
            out["opciones"] = [{"pr": pr, **o, "nombre": nombres[o["prof"]]} for o in alt]
        return out

    if intencion in ("cancelar", "confirmar"):
        t = next((t for t in kb.turnos() if t["id"] == datos.get("id") and t["pac"] == paciente), None)
        if not t:
            donde = "entre tus turnos" if yo else "en la agenda de este paciente"
            out["texto"] = f"No encontré el turno {datos.get('id')} {donde}."
            return out
        nuevo = kb.cambiar_estado(t["id"], "cancelar" if intencion == "cancelar" else "confirmar")
        if nuevo is None:
            out["texto"] = f"El turno {t['id']} ya está {t['estado']} y no admite ese cambio."
        else:
            out["texto"] = f"Listo, el {_desc_turno(t)} quedó {nuevo}."
        return out

    if intencion in ("ver", "ver_dia"):
        dia = datos.get("dia")
        ts = [t for t in _turnos_vigentes(kb, paciente) if dia is None or t["dia"] == dia]
        if not ts:
            out["texto"] = ("Todavía no tenés turnos" if yo else "Este paciente no tiene turnos") + \
                           (f" el {NOMBRE_DIA[dia]}." if dia else ".")
        else:
            n = f"{len(ts)} {'turno' if len(ts) == 1 else 'turnos'}"
            out["texto"] = (f"Tenés {n}" if yo else f"Tiene {n}") + (f" el {NOMBRE_DIA[dia]}." if dia else ".")
            out["lineas"] = [_desc_turno(t) for t in ts]
        return out

    out["texto"] = ayuda
    return out
