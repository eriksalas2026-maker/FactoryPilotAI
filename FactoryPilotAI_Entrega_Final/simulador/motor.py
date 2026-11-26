
import simpy
import copy
from statistics import mean
from .validacion import normalizar_modelo


DEFAULT = {
    'estaciones': [
        {'nombre': 'Preparación', 'tiempo': 4},
        {'nombre': 'Ensamblaje', 'tiempo': 6},
        {'nombre': 'Inspección', 'tiempo': 5}
    ],
    'operarios': 2,
    'horas': 8,
    'llegada': 4,
    'modo_operarios': 'compartidos'
}


def validar(m):
    normalizar_modelo(m)


def simular(m, incluir_eventos=True):

    m = normalizar_modelo(m)

    env = simpy.Environment()

    h = round(m['horas'] * 60000)
    n = int(m['operarios'])

    modo = m.get('modo_operarios', 'compartidos')

    estaciones = m['estaciones']

    stations = [
        simpy.Resource(env, capacity=1)
        for s in estaciones
    ]

    if modo == 'compartidos':

        ops = simpy.Resource(env, capacity=n)

        recursos = [
            ops for s in estaciones
        ]

    else:

        recursos = [
            simpy.Resource(
                env,
                capacity=int(s.get('operarios', 1))
            )
            for s in estaciones
        ]

    busy = [0.0] * len(stations)
    waits = [[] for s in stations]

    events = []
    done = []
    arrived = 0

    def log(i, j, state):

        if not incluir_eventos:
            return
        events.append([
            env.now / 1000,
            i,
            j,
            state
        ])

    def product(i):

        start = env.now

        for j, (s, r) in enumerate(
            zip(estaciones, stations)
        ):

            t = env.now

            log(i, j, 'espera')

            with r.request() as req:

                yield req

                with recursos[j].request() as op:

                    yield op

                    waits[j].append(env.now - t)

                    log(i, j, 'proceso')

                    d = round(s['tiempo'] * 1000)

                    busy[j] += max(
                        0, min(d, h - env.now)
                    )

                    yield env.timeout(d)

                    log(i, j, 'salida')

        done.append(env.now - start)

        log(i, -1, 'terminado')

    def arrivals():

        nonlocal arrived

        while env.now < h:

            arrived += 1

            env.process(product(arrived))

            yield env.timeout(
                round(m['llegada'] * 1000)
            )

    env.process(arrivals())

    env.run(until=h + 1)

    todas_esperas = [
        v for a in waits for v in a
    ]

    return {

        'produccion': len(done),

        'llegadas': arrived,

        'pendientes': arrived - len(done),

        'productividad': round(
            len(done) * 60000 / h, 2
        ),

        'espera': round(
            mean(todas_esperas) / 1000
            if todas_esperas else 0, 2
        ),

        'permanencia': round(
            mean(done) / 1000 if done else 0, 2
        ),

        'utilizacion_operarios': round(
            sum(busy) / h / n * 100, 2
        ),

        'modo_operarios': modo,

        'estaciones': [

            {
                'nombre': s['nombre'],

                'utilizacion': round(
                    b / h * 100, 2
                ),

                'espera': round(
                    mean(w) / 1000 if w else 0, 2
                ),

                'operarios_asignados': (
                    int(s.get('operarios', 1))
                    if modo == 'asignados'
                    else None
                )
            }

            for s, b, w in zip(
                estaciones, busy, waits
            )
        ],

        'eventos': events,
        'horizonte_minutos': h / 1000,
        'modelo': copy.deepcopy(m),

        'prediccion_5_jornadas': len(done) * 5

    }


def comparar(m):

    m = normalizar_modelo(m)

    a = copy.deepcopy(m)
    b = copy.deepcopy(m)

    cuello = max(
        range(len(m['estaciones'])),
        key=lambda j: float(
            m['estaciones'][j]['tiempo']
        )
    )

    if int(m['operarios']) < 30:

        a['operarios'] = int(m['operarios']) + 1

        b['operarios'] = int(m['operarios']) + 1

        if m.get('modo_operarios') == 'asignados':

            for modelo in [a, b]:

                estacion = modelo['estaciones'][cuello]

                estacion['operarios'] = (
                    int(estacion.get('operarios', 1)) + 1
                )

        nombre_a = 'Más operarios'

    else:

        nombre_a = 'Personal al límite permitido'

    s = b['estaciones'][cuello]

    s['tiempo'] = max(
        .1,
        round(float(s['tiempo']) * .8, 3)
    )

    return [

        {
            'nombre': nombre,
            'modelo': modelo,
            'resultado': simular(modelo, incluir_eventos=(nombre == 'Inicial'))
        }

        for nombre, modelo in [

            ('Inicial', m),

            (nombre_a, a),

            ('Mejora de estación', b)

        ]
    ]
