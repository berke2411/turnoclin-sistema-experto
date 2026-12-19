"""
app.py  TurnoClin, la aplicacion

Ejecutar con
    python -m streamlit run app.py

Dos perfiles
    paciente         solo ve el asistente para pedir, confirmar o cancelar sus propios turnos
    administracion   ve la agenda completa, carga pedidos, acomoda listas de espera y planifica
                     los recorridos entre sedes. Entra con una clave de acceso

El paciente se registra con nombre, DNI y obra social y despues entra con su DNI. Sus datos y sus
turnos se guardan en una base SQLite (ver datos.py). La clave de administracion es la variable de
entorno TURNOCLIN_CLAVE (por defecto  clinica ). Un producto real necesita autenticacion de verdad.

Esta es la interfaz del producto. No muestra nada tecnico.

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  pyswip (puente a SWI-Prolog), streamlit (interfaz web)
    Fuera de Python  SWI-Prolog 9 de 64 bits instalado y en el PATH
"""
import html
import os
from pathlib import Path

import streamlit as st

import bot
import demo
import diagramas
import estilo
from datos import DatoInvalido, OBRAS_SOCIALES
from datos import Almacen
from engine import DIAS, TurnoClin, hhmm

ASSETS = Path(__file__).resolve().parent / "assets"
NOMBRE_ESP = {"cardiologia": "cardiología", "traumatologia": "traumatología",
              "dermatologia": "dermatología", "clinica_medica": "clínica médica",
              "kinesiologia": "kinesiología", "diagnostico_imagen": "diagnóstico por imagen"}
NOMBRE_ESTADO = {"solicitado": "pedido", "confirmado": "confirmado", "atendido": "atendido",
                 "ausente": "no vino", "cancelado": "cancelado"}
DIA_BONITO = {"lunes": "Lunes", "martes": "Martes", "miercoles": "Miércoles",
              "jueves": "Jueves", "viernes": "Viernes"}


CLAVE_ADMIN = os.environ.get("TURNOCLIN_CLAVE", "clinica")
MOTIVO_PEDIDO = {"no_cobertura": "la obra social del paciente no cubre esa práctica",
                 "no_especialidad": "ningún profesional atiende esa práctica",
                 "sin_horario": "no queda un horario libre en los días elegidos"}
SECCIONES = ["agenda", "nuevo pedido", "en bloque", "sedes"]
SALUDO = {"paciente": "Hola, soy el asistente de la clínica. Contame qué necesitás y busco el turno.",
          "recepcion": "Elegí al paciente y escribí su pedido como te lo cuenta. Busco el turno y te explico cuando algo no se puede."}


def sede(s):
    return "Sede " + s.capitalize()


st.set_page_config(page_title="TurnoClin", layout="wide", initial_sidebar_state="collapsed")
estilo.aplicar()


@st.cache_resource
def obtener_kb():
    almacen = Almacen()
    kb = TurnoClin(almacen=almacen)
    if almacen.es_nuevo():          # primera ejecucion, se siembra la clinica de ejemplo
        demo.sembrar_pacientes(kb)
        demo.sembrar(kb)
    else:                           # ejecuciones siguientes, se recupera lo guardado
        kb.cargar()
    return kb


kb = obtener_kb()
PROFES = {p["id"]: p for p in kb.profesionales()}
PRACTICAS = {p["id"]: p for p in kb.practicas()}
HORARIOS = kb.horarios()

ss = st.session_state
PACIENTES = {p["id"]: p for p in kb.pacientes()}    # se recalcula en cada accion, incluye a los recien registrados
ss.setdefault("perfil", None)       # None, paciente o admin
ss.setdefault("entrando", None)     # perfil que se esta por abrir
ss.setdefault("chat", [])
ss.setdefault("contexto", None)
ss.setdefault("paciente", "p01")
ss.setdefault("lote", [])


def hero(titulo_html, bajada):
    st.markdown(f'<div class="hero">{titulo_html}</div><div class="bajada">{bajada}</div>', unsafe_allow_html=True)


def iniciales(nombre):
    return "".join(p[0] for p in nombre.split()[:2]).upper()


