# TurnoClin

Sistema experto con bot para la agenda de turnos de clínicas.
Trabajo final de Algorítmica y lógica computacional, UCA. AlgLog_Final_SisExpBot.

## Instalación (una sola vez)

1. Instalar SWI-Prolog 9.x desde https://www.swi-prolog.org/Download.html
   En Windows marcar la opción de agregarlo al PATH. Usar la versión de 64 bits.
2. Instalar las librerías de Python

       pip install -r requirements.txt

3. Opcional. Graphviz (comando dot) solo hace falta para generar los diagramas de autómatas
   con `python diagramas.py`. La aplicación no lo necesita.

## Uso

    python -m streamlit run app.py                         la aplicación, con perfil paciente o administración
    python tests.py             102 pruebas automáticas
    python complejidad.py       mediciones y gráficos de complejidad (se guardan en la carpeta assets, que se crea sola)
    python diagramas.py         diagramas de autómatas y máquina de Turing (necesita Graphviz)

## Perfiles

| Perfil | Cómo entra | Qué ve |
|---|---|---|
| Paciente | La primera vez se registra con nombre, DNI y obra social. Después entra con su DNI | Solo el asistente, para pedir, ver, confirmar o cancelar sus propios turnos |
| Administración | Clave de acceso. Por defecto `clinica`, se cambia con la variable de entorno `TURNOCLIN_CLAVE` | Agenda completa, carga de pedidos por teléfono, acomodo en bloque y recorridos entre sedes |

Los pacientes y los turnos se guardan en una base SQLite en la carpeta `datos` (otra ruta con la variable `TURNOCLIN_DB`)
y siguen ahí al cerrar el programa. Para empezar de cero se borra esa carpeta. Los pacientes de ejemplo entran con los
DNI 30111001 a 30111008. Un producto real necesita autenticación de verdad, con segundo factor para el paciente.

## Archivos

| Archivo | Qué contiene |
|---|---|
| turnoclin.pl | Base de conocimiento en Prolog. Hechos, reglas, explicación de rechazos, verificador, backtracking, viajante |
| engine.py | Puente Python a Prolog con PySwip. Un solo hilo para todas las consultas. Verificación cruzada con la máquina de Turing |
| bot.py | AFD que interpreta los mensajes en cualquier orden, recuerda lo ya dicho y explica qué le falta |
| datos.py | Base SQLite con pacientes y turnos, y validación de lo que escribe el usuario |
| turing.py | Máquina de Turing que decide a < b. El motor la usa para validar el horario de cada turno antes de consultar a Prolog y para repetir la detección de choques de la agenda final |
| complejidad.py | Mediciones de coloreo de grafos, viajante y pedidos imposibles, con gráficos |
| diagramas.py | Genera los diagramas a partir del código real |
| app.py | La aplicación con dos perfiles. Interfaz de producto sin referencias técnicas |
| estilo.py | Estilo visual compartido |
| demo.py | Turnos de ejemplo, datos ficticios |

## Los cuatro temas de la materia

| Tema | Dónde está |
|---|---|
| Complejidad | complejidad.py (el análisis completo está en el informe, que se entrega aparte) |
| Autómatas | bot.py (AFD del asistente) y las reglas transicion/3 de Prolog (AFD del turno) |
| Máquinas de Turing | turing.py |
| Problemas NP | Agenda sin choques reducida desde coloreo de grafos, y viajante entre sedes |

Todos los datos de pacientes, profesionales y sedes son ficticios.
