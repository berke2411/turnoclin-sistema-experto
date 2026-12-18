"""
diagramas.py  genera los diagramas del informe a partir del codigo real

    afd_bot.png    AFD que interpreta los mensajes del bot (bot.DELTA)
    afd_turno.png  AFD del ciclo de vida de un turno (reglas transicion/3 de Prolog)
    mt.png         maquina de Turing que decide a < b (turing.DELTA)
    ruta.png       mejor ruta entre sedes (TSP)

Los diagramas salen de las mismas tablas que ejecuta el programa, asi que
nunca pueden quedar desactualizados respecto del codigo.
Requiere Graphviz (comando dot) para los tres primeros.

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  matplotlib y networkx, para la ruta entre sedes
    Fuera de Python  Graphviz (programa dot) para los diagramas de automatas, opcional
"""
import subprocess
from collections import defaultdict
from pathlib import Path

import bot
import turing

ASSETS = Path(__file__).resolve().parent / "assets"
ASSETS.mkdir(exist_ok=True)

HUESO, TINTA, ARCILLA, MUSGO, ARENA = "#F3EEE4", "#26241F", "#B5502F", "#5E6B4A", "#CDBFA6"


def _dot(src: str, salida: str):
    subprocess.run(["dot", "-Tpng", "-Gdpi=170", "-o", str(ASSETS / salida)],
                   input=src.encode(), check=True)


def _cabecera(rankdir="LR"):
    return (f'digraph G {{ rankdir={rankdir}; bgcolor="transparent"; pad=0.4; nodesep=0.5; ranksep=0.7;\n'
            f'node [shape=circle, style=filled, fillcolor="{HUESO}", color="{TINTA}", fontcolor="{TINTA}", '
            f'fontname="Helvetica", fontsize=13, penwidth=1.4];\n'
            f'edge [color="{TINTA}", fontcolor="{ARCILLA}", fontname="Helvetica", fontsize=11, penwidth=1.2];\n')


def afd_bot():
    agrupado = defaultdict(list)
    for (s, c), t in bot.DELTA.items():
        if s == "g" and c != "SALUDO":
            continue
        agrupado[(s, t)].append(c)
    estados = sorted({s for s, _ in bot.DELTA} | set(bot.DELTA.values()))
    src = _cabecera()
    src += f'start [shape=point, width=0.12, color="{ARCILLA}"]; start -> q0;\n'
    for e in estados:
        if e in bot.FINALES:
            src += f'{e} [shape=doublecircle, color="{MUSGO}", penwidth=2];\n'
    for (s, t), cs in agrupado.items():
        src += f'{s} -> {t} [label="{chr(10).join(sorted(cs))}"];\n'
    src += f'g -> q0 [style=dashed, label="igual que q0", color="{ARENA}"];\n}}'
    _dot(src, "afd_bot.png")


def afd_turno(kb):
    filas = kb._consulta("transicion(A,E,B)", todas=True)
    estados = {f["A"] for f in filas} | {f["B"] for f in filas}
    finales = {e for e in estados if not any(f["A"] == e for f in filas)}
    src = _cabecera()
    src += f'start [shape=point, width=0.12, color="{ARCILLA}"]; start -> solicitado;\n'
    for e in estados:
        if e in finales:
            src += f'{e} [shape=doublecircle, color="{MUSGO}", penwidth=2];\n'
        else:
            src += f'{e} [shape=circle];\n'
    for f in filas:
        src += f'{f["A"]} -> {f["B"]} [label="{f["E"]}"];\n'
    src += "}"
    _dot(src, "afd_turno.png")


def mt():
    agrupado = defaultdict(list)
    for (q, a), (q2, w, m) in turing.DELTA.items():
        agrupado[(q, q2)].append(f"{a} → {w}, {m}")
    src = _cabecera()
    src += f'start [shape=point, width=0.12, color="{ARCILLA}"]; start -> q0;\n'
    src += f'qa [shape=doublecircle, color="{MUSGO}", penwidth=2]; qr [shape=doublecircle, color="{ARCILLA}", penwidth=2];\n'
    for (q, q2), ls in agrupado.items():
        src += f'{q} -> {q2} [label="{chr(10).join(ls)}"];\n'
    src += "}"
    _dot(src, "mt.png")


def ruta(ruta_sedes, distancias, salida="ruta.png"):
    """Dibuja el recorrido optimo. Devuelve la ruta del archivo"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import networkx as nx

    G = nx.Graph()
    for a, b, m in distancias:
        G.add_edge(a, b, weight=m)
    pos = nx.kamada_kawai_layout(G, weight="weight")
    fig, ax = plt.subplots(figsize=(6.2, 4.6), facecolor=HUESO)
    ax.set_facecolor(HUESO)
    ax.axis("off")
    nx.draw_networkx_edges(G, pos, edge_color=ARENA, width=1.0, ax=ax)
    tramo = list(zip(ruta_sedes, ruta_sedes[1:]))
    nx.draw_networkx_edges(G, pos, edgelist=tramo, edge_color=ARCILLA, width=3.2, ax=ax)
    nx.draw_networkx_nodes(G, pos, node_color=HUESO, edgecolors=TINTA, node_size=1500, ax=ax)
    nx.draw_networkx_labels(G, pos, labels={n: n.capitalize() for n in G.nodes}, font_color=TINTA, font_size=10, ax=ax)
    fig.tight_layout()
    destino = ASSETS / salida
    fig.savefig(destino, dpi=150, transparent=True)
    plt.close(fig)
    return destino


if __name__ == "__main__":
    from engine import TurnoClin
    kb = TurnoClin()
    afd_bot(); afd_turno(kb); mt()
    r = kb.mejor_ruta("central", ["norte", "sur", "oeste", "este"])
    ruta(r["ruta"], kb.distancias())
    print("diagramas generados en", ASSETS)