def abrir_sesion(perfil, paciente=None):
    ss.perfil, ss.entrando, ss.contexto, ss.lote = perfil, None, None, []
    if paciente:
        ss.paciente = paciente
    voz = "paciente" if perfil == "paciente" else "recepcion"
    ss.chat = [{"rol": "bot", "texto": SALUDO[voz], "opciones": [], "sugerencias": [], "lineas": []}]


def cerrar_sesion():
    ss.perfil, ss.entrando, ss.chat, ss.contexto, ss.lote = None, None, [], None, []


def vista_chat(voz, ejemplos):
    """El asistente. voz es paciente o recepcion y cambia como se dirige a la persona"""
    texto = st.chat_input("Escribí lo que necesitás") or ss.pop("pendiente", None)
    if texto:
        ss.chat.append({"rol": "yo", "texto": texto})
        r = bot.responder(kb, texto, ss.paciente, ss.contexto, voz)
        ss.contexto = r["contexto"]
        for m in ss.chat:
            m["opciones"], m["sugerencias"] = [], []
        ss.chat.append({"rol": "bot", "texto": r["texto"], "opciones": r["opciones"],
                        "sugerencias": r["sugerencias"], "lineas": r["lineas"]})

    st.markdown("<div style='height:1.4rem'></div>", unsafe_allow_html=True)
    for i, m in enumerate(ss.chat):
        if m["rol"] == "yo":
            st.markdown(f'<div class="msg yo"><div class="tu">{html.escape(m["texto"])}</div></div>', unsafe_allow_html=True)
            continue
        lineas = ""
        if m.get("lineas"):
            lineas = '<div class="lineas">' + "".join(f"<div>{html.escape(l)}</div>" for l in m["lineas"]) + "</div>"
        st.markdown(f'<div class="msg bot"><div class="voz">{html.escape(m["texto"])}</div>{lineas}</div>', unsafe_allow_html=True)
        if i != len(ss.chat) - 1:
            continue
        if m.get("opciones"):
            cols = st.columns(len(m["opciones"]))
            for col, o in zip(cols, m["opciones"]):
                etiqueta = f'{bot.NOMBRE_DIA[o["dia"]]} {hhmm(o["ini"])} con {o["nombre"]}'
                if col.button(etiqueta, key=f"op_{i}_{o['prof']}_{o['dia']}_{o['ini']}"):
                    r = kb.agendar(ss.paciente, o["prof"], o["pr"], o["dia"], o["ini"])
                    ss.chat.append({"rol": "yo", "texto": etiqueta})
                    if r["ok"]:
                        t = (f"Listo, quedó el turno {r['id']} con {o['nombre']} el {bot.NOMBRE_DIA[o['dia']]} "
                             f"a las {hhmm(o['ini'])}.")
                    else:
                        t = f"Se acaba de ocupar, {bot.motivos(voz)[r['motivo']]}. Elegí otro horario."
                    m["opciones"] = []
                    ss.contexto = None
                    ss.chat.append({"rol": "bot", "texto": t, "opciones": [], "sugerencias": [], "lineas": []})
                    st.rerun()
        if m.get("sugerencias"):
            st.markdown("<div style='height:.6rem'></div>", unsafe_allow_html=True)
            cols = st.columns([len(s_) * 1.2 + 8 for s_ in m["sugerencias"]] + [4])
            for col, s_ in zip(cols, m["sugerencias"]):
                if col.button(s_, key=f"sg_{i}_{s_}"):
                    ss.pendiente = s_
                    st.rerun()


def ejemplos_botones(ejemplos):
    cols = st.columns([len(e) * 1.25 + 12 for e in ejemplos] + [6])
    for col, ej in zip(cols, ejemplos):
        if col.button(ej, key=f"ej_{ej}"):
            ss.pendiente = ej


