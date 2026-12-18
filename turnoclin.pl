% =====================================================================
% TurnoClin  base de conocimiento (SWI-Prolog)
% Sistema experto de agenda de turnos para clinicas
% Todos los datos son ficticios y de ejemplo
% Nota: los atomos van sin tildes para evitar problemas de codificacion
% =====================================================================

:- dynamic turno/8.      % turno(Id,Paciente,Prof,Practica,Dia,Inicio,Sala,Equipo)
:- dynamic estado/2.     % estado(Id,Estado)   ver AFD del ciclo de vida del turno
:- dynamic contador/1.
:- dynamic paciente/3.    % paciente(Id,Nombre,ObraSocial)  se agregan al registrarse
:- discontiguous horario/4.

% ---------------------------------------------------------------------
% 1. HECHOS DEL DOMINIO
% ---------------------------------------------------------------------
dia(lunes). dia(martes). dia(miercoles). dia(jueves). dia(viernes).

inicio_jornada(480).    % 08:00 en minutos desde medianoche
fin_jornada(1080).      % 18:00
paso(30).               % granularidad de la agenda
limpieza(10).           % minutos de limpieza de sala y equipo entre turnos

% profesional(Id, Nombre, Especialidad)
profesional(dr_garcia, 'Dr. Garcia',  cardiologia).
profesional(dra_lopez, 'Dra. Lopez',  traumatologia).
profesional(dr_perez,  'Dr. Perez',   traumatologia).
profesional(dra_ruiz,  'Dra. Ruiz',   dermatologia).
profesional(dr_sosa,   'Dr. Sosa',    clinica_medica).
profesional(lic_mora,  'Lic. Mora',   kinesiologia).
profesional(lic_diaz,  'Lic. Diaz',   kinesiologia).
profesional(dra_cruz,  'Dra. Cruz',   diagnostico_imagen).

% horario(Prof, Dias, Desde, Hasta)
horario(dr_garcia, [lunes,miercoles,viernes],               480, 840).
horario(dra_lopez, [lunes,martes,jueves],                   540, 1020).
horario(dr_perez,  [martes,miercoles,viernes],              480, 840).
horario(dra_ruiz,  [lunes,martes,miercoles,jueves],         780, 1080).
horario(dr_sosa,   [lunes,martes,miercoles,jueves,viernes], 480, 1080).
horario(lic_mora,  [lunes,martes,miercoles,jueves,viernes], 480, 960).
horario(lic_diaz,  [martes,jueves,viernes],                 600, 1080).
horario(dra_cruz,  [lunes,martes,jueves],                   480, 960).

% practica(Id, Nombre, Especialidad, DuracionMin, TipoSala, EquipoRequerido)
practica(consulta_cardio,    'Consulta cardiologica',  cardiologia,        30, consultorio,         ninguno).
practica(ecocardiograma,     'Ecocardiograma',         cardiologia,        45, sala_eco,            ecografo).
practica(consulta_trauma,    'Consulta traumatologica',traumatologia,      30, consultorio,         ninguno).
practica(infiltracion,       'Infiltracion',           traumatologia,      40, sala_procedimientos, ninguno).
practica(consulta_derma,     'Consulta dermatologica', dermatologia,       30, consultorio,         ninguno).
practica(consulta_clinica,   'Consulta clinica',       clinica_medica,     30, consultorio,         ninguno).
practica(sesion_kine,        'Sesion de kinesiologia', kinesiologia,       45, gimnasio_kine,       ninguno).
practica(ecografia_abdominal,'Ecografia abdominal',    diagnostico_imagen, 30, sala_eco,            ecografo).

% sala(Id, Tipo)
sala(consultorio_1, consultorio).  sala(consultorio_2, consultorio).
sala(consultorio_3, consultorio).
sala(sala_eco_1, sala_eco).        sala(sala_eco_2, sala_eco).
sala(sala_proc_1, sala_procedimientos).
sala(gimnasio_1, gimnasio_kine).

