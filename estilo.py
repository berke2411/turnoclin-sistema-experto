"""
estilo.py  estilo visual compartido de TurnoClin

Idea de diseño  papel y tierra
    Fondo hueso, tinta casi negra, un solo acento arcilla y un verde musgo
    para lo confirmado. Tipografia Fraunces para la voz del producto y DM Sans
    para lo funcional. Sin cajas, sin bordes, sin tarjetas. Las secciones se
    separan con aire y con el tamaño de la letra. Formas organicas de fondo.

Librerias que hay que instalar (una sola vez)
    python -m pip install -r requirements.txt
    Python  streamlit
"""
import streamlit as st

CSS = """
@font-face{font-family:'Fraunces';src:url('app/static/Fraunces.ttf') format('truetype');font-weight:100 900;font-style:normal;font-display:swap;}
@font-face{font-family:'Fraunces';src:url('app/static/Fraunces-Italic.ttf') format('truetype');font-weight:100 900;font-style:italic;font-display:swap;}
@font-face{font-family:'DM Sans';src:url('app/static/DMSans.ttf') format('truetype');font-weight:100 1000;font-style:normal;font-display:swap;}
:root{--hueso:#F3EEE4;--tinta:#26241F;--arcilla:#B5502F;--musgo:#5E6B4A;--arena:#E7DECE;--arena2:#CDBFA6;--suave:#26241F99;}
html,body,.stApp,[data-testid="stApp"],[data-testid="stAppViewContainer"]{background:var(--hueso)!important;color:var(--tinta);font-family:'DM Sans',system-ui,sans-serif;}
header[data-testid="stHeader"],footer,#MainMenu,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"]{display:none!important;}
.block-container{max-width:1060px;padding:2.6rem 2rem 7rem 2rem;position:relative;z-index:1;}
h1,h2,h3,p,label,span,div{font-family:'DM Sans',system-ui,sans-serif;}

/* formas organicas de fondo */
.blob{position:fixed;z-index:0;pointer-events:none;}
.blob.a{top:-170px;right:-150px;width:560px;height:520px;background:#E9DFCD;border-radius:58% 42% 61% 39% / 47% 55% 45% 53%;}
.blob.b{bottom:-190px;left:-140px;width:420px;height:400px;background:#DFE0CB;border-radius:40% 60% 35% 65% / 55% 40% 60% 45%;}
.blob.c{top:46%;right:6%;width:120px;height:110px;background:#EBD6C6;border-radius:63% 37% 54% 46% / 55% 48% 52% 45%;opacity:.7;}

/* marca y titulos */
.marca{font-family:'Fraunces',Georgia,serif;font-style:italic;font-size:1.5rem;letter-spacing:.01em;color:var(--tinta);}
.marca i{color:var(--arcilla);font-style:normal;}
.hero{font-family:'Fraunces',Georgia,serif;font-weight:300;font-size:clamp(2.6rem,6vw,4.6rem);line-height:1.02;letter-spacing:-.02em;margin:3.2rem 0 .8rem 0;}
.hero em{color:var(--arcilla);font-weight:300;}
.bajada{max-width:34rem;color:var(--suave);font-size:1.05rem;line-height:1.6;margin-bottom:2.4rem;}
.chiquito{font-size:.78rem;letter-spacing:.08em;text-transform:lowercase;color:var(--suave);}

/* navegacion como palabras */
.st-key-nav [role="radiogroup"],.st-key-nav [data-testid="stRadioGroup"]{gap:2.2rem;margin-top:1.2rem;}
.st-key-nav label{cursor:pointer;}
.st-key-nav [data-testid="stRadioOption"]>div>div:first-child,.st-key-nav label>div:first-child:not(:only-child){display:none!important;}
.st-key-nav [data-testid="stRadioOption"] p{font-family:'Fraunces',Georgia,serif;font-size:1.4rem;color:var(--suave);transition:color .2s;}
.st-key-nav [data-testid="stRadioOption"]:hover p{color:var(--tinta);}
.st-key-nav [data-testid="stRadioOption"][data-selected="true"] p{color:var(--arcilla);font-style:italic;}
.st-key-dia_sel [data-testid="stRadioGroup"]{gap:1.6rem;}
.st-key-dia_sel [data-testid="stRadioOption"]>div>div:first-child{display:none!important;}
.st-key-dia_sel [data-testid="stRadioOption"] p{font-size:1.05rem;color:var(--suave);}
.st-key-dia_sel [data-testid="stRadioOption"][data-selected="true"] p{color:var(--arcilla);font-weight:600;}

/* campos como pildoras de arena */
[data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="base-input"],
[data-testid="stSelectbox"] [data-rac][role="group"],[data-testid="stMultiSelect"] [data-rac][role="group"],
[data-testid="stNumberInput"] [data-rac][role="group"],[data-testid="stTextInput"] [data-rac][role="group"],
[data-testid="stNumberInputContainer"],[data-testid="stTextInputRootElement"]{background:var(--arena)!important;border:none!important;border-radius:999px!important;box-shadow:none!important;outline:none!important;}
[data-testid="stSelectbox"] input,[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input{background:transparent!important;border:none!important;box-shadow:none!important;}
[data-baseweb="tag"],[data-testid="stMultiSelect"] [data-rac] [role="row"],[data-testid="stMultiSelect"] span[data-testid="stTag"]{background:var(--arcilla)!important;border-radius:999px!important;color:#fff!important;}
[data-testid="stNumberInput"] button{background:transparent!important;border:none!important;}
[data-testid="stExpander"]{border:none!important;background:transparent!important;}
[data-testid="stExpander"] details{border:none!important;background:transparent!important;}
[data-testid="stExpander"] summary{padding-left:0!important;}
label[data-testid="stWidgetLabel"] p{font-size:.78rem;letter-spacing:.08em;text-transform:lowercase;color:var(--suave);}

/* botones */
.stButton>button{background:var(--arena);color:var(--tinta);border:none;border-radius:999px;padding:.5rem 1.25rem;font-weight:500;box-shadow:none;transition:all .2s;}
.stButton>button:hover{background:var(--arcilla);color:#fff;border:none;}
.stButton>button:focus{box-shadow:none;outline:none;}
.stButton>button[kind="primary"]{background:var(--arcilla);color:#fff;}
.stButton>button[kind="primary"]:hover{background:var(--tinta);}

/* conversacion sin globos */
.msg{margin:0 0 1.9rem 0;max-width:40rem;}
.msg.bot .voz{font-family:'Fraunces',Georgia,serif;font-weight:300;font-size:1.7rem;line-height:1.35;letter-spacing:-.01em;}
.msg.yo{margin-left:auto;text-align:right;}
.msg.yo .tu{color:var(--musgo);font-size:1.05rem;font-weight:500;}
details.traza{margin-top:.7rem;color:var(--suave);font-size:.82rem;}
details.traza summary{cursor:pointer;list-style:none;}
details.traza summary::-webkit-details-marker{display:none;}
details.traza summary:hover{color:var(--arcilla);}
details.traza .paso{font-family:ui-monospace,Menlo,Consolas,monospace;margin:.15rem 0;}
[data-testid="stChatInput"]{background:transparent!important;}
[data-testid="stChatInput"]>div{background:var(--arena)!important;border:none!important;border-radius:999px!important;box-shadow:none!important;}
[data-testid="stChatInput"] textarea{background:transparent!important;}
[data-testid="stBottom"],[data-testid="stBottom"]>div{background:var(--hueso)!important;}

/* hilo del dia */
.hilo{margin:1.2rem 0 2.2rem 0;}
.escala{position:relative;height:1.4rem;margin-left:11rem;color:var(--suave);font-size:.78rem;}
.escala span{position:absolute;transform:translateX(-50%);}
.fila{display:flex;align-items:center;margin:0 0 1.35rem 0;}
.quien{width:11rem;flex:none;}
.quien b{font-family:'Fraunces',Georgia,serif;font-weight:400;font-size:1.15rem;display:block;}
.quien small{color:var(--suave);font-size:.78rem;}
.pista{position:relative;flex:1;height:2.1rem;}
.banda{position:absolute;top:0;height:100%;background:var(--arena);border-radius:999px;}
.pastilla{position:absolute;top:.2rem;height:1.7rem;border-radius:999px;min-width:.9rem;}
.pastilla.pedido{background:var(--arena2);}
.pastilla.confirmado{background:var(--musgo);}
.pastilla.atendido{background:var(--tinta);}
.pastilla.novino{background:var(--arcilla);opacity:.55;}
.nohay{color:var(--suave);font-style:italic;font-size:.9rem;}
.leyenda{display:flex;gap:1.6rem;margin:.4rem 0 2rem 11rem;font-size:.8rem;color:var(--suave);}
.leyenda span::before{content:"";display:inline-block;width:.7rem;height:.7rem;border-radius:50%;margin-right:.45rem;background:var(--c);}
.renglon{margin:.15rem 0;font-size:1rem;}
.renglon small{color:var(--suave);}

/* numeros grandes */
.numeros{display:flex;gap:3.5rem;margin:1.6rem 0;flex-wrap:wrap;}
.num b{display:block;font-family:'Fraunces',Georgia,serif;font-weight:300;font-size:3.4rem;line-height:1;letter-spacing:-.02em;}
.num span{font-size:.8rem;letter-spacing:.06em;color:var(--suave);}
.ruta{font-family:'Fraunces',Georgia,serif;font-weight:300;font-size:2rem;line-height:1.35;}
.ruta i{color:var(--arcilla);font-style:normal;padding:0 .35rem;}
.parrafo{max-width:38rem;line-height:1.7;font-size:1.02rem;}
.titulito{font-family:'Fraunces',Georgia,serif;font-weight:400;font-size:1.9rem;margin:3rem 0 .6rem 0;}
.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.85rem;color:var(--suave);margin:.1rem 0;}
[data-testid="stImage"] img{border-radius:28px;}
hr{display:none;}

/* pastillas con iniciales */
.pastilla{display:flex;align-items:center;justify-content:center;color:#fff;font-size:.62rem;font-weight:600;letter-spacing:.03em;overflow:hidden;}
.pastilla.pedido{color:var(--tinta);}
.lineas{margin:.2rem 0 1.4rem 0;}
.lineas div{font-size:.98rem;margin:.2rem 0;color:var(--tinta);}
.hecho{font-family:'Fraunces',Georgia,serif;font-weight:300;font-size:1.5rem;line-height:1.35;margin:1.2rem 0 .6rem 0;}
"""

FONDO = '<div class="blob a"></div><div class="blob b"></div><div class="blob c"></div>'


def aplicar():
    st.markdown(f"<style>{CSS}</style>{FONDO}", unsafe_allow_html=True)