# ---------------------------------------------------------------------
# entrada, se elige el perfil
# ---------------------------------------------------------------------
if ss.perfil is None:
    st.markdown('<div class="marca">turno<i>clin</i></div>', unsafe_allow_html=True)
    hero("¿Cómo <em>querés ingresar</em>?", "Elegí tu perfil para continuar.")
    a, b, _ = st.columns([1, 1.3, 3])
    if a.button("Soy paciente", key="soy_paciente"):
        ss.entrando = "paciente"
        st.rerun()
    if b.button("Soy de la clínica", key="soy_clinica"):
        ss.entrando = "admin"
        st.rerun()
    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)
    if ss.entrando == "paciente":
        p1, p2, _ = st.columns([1.3, 1.5, 3])
        if p1.button("Ya tengo mis datos", key="modo_ingreso"):
            ss.modo_pac = "ingreso"
            st.rerun()
        if p2.button("Es mi primera vez", key="modo_registro"):
            ss.modo_pac = "registro"
            st.rerun()
        st.markdown("<div style='height:.6rem'></div>", unsafe_allow_html=True)
        if ss.get("modo_pac", "ingreso") == "ingreso":
            with st.form("form_ingreso"):
                x, y, _ = st.columns([1.6, 0.8, 2.6])
                dni = x.text_input("Tu DNI", max_chars=10, placeholder="sin puntos")
                y.markdown("<div style='height:1.7rem'></div>", unsafe_allow_html=True)
                if y.form_submit_button("Entrar", type="primary"):
                    pac = kb.paciente_por_dni(dni)
                    if pac:
                        abrir_sesion("paciente", pac["id"])
                        st.rerun()
                    else:
                        ss.aviso = "No encontramos ese DNI. Si es tu primera vez, tocá «Es mi primera vez»."
            if ss.get("aviso"):
                st.markdown(f'<div class="parrafo">{html.escape(ss.pop("aviso"))}</div>', unsafe_allow_html=True)
        else:
            with st.form("form_registro"):
                x, y, _ = st.columns([1.6, 1.2, 2.2])
                nombre = x.text_input("Nombre y apellido", max_chars=60)
                dni = y.text_input("DNI", max_chars=10, placeholder="sin puntos")
                x, y, _ = st.columns([1.6, 1.2, 2.2])
                os_ = x.selectbox("Obra social", OBRAS_SOCIALES, format_func=lambda o: "Particular, sin obra social" if o == "particular" else o.upper() if o != "swiss" else "Swiss Medical")
                tel = y.text_input("Teléfono, opcional", max_chars=20)
                if st.form_submit_button("Registrarme y entrar", type="primary"):
                    try:
                        pac = kb.registrar_paciente(nombre, dni, os_, tel)
                        abrir_sesion("paciente", pac["id"])
                        st.rerun()
                    except DatoInvalido as err:
                        ss.aviso = str(err)
            if ss.get("aviso"):
                st.markdown(f'<div class="parrafo">{html.escape(ss.pop("aviso"))}</div>', unsafe_allow_html=True)
    elif ss.entrando == "admin":
        x, y, _ = st.columns([1.6, 0.8, 2.6])
        clave = x.text_input("Clave de acceso", type="password", key="entra_clave")
        y.markdown("<div style='height:1.7rem'></div>", unsafe_allow_html=True)
        if y.button("Entrar", key="entrar_admin", type="primary"):
            if clave == CLAVE_ADMIN:
                abrir_sesion("admin")
                st.rerun()
            else:
                st.markdown('<div class="parrafo">La clave no es correcta. Probá de nuevo.</div>', unsafe_allow_html=True)
    st.stop()


# ---------------------------------------------------------------------
# cabecera, ya con perfil
# ---------------------------------------------------------------------
c1, c2, c3 = st.columns([3, 1.6, 0.7])
c1.markdown('<div class="marca">turno<i>clin</i></div>', unsafe_allow_html=True)
quien_txt = (f'Hola, {html.escape(PACIENTES[ss.paciente]["nombre"].split()[0])}' if ss.perfil == "paciente"
             else "Administración")
c2.markdown(f'<div class="parrafo" style="margin-top:1.1rem;text-align:right">{quien_txt}</div>', unsafe_allow_html=True)
c3.markdown("<div style='height:.7rem'></div>", unsafe_allow_html=True)
if c3.button("salir", key="salir"):
    cerrar_sesion()
    st.rerun()

if ss.perfil == "paciente":
    seccion = "paciente"
else:
    seccion = st.radio("seccion", SECCIONES, horizontal=True, label_visibility="collapsed", key="nav")


# =====================================================================
# PACIENTE, solo el asistente
# =====================================================================
if seccion == "paciente":
    hero("¿Qué turno <em>necesitás</em>?",
         "Escribí como hablás. Busco los horarios libres, reservo el turno y te explico cuando algo no se puede.")
    ejemplos = ["quiero cardiología martes 10.30", "horarios de kinesiología", "traumatología jueves 11", "mis turnos"]
    ejemplos_botones(ejemplos)
    vista_chat("paciente", ejemplos)