% equipo(Id, Tipo)   hay un solo ecografo compartido por dos salas
equipo(ecografo_1, ecografo).

% paciente(Id, Nombre, ObraSocial)
paciente(p01, 'Ana Gomez',     osde).
paciente(p02, 'Bruno Diaz',    swiss).
paciente(p03, 'Carla Ortiz',   pami).
paciente(p04, 'Diego Rios',    particular).
paciente(p05, 'Elena Paz',     osde).
paciente(p06, 'Fabian Luna',   pami).
paciente(p07, 'Gabriela Soto', swiss).
paciente(p08, 'Hugo Vera',     particular).

% excepciones de cobertura (ficticias)
excluye(pami, infiltracion).
excluye(pami, ecocardiograma).

% ---------------------------------------------------------------------
% 2. REGLAS BASICAS
% ---------------------------------------------------------------------
puede_atender(Prof, Pr) :-
    profesional(Prof, _, Esp),
    practica(Pr, _, Esp, _, _, _).

cubre(Pac, Pr) :-
    paciente(Pac, _, OS),
    \+ excluye(OS, Pr).

duracion(Pr, D) :- practica(Pr, _, _, D, _, _).

fin_turno(Pr, Ini, Fin)    :- duracion(Pr, D), Fin is Ini + D.
fin_recurso(Pr, Ini, Fin)  :- fin_turno(Pr, Ini, F0), limpieza(L), Fin is F0 + L.

% dos intervalos [I1,F1) y [I2,F2) se solapan
solapan(I1, F1, I2, F2) :- I1 < F2, I2 < F1.

en_horario(Prof, Dia, Ini, Fin) :-
    horario(Prof, Dias, D, H),
    member(Dia, Dias),
    Ini >= D, Fin =< H.

slot(Ini) :-
    inicio_jornada(A), fin_jornada(B), paso(S),
    N is (B - A) // S - 1,
    between(0, N, K),
    Ini is A + K * S.

% turno vigente: no cancelado ni ausente
turno_activo(Id, Pac, Prof, Pr, Dia, Ini, Sala, Eq) :-
    turno(Id, Pac, Prof, Pr, Dia, Ini, Sala, Eq),
    estado(Id, E),
    \+ memberchk(E, [cancelado, ausente]).

% ---------------------------------------------------------------------
% 3. OCUPACION DE RECURSOS
% ---------------------------------------------------------------------
prof_ocupado(Prof, Dia, Ini, Fin) :-
    turno_activo(_, _, Prof, Pr2, Dia, I2, _, _),
    fin_turno(Pr2, I2, F2),
    solapan(Ini, Fin, I2, F2).

paciente_ocupado(Pac, Dia, Ini, Fin) :-
    turno_activo(_, Pac, _, Pr2, Dia, I2, _, _),
    fin_turno(Pr2, I2, F2),
    solapan(Ini, Fin, I2, F2).

sala_ocupada(Sala, Dia, Ini, FinR) :-
    turno_activo(_, _, _, Pr2, Dia, I2, Sala, _),
    fin_recurso(Pr2, I2, F2),
    solapan(Ini, FinR, I2, F2).

equipo_ocupado(Eq, Dia, Ini, FinR) :-
    Eq \== ninguno,
    turno_activo(_, _, _, Pr2, Dia, I2, _, Eq),
    fin_recurso(Pr2, I2, F2),
    solapan(Ini, FinR, I2, F2).

sala_para(Pr, Dia, Ini, Sala) :-
    practica(Pr, _, _, _, Tipo, _),
    sala(Sala, Tipo),
    fin_recurso(Pr, Ini, FinR),
    \+ sala_ocupada(Sala, Dia, Ini, FinR), !.

equipo_para(Pr, Dia, Ini, Eq) :-
    practica(Pr, _, _, _, _, Req),
    (   Req == ninguno
    ->  Eq = ninguno
    ;   equipo(Eq, Req),
        fin_recurso(Pr, Ini, FinR),
        \+ equipo_ocupado(Eq, Dia, Ini, FinR)
    ), !.

