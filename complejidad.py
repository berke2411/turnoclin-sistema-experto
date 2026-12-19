"""
complejidad.py  mediciones de complejidad de TurnoClin

PARTE A  Agenda sin choques es NP-completo
    Reduccion desde coloreo de grafos con k colores.
      vertice  = pedido de turno
      arista   = los dos pedidos comparten paciente (o profesional)
      color    = franja horaria, hay k franjas disponibles
    Una agenda sin choques con k franjas existe si y solo si el grafo es
    k-coloreable. Con k = 3 el problema es NP-completo.
    Verificar una agenda ya armada es O(m), polinomial (certificado).

    Se comparan tres algoritmos
      fuerza bruta   O(k^n)      prueba todas las asignaciones
      backtracking   O(k^n) peor caso, con poda y orden por grado
      greedy         O(n^2)      rapido pero puede no encontrar solucion

PARTE B  Rotacion entre sedes es el problema del viajante (TSP)
      fuerza bruta   O(n!)
      Held-Karp      O(n^2 2^n)   programacion dinamica
      vecino cercano O(n^2)       heuristica, no siempre optima

PARTE C  Pedidos imposibles y deteccion previa
    Cuenta cuantas listas aleatorias de pedidos no se pueden acomodar con el backtracking directo,
    por que, y cuantas se acomodan sin retroceder cuando antes se descartan los pedidos imposibles.
    Usa el motor Prolog de verdad, por eso necesita SWI-Prolog.

Uso  python complejidad.py   (genera assets/*.png y assets/resultados.json)

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  matplotlib, solo para generar los graficos
"""
import itertools
import json
import math
import random
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
ASSETS.mkdir(exist_ok=True)

# paleta de la interfaz
HUESO, TINTA, ARCILLA, MUSGO, ARENA = "#F3EEE4", "#26241F", "#B5502F", "#5E6B4A", "#CDBFA6"


# =====================================================================
# PARTE A  coloreo de grafos = agenda sin choques
# =====================================================================
def grafo_aleatorio(n, grado_medio, rng):
    """Grafo de conflictos con el grado medio pedido (cerca de 4.7 es la zona dificil para k=3)"""
    p = grado_medio / max(1, n - 1)
    return [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < p]


def vecinos(n, aristas):
    v = [set() for _ in range(n)]
    for a, b in aristas:
        v[a].add(b)
        v[b].add(a)
    return v


def verificar(n, aristas, color):
    """Certificado NP. Comprueba la agenda en O(m)"""
    return all(color[a] != color[b] for a, b in aristas)


def fuerza_bruta(n, aristas, k):
    nodos = 0
    for col in itertools.product(range(k), repeat=n):
        nodos += 1
        if verificar(n, aristas, col):
            return list(col), nodos
    return None, nodos


def backtracking(n, aristas, k, limite=3_000_000):
    vec = vecinos(n, aristas)
    orden = sorted(range(n), key=lambda v: -len(vec[v]))   # mas conflictivos primero
    color = [-1] * n
    nodos = 0

    def rec(i):
        nonlocal nodos
        if i == n:
            return True
        v = orden[i]
        usados = {color[u] for u in vec[v] if color[u] >= 0}
        for c in range(k):
            if c in usados:
                continue
            nodos += 1
            if nodos > limite:
                raise TimeoutError
            color[v] = c
            if rec(i + 1):
                return True
            color[v] = -1
        return False

    try:
        return (color[:] if rec(0) else None), nodos
    except TimeoutError:
        return "limite", nodos


def greedy(n, aristas, k):
    vec = vecinos(n, aristas)
    orden = sorted(range(n), key=lambda v: -len(vec[v]))
    color = [-1] * n
    for v in orden:
        usados = {color[u] for u in vec[v] if color[u] >= 0}
        libres = [c for c in range(k) if c not in usados]
        if not libres:
            return None
        color[v] = libres[0]
    return color