# =====================================================================
# ADMINISTRACION, nuevo pedido
# =====================================================================
elif seccion == "nuevo pedido":
    hero("Cargar un <em>pedido</em>",
         "Elegí al paciente y escribí su pedido como te lo cuenta. Busco los horarios libres y te explico cuando algo no se puede.")
    a, _ = st.columns([1.6, 3])
    nuevo = a.selectbox("Pedido de", list(PACIENTES), index=list(PACIENTES).index(ss.paciente),
                        format_func=lambda i: PACIENTES[i]["nombre"], key="pac_admin")
    if nuevo != ss.paciente:
        ss.paciente, ss.contexto = nuevo, None
    ejemplos = ["quiero cardiología martes 10.30", "horarios de kinesiología", "traumatología jueves 11", "agenda del lunes"]
    ejemplos_botones(ejemplos)
    vista_chat("recepcion", ejemplos)


# =====================================================================
# AGENDA
# =====================================================================
elif seccion == "agenda":
    hero("El día, <em>de un vistazo</em>",
         "Cada hilo es un profesional. La franja clara es su horario de atención y las pastillas son los turnos.")
    dia = st.radio("dia", DIAS, horizontal=True, label_visibility="collapsed", key="dia_sel",
                   format_func=lambda d: DIA_BONITO[d])

    turnos = [t for t in kb.turnos() if t["dia"] == dia and t["estado"] != "cancelado"]
    por_prof = {}
    for t in turnos:
        por_prof.setdefault(t["prof"], []).append(t)

    ini0, fin0 = 480, 1080
    span = fin0 - ini0
    escala = "".join(f'<span style="left:{(h * 60 - ini0) / span * 100:.2f}%">{h}</span>' for h in range(8, 19, 2))
    filas = []
    for pid, p in PROFES.items():
        horario = HORARIOS.get(pid, {}).get(dia)
        if not horario:
            pista = '<div class="nohay">no atiende este día</div>'
        else:
            d, h = horario
            banda = f'<div class="banda" style="left:{(d - ini0) / span * 100:.2f}%;width:{(h - d) / span * 100:.2f}%"></div>'
            pastillas = ""
            for t in por_prof.get(pid, []):
                dur = PRACTICAS[t["pr"]]["dur"]
                clase = {"solicitado": "pedido", "confirmado": "confirmado", "atendido": "atendido", "ausente": "novino"}[t["estado"]]
                nombre = PACIENTES[t["pac"]]["nombre"]
                tip = html.escape(f'{nombre}, {bot.NOMBRE_PRACTICA[t["pr"]]}, {hhmm(t["ini"])}')
                pastillas += (f'<div class="pastilla {clase}" title="{tip}" '
                              f'style="left:{(t["ini"] - ini0) / span * 100:.2f}%;width:{dur / span * 100:.2f}%">'
                              f'{iniciales(nombre)}</div>')
            pista = f'<div class="pista">{banda}{pastillas}</div>'
        filas.append(f'<div class="fila"><div class="quien"><b>{html.escape(p["nombre"])}</b>'
                     f'<small>{NOMBRE_ESP[p["esp"]]}</small></div>{pista}</div>')
    leyenda = ('<div class="leyenda"><span style="--c:var(--arena2)">pedido</span><span style="--c:var(--musgo)">confirmado</span>'
               '<span style="--c:var(--tinta)">atendido</span><span style="--c:var(--arcilla)">no vino</span></div>')
    st.markdown(f'<div class="hilo"><div class="escala">{escala}</div>{"".join(filas)}</div>{leyenda}', unsafe_allow_html=True)

    st.markdown('<div class="titulito">Los turnos del día</div>', unsafe_allow_html=True)
    if not turnos:
        st.markdown('<div class="parrafo">Todavía no hay turnos este día. Cargá uno desde nuevo pedido.</div>', unsafe_allow_html=True)
    ACCIONES = {"solicitado": [("confirmar", "confirmar"), ("cancelar", "cancelar")],
                "confirmado": [("atender", "atendido"), ("no_asistio", "no vino"), ("cancelar", "cancelar")]}
    for t in sorted(turnos, key=lambda t: (t["ini"], t["id"])):
        a, b = st.columns([3.2, 2.4])
        a.markdown(f'<div class="renglon"><b>{hhmm(t["ini"])}</b>  {html.escape(PACIENTES[t["pac"]]["nombre"])}  '
                   f'<small>{bot.NOMBRE_PRACTICA[t["pr"]]} con {html.escape(PROFES[t["prof"]]["nombre"])}, '
                   f'{t["sala"].replace("_", " ")}, {NOMBRE_ESTADO[t["estado"]]}</small></div>', unsafe_allow_html=True)
        acc = ACCIONES.get(t["estado"], [])
        if acc:
            bs = b.columns(len(acc))
            for col, (ev, rotulo) in zip(bs, acc):
                if col.button(rotulo, key=f"ev_{t['id']}_{ev}"):
                    kb.cambiar_estado(t["id"], ev)
                    st.rerun()


