"""
turing.py  maquina de Turing de TurnoClin

Problema que decide
    Dado un rango horario [a, b) en franjas de 30 minutos, la agenda solo lo
    acepta si a < b. La maquina recibe la entrada 1^a # 1^b (unario) y
    ACEPTA si y solo si a < b.

    Para detectar que dos turnos se solapan hace falta aplicar esta misma
    comparacion dos veces  (ini1 < fin2  y  ini2 < fin1).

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


def ejecutar(a: int, b: int, max_pasos: int = 100000, traza: bool = False):
    """Simula la MT sobre 1^a # 1^b. Devuelve (acepta, pasos, traza)"""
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


def rango_valido(ini_min: int, fin_min: int, paso: int = 30):
    """Aplica la MT a un rango horario en minutos"""
    return ejecutar(ini_min // paso, fin_min // paso)[0]


def turnos_se_solapan(i1, f1, i2, f2, paso=30):
    """Dos intervalos se solapan si ini1 < fin2 y ini2 < fin1. Dos corridas de la MT"""
    return ejecutar(i1 // paso, f2 // paso)[0] and ejecutar(i2 // paso, f1 // paso)[0]


if __name__ == "__main__":
    for a, b in [(2, 3), (3, 3), (4, 2), (0, 1), (0, 0)]:
        ok, pasos, _ = ejecutar(a, b)
        print(f"1^{a} # 1^{b}  ->  {'acepta' if ok else 'rechaza'} en {pasos} pasos")
