"""
demo.py  datos de demostracion
Turnos de ejemplo para que la agenda no arranque vacia. Todos los datos son ficticios.

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  ninguna, solo biblioteca estandar de Python
"""


def sembrar(kb):
    demo = [("p01", "dr_garcia", "consulta_cardio", "lunes", 480),
            ("p02", "dr_garcia", "ecocardiograma", "lunes", 540),
            ("p04", "dra_cruz", "ecografia_abdominal", "lunes", 600),
            ("p05", "lic_mora", "sesion_kine", "lunes", 480),
            ("p07", "dr_sosa", "consulta_clinica", "lunes", 510),
            ("p08", "dra_lopez", "consulta_trauma", "lunes", 600),
            ("p06", "lic_diaz", "sesion_kine", "martes", 600),
            ("p03", "dr_perez", "consulta_trauma", "martes", 540)]
    for pac, prof, pr, dia, ini in demo:
        r = kb.agendar(pac, prof, pr, dia, ini)
        if r["ok"] and ini in (480, 540):
            kb.cambiar_estado(r["id"], "confirmar")


# DNI ficticios de los pacientes de ejemplo, para poder ingresar con ellos en la demostracion
DNI_DEMO = {"p01": "30111001", "p02": "30111002", "p03": "30111003", "p04": "30111004",
            "p05": "30111005", "p06": "30111006", "p07": "30111007", "p08": "30111008"}


def sembrar_pacientes(kb):
    """Primera ejecucion. Guarda en la base a los pacientes de ejemplo que ya conoce Prolog"""
    for p in kb.pacientes():
        kb.almacen.agregar(p["id"], DNI_DEMO[p["id"]], p["nombre"], p["os"], "")