# =====================================================================
# EN BLOQUE
# =====================================================================
elif seccion == "en bloque":
    hero("Varios pedidos, <em>un solo paso</em>",
         "Cargá los pedidos de la lista de espera y la agenda los acomoda sin que se pise ningún turno.")

    a, b, c = st.columns([1.3, 1.6, 0.8])
    pac_l = a.selectbox("paciente del pedido", list(PACIENTES), format_func=lambda i: PACIENTES[i]["nombre"], key="lote_pac")
    pr_l = b.selectbox("práctica", list(PRACTICAS), format_func=lambda i: bot.NOMBRE_PRACTICA[i].capitalize(), key="lote_pr")
    c.markdown("<div style='height:1.7rem'></div>", unsafe_allow_html=True)
    if c.button("agregar"):
        if kb.cubre(pac_l, pr_l):
            ss.lote.append((pac_l, pr_l))
        else:
            st.markdown(f'<div class="parrafo">No se agregó, {MOTIVO_PEDIDO["no_cobertura"]}. '
                        'Se puede pedir como particular.</div>', unsafe_allow_html=True)

    if ss.lote:
        st.markdown('<div class="titulito">Pedidos cargados</div>', unsafe_allow_html=True)
        for i, (p_, q_) in enumerate(ss.lote):
            x, y = st.columns([6, 1])
            x.markdown(f'<div class="renglon">{html.escape(PACIENTES[p_]["nombre"])}  <small>{bot.NOMBRE_PRACTICA[q_]}</small></div>',
                       unsafe_allow_html=True)
            if y.button("quitar", key=f"q_{i}"):
                ss.lote.pop(i)
                st.rerun()
        dias = st.multiselect("días a considerar", DIAS, default=DIAS, format_func=lambda d: DIA_BONITO[d])
        if ss.get("sacar") and st.button("Quitar los que no se pueden", key="quitar_imp"):
            ss.lote = [x for x in ss.lote if x not in ss.sacar]
            ss.sacar = None
            st.rerun()
        if st.button("Acomodar pedidos", type="primary"):
            if not dias:
                st.markdown('<div class="parrafo">Elegí al menos un día.</div>', unsafe_allow_html=True)
            else:
                r = kb.lote(ss.lote, dias, limite=200000)
                if r["estado"] == "ok":
                    ids = set(r["ids"])
                    asignados = sorted((t for t in kb.turnos() if t["id"] in ids),
                                       key=lambda t: (DIAS.index(t["dia"]), t["ini"]))
                    v = kb.verificar()
                    sano = not v["conflictos"] and not v["violaciones"] and v["mt"]["coincide"]
                    st.markdown(f'<div class="hecho">Listo, los {len(ss.lote)} pedidos quedaron acomodados.</div>', unsafe_allow_html=True)
                    st.markdown('<div class="lineas">' + "".join(
                        f'<div><b>{DIA_BONITO[t["dia"]]} {hhmm(t["ini"])}</b>  {html.escape(PACIENTES[t["pac"]]["nombre"])}  '
                        f'<small>{bot.NOMBRE_PRACTICA[t["pr"]]} con {html.escape(PROFES[t["prof"]]["nombre"])}</small></div>'
                        for t in asignados) + "</div>", unsafe_allow_html=True)
                    st.markdown('<div class="parrafo">' + ("Revisé toda la agenda y no hay turnos que se pisen."
                                if sano else "Atención, la revisión final encontró turnos que se pisan.") + "</div>",
                                unsafe_allow_html=True)
                    ss.lote = []
                elif r["estado"] == "imposible":
                    st.markdown('<div class="hecho">Hay pedidos que no se pueden acomodar.</div>', unsafe_allow_html=True)
                    st.markdown('<div class="lineas">' + "".join(
                        f'<div><b>{html.escape(PACIENTES[x["pac"]]["nombre"])}</b>  '
                        f'<small>{bot.NOMBRE_PRACTICA[x["pr"]]}, {MOTIVO_PEDIDO[x["motivo"]]}</small></div>'
                        for x in r["imposibles"]) + "</div>", unsafe_allow_html=True)
                    st.markdown('<div class="parrafo">No se cargó ningún turno. Quitá esos pedidos y probá de nuevo.</div>',
                                unsafe_allow_html=True)
                    ss.sacar = {(x["pac"], x["pr"]) for x in r["imposibles"]}
                elif r["estado"] == "fallo":
                    st.markdown('<div class="hecho">No hay lugar para todos los pedidos con esos días.</div>', unsafe_allow_html=True)
                    st.markdown('<div class="parrafo">No se cargó ningún turno. Sumá otro día o sacá algún pedido y probá de nuevo.</div>',
                                unsafe_allow_html=True)
                else:
                    st.markdown('<div class="hecho">Son demasiados pedidos para resolver de una vez.</div>', unsafe_allow_html=True)
                    st.markdown('<div class="parrafo">No se cargó ningún turno. Probá dividiendo la lista en dos partes.</div>',
                                unsafe_allow_html=True)
    else:
        st.markdown('<div class="parrafo" style="margin-top:2rem">Todavía no cargaste pedidos. Elegí un paciente y una práctica y tocá agregar.</div>',
                    unsafe_allow_html=True)