% ---------------------------------------------------------------------
% 4. VALIDACION Y EXPLICACION
% ---------------------------------------------------------------------
% slot_valido es determinista. Si tiene exito, el turno se puede dar
slot_valido(Pac, Prof, Pr, Dia, Ini, Sala, Eq) :-
    puede_atender(Prof, Pr),
    cubre(Pac, Pr),
    fin_turno(Pr, Ini, Fin),
    en_horario(Prof, Dia, Ini, Fin),
    \+ prof_ocupado(Prof, Dia, Ini, Fin),
    \+ paciente_ocupado(Pac, Dia, Ini, Fin),
    sala_para(Pr, Dia, Ini, Sala),
    equipo_para(Pr, Dia, Ini, Eq), !.

% rechazo/6 devuelve el PRIMER motivo por el que el turno no se puede dar
rechazo(Pac, Prof, Pr, Dia, Ini, Motivo) :-
    fin_turno(Pr, Ini, Fin),
    (   \+ puede_atender(Prof, Pr)              -> Motivo = no_especialidad
    ;   \+ cubre(Pac, Pr)                       -> Motivo = no_cobertura
    ;   \+ en_horario(Prof, Dia, Ini, Fin)      -> Motivo = fuera_de_horario
    ;   prof_ocupado(Prof, Dia, Ini, Fin)       -> Motivo = profesional_ocupado
    ;   paciente_ocupado(Pac, Dia, Ini, Fin)    -> Motivo = paciente_ocupado
    ;   \+ sala_para(Pr, Dia, Ini, _)           -> Motivo = sin_sala
    ;   \+ equipo_para(Pr, Dia, Ini, _)         -> Motivo = sin_equipo
    ;   Motivo = desconocido
    ), !.

nuevo_id(Id) :-
    retract(contador(N)), Id is N + 1, assertz(contador(Id)).

% agendar/6  Res = [ok,Id,Sala,Equipo]  o  [rechazo,Motivo]
agendar(Pac, Prof, Pr, Dia, Ini, Res) :-
    (   slot_valido(Pac, Prof, Pr, Dia, Ini, Sala, Eq)
    ->  nuevo_id(Id),
        assertz(turno(Id, Pac, Prof, Pr, Dia, Ini, Sala, Eq)),
        assertz(estado(Id, solicitado)),
        Res = [ok, Id, Sala, Eq]
    ;   rechazo(Pac, Prof, Pr, Dia, Ini, M),
        Res = [rechazo, M]
    ).

% candidato/7 genera turnos posibles en orden cronologico
candidato(Pac, Pr, Dias, Prof, Dia, Ini, Sala, Eq) :-
    dia(Dia), memberchk(Dia, Dias),
    slot(Ini),
    puede_atender(Prof, Pr),
    slot_valido(Pac, Prof, Pr, Dia, Ini, Sala, Eq).

% proponer/5  hasta N opciones  [[Prof,Dia,Ini],...]
proponer(Pac, Pr, Dias, N, Ops) :-
    findnsols(N, [Prof, Dia, Ini],
              candidato(Pac, Pr, Dias, Prof, Dia, Ini, _, _), Ops), !.

% ---------------------------------------------------------------------
% 5. CICLO DE VIDA DEL TURNO  (AFD)
%    transicion(EstadoActual, Evento, EstadoNuevo)
%    estados finales: atendido, ausente, cancelado
% ---------------------------------------------------------------------
transicion(solicitado, confirmar,   confirmado).
transicion(solicitado, cancelar,    cancelado).
transicion(confirmado, atender,     atendido).
transicion(confirmado, no_asistio,  ausente).
transicion(confirmado, cancelar,    cancelado).

cambiar_estado(Id, Ev, Nuevo) :-
    estado(Id, Act),
    transicion(Act, Ev, Nuevo),
    retract(estado(Id, Act)),
    assertz(estado(Id, Nuevo)).