def parte_a(k=3, grado=4.6, semilla=7):
    rng = random.Random(semilla)
    filas = []
    for n in list(range(4, 25, 2)) + list(range(28, 101, 6)):
        reps = 8
        t_fb = t_bt = n_bt = ok_greedy = 0
        fb_medido = n <= 12
        resolubles = 0
        for _ in range(reps):
            ar = grafo_aleatorio(n, grado, rng)
            t0 = time.perf_counter()
            sol, nodos = backtracking(n, ar, k, limite=400_000)
            t_bt += time.perf_counter() - t0
            n_bt += nodos
            if sol not in (None, "limite"):
                resolubles += 1
                assert verificar(n, ar, sol)
                if greedy(n, ar, k) is not None:
                    ok_greedy += 1
            if fb_medido:
                t0 = time.perf_counter()
                fuerza_bruta(n, ar, k)
                t_fb += time.perf_counter() - t0
        filas.append({
            "n": n,
            "fuerza_bruta": t_fb / reps if fb_medido else None,
            "backtracking": t_bt / reps,
            "nodos_bt": n_bt / reps,
            "greedy_acierta": ok_greedy / resolubles if resolubles else None,
        })
    return filas


# =====================================================================
# PARTE B  viajante
# =====================================================================
def matriz(n, rng):
    pts = [(rng.random() * 100, rng.random() * 100) for _ in range(n)]
    return [[math.dist(a, b) for b in pts] for a in pts]


def tsp_bruta(d):
    n = len(d)
    mejor = math.inf
    for p in itertools.permutations(range(1, n)):
        c = d[0][p[0]] + sum(d[p[i]][p[i + 1]] for i in range(n - 2)) + d[p[-1]][0]
        mejor = min(mejor, c)
    return mejor


def tsp_held_karp(d):
    n = len(d)
    INF = math.inf
    dp = [[INF] * n for _ in range(1 << n)]
    dp[1][0] = 0
    for mask in range(1 << n):
        if not mask & 1:
            continue
        for j in range(n):
            if dp[mask][j] == INF:
                continue
            for k in range(n):
                if mask >> k & 1:
                    continue
                nm = mask | (1 << k)
                v = dp[mask][j] + d[j][k]
                if v < dp[nm][k]:
                    dp[nm][k] = v
    full = (1 << n) - 1
    return min(dp[full][j] + d[j][0] for j in range(1, n))


def tsp_vecino(d):
    n = len(d)
    visto, act, tot = {0}, 0, 0.0
    while len(visto) < n:
        sig = min((j for j in range(n) if j not in visto), key=lambda j: d[act][j])
        tot += d[act][sig]
        visto.add(sig)
        act = sig
    return tot + d[act][0]


def parte_b(semilla=11):
    rng = random.Random(semilla)
    filas = []
    for n in range(4, 17):
        d = matriz(n, rng)
        fila = {"n": n}
        if n <= 10:
            t0 = time.perf_counter(); opt = tsp_bruta(d); fila["bruta"] = time.perf_counter() - t0
        if n <= 14:
            t0 = time.perf_counter(); hk = tsp_held_karp(d); fila["held_karp"] = time.perf_counter() - t0
            opt = hk
        t0 = time.perf_counter(); nn = tsp_vecino(d); fila["vecino"] = time.perf_counter() - t0
        fila["razon_vecino"] = nn / opt if n <= 14 else None
        filas.append(fila)
    return filas