# =====================================================================
# SEDES
# =====================================================================
elif seccion == "sedes":
    hero("Quién viaja y <em>por dónde</em>",
         "Algunos profesionales atienden en varias sedes. Acá ves el recorrido más corto para que pierdan menos tiempo viajando.")
    rotan = {k: kb.rota(k) for k in ("dr_garcia", "dra_lopez", "lic_mora")}
    a, b = st.columns([1, 2])
    quien = a.selectbox("profesional", list(rotan), format_func=lambda k: PROFES[k]["nombre"])
    todas = [s for s in kb.sedes() if s != "central"]
    elegidas = b.multiselect("sedes a visitar", todas, default=rotan[quien], key=f"sedes_{quien}", format_func=sede)
    if len(elegidas) < 2:
        st.markdown('<div class="parrafo">Elegí al menos dos sedes para calcular el recorrido.</div>', unsafe_allow_html=True)
    else:
        r = kb.mejor_ruta("central", elegidas)
        dist = kb.distancias()
        D = {}
        for x, y, m in dist:
            D[(x, y)] = D[(y, x)] = m
        act, vis, tot = "central", {"central"}, 0
        while len(vis) < len(elegidas) + 1:
            sig = min((s for s in elegidas if s not in vis), key=lambda s: D[(act, s)])
            tot += D[(act, sig)]; vis.add(sig); act = sig
        tot += D[(act, "central")]
        st.markdown('<div class="ruta">' + '<i>→</i>'.join(sede(s).replace("Sede ", "") for s in r["ruta"]) + "</div>",
                    unsafe_allow_html=True)
        ahorro = tot - r["costo"]
        extra = (f'Ahorra {ahorro} minutos frente a ir siempre a la sede más cercana.' if ahorro > 0
                 else "Es el recorrido más corto posible.")
        st.markdown(f'<div class="numeros"><div class="num"><b>{r["costo"]}</b><span>minutos de viaje</span></div>'
                    f'<div class="num"><b>{len(elegidas)}</b><span>sedes visitadas</span></div></div>'
                    f'<div class="parrafo">Sale de la Sede Central, pasa por cada sede una sola vez y vuelve. {extra}</div>',
                    unsafe_allow_html=True)
        st.image(str(diagramas.ruta(r["ruta"], dist)), width=520)