% ---------------------------------------------------------------------
% 6. VERIFICADOR DE AGENDA  (certificado NP, tiempo polinomial O(n^2))
% ---------------------------------------------------------------------
conflicto(T1, T2, Recurso) :-
    turno_activo(T1, P1, Pf1, Pr1, D, I1, S1, E1),
    turno_activo(T2, P2, Pf2, Pr2, D, I2, S2, E2),
    T1 @< T2,
    fin_turno(Pr1, I1, F1),   fin_turno(Pr2, I2, F2),
    fin_recurso(Pr1, I1, R1), fin_recurso(Pr2, I2, R2),
    (   Pf1 == Pf2, solapan(I1, F1, I2, F2), Recurso = [profesional, Pf1]
    ;   P1  == P2,  solapan(I1, F1, I2, F2), Recurso = [paciente, P1]
    ;   S1  == S2,  solapan(I1, R1, I2, R2), Recurso = [sala, S1]
    ;   E1  == E2,  E1 \== ninguno, solapan(I1, R1, I2, R2), Recurso = [equipo, E1]
    ).

violacion(Id, Motivo) :-
    turno_activo(Id, Pac, Prof, Pr, Dia, Ini, _, _),
    fin_turno(Pr, Ini, Fin),
    (   \+ puede_atender(Prof, Pr)         , Motivo = no_especialidad
    ;   \+ cubre(Pac, Pr)                  , Motivo = no_cobertura
    ;   \+ en_horario(Prof, Dia, Ini, Fin) , Motivo = fuera_de_horario
    ).

% verificar/1  Res = [Conflictos, Violaciones]
verificar([Conf, Viol]) :-
    findall([T1, T2, R], conflicto(T1, T2, R), Conf),
    findall([Id, M], violacion(Id, M), Viol).

agenda_valida :- verificar([[], []]).

% ---------------------------------------------------------------------
% 7. ASIGNACION DE UN LOTE DE PEDIDOS  (backtracking, problema NP)
%    lote(+Pedidos, +Dias, +Limite, -Res)
%    Pedidos = [[Pac,Pr],...]
%    Res = [ok,Ids,Nodos] | [fallo,[],Nodos] | [limite,[],Nodos]
% ---------------------------------------------------------------------
contar_nodo :-
    nb_getval(nodos, N0), N is N0 + 1, nb_setval(nodos, N),
    nb_getval(limite, L),
    (   N > L -> throw(limite_excedido) ; true ).

asignar([], _, []).
asignar([[P, Pr] | R], Dias, [Id | Ids]) :-
    candidato(P, Pr, Dias, Prof, Dia, Ini, Sala, Eq),
    contar_nodo,
    nuevo_id(Id),
    assertz(turno(Id, P, Prof, Pr, Dia, Ini, Sala, Eq)),
    assertz(estado(Id, solicitado)),
    (   asignar(R, Dias, Ids)
    ->  true
    ;   retract(turno(Id, P, Prof, Pr, Dia, Ini, Sala, Eq)),
        retract(estado(Id, solicitado)),
        fail
    ).

limpiar_desde(C0) :-
    forall(( turno(Id, _, _, _, _, _, _, _), Id > C0 ),
           ( retractall(turno(Id, _, _, _, _, _, _, _)),
             retractall(estado(Id, _)) )).

lote(Pedidos, Dias, Limite, Res) :-
    contador(C0),
    nb_setval(nodos, 0), nb_setval(limite, Limite),
    catch(
        (   asignar(Pedidos, Dias, Ids)
        ->  nb_getval(nodos, N), Res = [ok, Ids, N]
        ;   nb_getval(nodos, N), Res = [fallo, [], N]
        ),
        limite_excedido,
        (   nb_getval(nodos, N), Res = [limite, [], N] )),
    (   Res = [ok | _] -> true ; limpiar_desde(C0) ).

