"""
turing.py  maquina de Turing de TurnoClin

Problema que decide
    Dado un rango horario [a, b) medido en franjas, la agenda solo lo acepta
    si a < b. La maquina recibe la entrada 1^a # 1^b (unario) y ACEPTA si y
    solo si a < b.

    Para detectar que dos turnos se solapan hace falta aplicar esta misma
    comparacion dos veces  (ini1 < fin2  y  ini2 < fin1).

De horarios a franjas
    Los horarios estan en minutos desde la medianoche. La franja es de 5
    minutos (PASO) porque es el maximo comun divisor de todos los tiempos de
    la agenda (practicas de 30, 40 y 45 minutos, limpieza de 10). Con una
    franja mayor las practicas de 45 minutos darian mal. Cada horario se
    divide por PASO. Como comparar no cambia si todos los tiempos se corren
    lo mismo, antes de dividir se resta una base unica y asi la cinta queda
    corta. La base nunca la decide la comparacion que se esta haciendo.
      Un rango (rango_valido)       base = inicio de la jornada (8:00)
      Dos turnos (turnos_se_solapan) base = el menor de los cuatro horarios
    Por ejemplo 8:00 a 9:00 contra 8:30 a 9:30 dan las cintas 1^0 # 1^18 y
    1^6 # 1^12, y el rango 10:00 a 10:45 da 1^24 # 1^33.

Definicion formal  M = (Q, S, G, d, q0, qa, qr)
    Q  = {q0, q1, q2, q3, q4, qa, qr}
    S  = {1, #}
    G  = {1, #, X, Y, _}      X marca un 1 ya apareado en a, Y en b
    q0 estado inicial, qa acepta, qr rechaza

Estrategia
    q0  busca el primer 1 sin marcar de a, lo marca con X y avanza
    q1  recorre hacia la derecha hasta cruzar el #
    q2  busca un 1 sin marcar en b, lo marca con Y. Si no hay, rechaza
    q3  vuelve al inicio de la cinta y repite
    Cuando a se agota (aparece # en q0) pasa a q4, que acepta solo si todavia
    queda algun 1 sin marcar en b, o sea si b > a.

Complejidad  O(n^2) pasos para entrada de tamaño n, un barrido por cada par.

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  ninguna, solo biblioteca estandar de Python
"""

BLANCO = "_"

# delta[(estado, simbolo)] = (nuevo_estado, simbolo_escrito, movimiento)
DELTA = {
    ("q0", "X"): ("q0", "X", "R"),
    ("q0", "1"): ("q1", "X", "R"),
    ("q0", "#"): ("q4", "#", "R"),
    ("q1", "1"): ("q1", "1", "R"),
    ("q1", "#"): ("q2", "#", "R"),
    ("q2", "Y"): ("q2", "Y", "R"),
    ("q2", "1"): ("q3", "Y", "L"),
    ("q2", BLANCO): ("qr", BLANCO, "R"),
    ("q3", "1"): ("q3", "1", "L"),
    ("q3", "Y"): ("q3", "Y", "L"),
    ("q3", "#"): ("q3", "#", "L"),
    ("q3", "X"): ("q3", "X", "L"),
    ("q3", BLANCO): ("q0", BLANCO, "R"),
    ("q4", "Y"): ("q4", "Y", "R"),
    ("q4", "1"): ("qa", "1", "R"),
    ("q4", BLANCO): ("qr", BLANCO, "R"),
}


def ejecutar(a: int, b: int, max_pasos: int = None, traza: bool = False):
    """Simula la MT sobre 1^a # 1^b. Devuelve (acepta, pasos, traza).
    El tope de pasos es solo una red de seguridad. Por defecto es 4 (a+b+2)^2, que sobra porque
    la maquina nunca necesita mas de 2 (a+b+2)^2 pasos, de modo que no corta una corrida legitima"""
    if max_pasos is None:
        max_pasos = 4 * (a + b + 2) ** 2
    cinta = [BLANCO] + list("1" * a + "#" + "1" * b) + [BLANCO] * 3
    pos, estado, pasos, log = 1, "q0", 0, []
    while estado not in ("qa", "qr") and pasos < max_pasos:
        simbolo = cinta[pos]
        if traza:
            log.append((pasos, estado, "".join(cinta).strip(BLANCO), pos - 1))
        regla = DELTA.get((estado, simbolo))
        if regla is None:                      # sin transicion, rechaza
            estado = "qr"
            break
        estado, escribe, mov = regla
        cinta[pos] = escribe
        pos += 1 if mov == "R" else -1
        if pos >= len(cinta):
            cinta.append(BLANCO)
        pasos += 1
    return estado == "qa", pasos, log


PASO = 5          # minutos por franja de la cinta. No es el paso(30) de Prolog, que es la separacion entre inicios de turno
INICIO_JORNADA = 480   # 8:00, igual que inicio_jornada/1 de Prolog. El motor pasa el valor leido de Prolog


def a_franjas(minutos: int, base: int = 0, paso: int = PASO) -> int:
    """Pasa minutos a cantidad de franjas despues de restar la base. Exige que sea exacto"""
    d = minutos - base
    if d < 0 or d % paso:
        raise ValueError(f"{minutos} no cae en una franja de {paso} minutos")
    return d // paso


def rango_valido(ini_min: int, fin_min: int, paso: int = PASO, base: int = INICIO_JORNADA):
    """Aplica la MT a un rango horario en minutos. Una corrida.
    La base es fija (inicio de la jornada), no el menor de los dos horarios, porque si se
    restara el menor el inicio siempre quedaria en 0 y la comparacion ya estaria decidida"""
    return ejecutar(a_franjas(ini_min, base, paso), a_franjas(fin_min, base, paso))[0]


def turnos_se_solapan(i1, f1, i2, f2, paso=PASO):
    """Dos intervalos se solapan si ini1 < fin2 y ini2 < fin1. Dos corridas de la MT.
    El and corta, de modo que si la primera rechaza no se corre la segunda"""
    base = min(i1, i2, f1, f2)
    fr = lambda m: a_franjas(m, base, paso)
    return ejecutar(fr(i1), fr(f2))[0] and ejecutar(fr(i2), fr(f1))[0]


if __name__ == "__main__":
    # los casos del informe, con sus cantidades de pasos
    for a, b in [(1, 2), (3, 5), (5, 3), (4, 4), (0, 1), (0, 0)]:
        ok, pasos, _ = ejecutar(a, b)
        print(f"1^{a} # 1^{b}  ->  {'acepta' if ok else 'rechaza'} en {pasos} pasos")