# =====================================================================
# PARTE C  pedidos imposibles
# =====================================================================
def parte_c(semilla=5, limite=20000):
    """Muestra aleatoria con semilla fija, para que el resultado se pueda repetir
    sin_acomodar    de 100 listas de 2 a 5 pedidos (cualquier paciente con cualquier practica),
                    cuantas no acomoda el backtracking directo
    con_imposible   de esas, cuantas incluian un pedido sin cobertura
    agotaron        de esas, cuantas llegaron al limite de nodos
    sin_retroceder  de 60 listas de 3 a 9 pedidos con cobertura, cuantas se acomodan con la
                    deteccion previa y sin retroceder, o sea con un nodo por pedido"""
    from engine import DIAS, TurnoClin
    kb = TurnoClin()
    rng = random.Random(semilla)
    todos = [(p["id"], q["id"]) for p in kb.pacientes() for q in kb.practicas()]
    cubiertos = [x for x in todos if kb.cubre(*x)]
    sin = imp = agot = 0
    for _ in range(100):
        lista = [rng.choice(todos) for _ in range(rng.randint(2, 5))]
        kb.reiniciar()
        r = kb.lote(lista, DIAS, limite=limite, validar=False)
        if r["estado"] != "ok":
            sin += 1
            imp += any(not kb.cubre(*x) for x in lista)
            agot += r["estado"] == "limite"
    directo = 0
    for _ in range(60):
        lista = [rng.choice(cubiertos) for _ in range(rng.randint(3, 9))]
        kb.reiniciar()
        r = kb.lote(lista, DIAS)
        directo += r["estado"] == "ok" and r["nodos"] == len(lista)
    kb.reiniciar()
    return {"semilla": semilla, "limite_nodos": limite, "listas": 100, "sin_acomodar": sin,
            "con_imposible": imp, "agotaron_limite": agot, "listas_con_solucion": 60, "sin_retroceder": directo}


# =====================================================================
# graficos
# =====================================================================
def graficar(a, b):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def estilo(ax):
        ax.set_facecolor(HUESO)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(ARENA)
        ax.tick_params(colors=TINTA)
        ax.yaxis.label.set_color(TINTA)
        ax.xaxis.label.set_color(TINTA)

    # A  tiempos
    fig, ax = plt.subplots(figsize=(8, 4.6), facecolor=HUESO)
    estilo(ax)
    fb = [(f["n"], f["fuerza_bruta"]) for f in a if f["fuerza_bruta"]]
    ax.plot(*zip(*fb), "o-", color=ARCILLA, lw=2.2, label="fuerza bruta  k^n")
    ax.plot([f["n"] for f in a], [f["backtracking"] for f in a], "s-", color=MUSGO, lw=2.2,
            label="backtracking con poda")
    ax.set_yscale("log")
    ax.set_ylim(top=1.2)
    ax.text(100, 0.42, "tope de 400 mil nodos", color=TINTA, fontsize=9, ha="right")
    ax.set_xlabel("pedidos de turno (n)")
    ax.set_ylabel("segundos, escala log")
    ax.legend(frameon=False, labelcolor=TINTA)
    fig.tight_layout()
    fig.savefig(ASSETS / "complejidad_agenda.png", dpi=170, transparent=True)
    plt.close(fig)

    # B  TSP
    fig, ax = plt.subplots(figsize=(8, 4.6), facecolor=HUESO)
    estilo(ax)
    for clave, rot, col, mk in (("bruta", "fuerza bruta  n!", ARCILLA, "o"),
                                ("held_karp", "Held-Karp  n² 2ⁿ", MUSGO, "s"),
                                ("vecino", "vecino cercano  n²", TINTA, "^")):
        pts = [(f["n"], f[clave]) for f in b if clave in f]
        ax.plot(*zip(*pts), marker=mk, color=col, lw=2.2, label=rot)
    ax.set_yscale("log")
    ax.set_xlabel("sedes a visitar (n)")
    ax.set_ylabel("segundos, escala log")
    ax.legend(frameon=False, labelcolor=TINTA)
    fig.tight_layout()
    fig.savefig(ASSETS / "complejidad_tsp.png", dpi=170, transparent=True)
    plt.close(fig)


if __name__ == "__main__":
    t0 = time.time()
    a, b, c = parte_a(), parte_b(), parte_c()
    graficar(a, b)
    (ASSETS / "resultados.json").write_text(json.dumps({"agenda": a, "tsp": b, "imposibles": c}, indent=1))
    print(f"listo en {time.time() - t0:.1f} s")
    print(c)
    for f in a[::3]:
        print(f)
    for f in b[::3]:
        print(f)