% imposibles(+Pedidos, +Dias, -Imp)
%    Pedidos que no tienen NINGUN horario posible ni siquiera solos, por ejemplo porque la obra
%    social no cubre la practica. Se detectan antes de buscar, para no gastar el backtracking
%    en un problema sin solucion y para poder decirle a la persona cual es el pedido y por que.
%    Imp = [[Pac,Pr,Motivo],...]  con Motivo = no_cobertura | no_especialidad | sin_horario
imposibles(Pedidos, Dias, Imp) :-
    findall([P, Pr, M],
            (   member([P, Pr], Pedidos),
                \+ candidato(P, Pr, Dias, _, _, _, _, _),
                motivo_imposible(P, Pr, M)
            ), Imp).

motivo_imposible(P, Pr, M) :-
    (   \+ cubre(P, Pr)          -> M = no_cobertura
    ;   \+ puede_atender(_, Pr)  -> M = no_especialidad
    ;   M = sin_horario
    ).

% lote_validado/4  igual que lote/4 pero primero descarta los pedidos imposibles
%    Res = [imposible, Imp, 0] | los mismos resultados de lote/4
lote_validado(Pedidos, Dias, Limite, Res) :-
    imposibles(Pedidos, Dias, Imp),
    (   Imp \== []
    ->  Res = [imposible, Imp, 0]
    ;   lote(Pedidos, Dias, Limite, Res)
    ).

% ---------------------------------------------------------------------
% 8. ROTACION ENTRE SEDES  (Problema del viajante)
% ---------------------------------------------------------------------
sede(central, 'Sede Central').
sede(norte,   'Sede Norte').
sede(sur,     'Sede Sur').
sede(oeste,   'Sede Oeste').
sede(este,    'Sede Este').
sede(costa,   'Sede Costa').

base(central).

% dist(A,B,Minutos) simetrica
dist(central, norte, 25).  dist(central, sur,   30).
dist(central, oeste, 20).  dist(central, este,  35).
dist(central, costa, 50).  dist(norte,  sur,    45).
dist(norte,   oeste, 30).  dist(norte,  este,   22).
dist(norte,   costa, 40).  dist(sur,    oeste,  28).
dist(sur,     este,  24).  dist(sur,    costa,  38).
dist(oeste,   este,  48).  dist(oeste,  costa,  60).
dist(este,    costa, 26).

d(A, B, M) :- dist(A, B, M) ; dist(B, A, M).

% sedes que cubre cada profesional en la semana
rota(dr_garcia, [norte, sur, oeste, este]).
rota(dra_lopez, [norte, sur, oeste, este, costa]).
rota(lic_mora,  [sur, costa, este]).

costo_ruta([_], 0).
costo_ruta([A, B | R], C) :-
    d(A, B, M), costo_ruta([B | R], C0), C is C0 + M.

% mejor_ruta/4  fuerza bruta O(n!) sobre todas las permutaciones
mejor_ruta(Origen, Sedes, Ruta, Costo) :-
    aggregate_all(min(C, R),
        (   permutation(Sedes, P),
            append([[Origen], P, [Origen]], R),
            costo_ruta(R, C) ),
        min(Costo, Ruta)).

ruta_prof(Prof, Ruta, Costo) :-
    base(B), rota(Prof, Sedes), mejor_ruta(B, Sedes, Ruta, Costo).

% ---------------------------------------------------------------------
% 9. UTILIDADES
% ---------------------------------------------------------------------
lista_turnos(L) :-
    findall([Id, Pac, Prof, Pr, Dia, Ini, Sala, Eq, E],
            ( turno(Id, Pac, Prof, Pr, Dia, Ini, Sala, Eq), estado(Id, E) ), L).

% restaurar(+Id,...,+Estado)  recarga un turno guardado y deja el contador en el mayor Id
restaurar(Id, Pac, Prof, Pr, Dia, Ini, Sala, Eq, E) :-
    assertz(turno(Id, Pac, Prof, Pr, Dia, Ini, Sala, Eq)),
    assertz(estado(Id, E)),
    retract(contador(N)),
    M is max(N, Id),
    assertz(contador(M)).

reiniciar :-
    retractall(turno(_, _, _, _, _, _, _, _)),
    retractall(estado(_, _)),
    retractall(contador(_)),
    assertz(contador(0)).

:- initialization(reiniciar).
