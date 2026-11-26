"""Validación común para la web, el asistente y MCP; no usa assert."""
from decimal import Decimal, InvalidOperation


def numero(value, nombre, minimo, maximo, entero=False):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f'{nombre}: ingrese un número válido.')
    try:
        n = Decimal(str(value))
        if not n.is_finite() or not Decimal(str(minimo)) <= n <= Decimal(str(maximo)):
            raise ValueError(f'{nombre}: debe estar entre {minimo} y {maximo}.')
        if n != n.quantize(Decimal('1' if entero else '0.001')):
            raise ValueError(f'{nombre}: use ' + ('un entero.' if entero else 'hasta tres decimales.'))
    except (InvalidOperation, OverflowError):
        raise ValueError(f'{nombre}: ingrese un número válido.') from None
    return int(n) if entero else float(n)


def normalizar_modelo(m):
    if not isinstance(m, dict):
        raise ValueError('Modelo inválido.')
    estaciones = m.get('estaciones')
    if not isinstance(estaciones, list) or not 1 <= len(estaciones) <= 6:
        raise ValueError('El modelo requiere entre 1 y 6 estaciones.')
    modo = m.get('modo_operarios', 'compartidos')
    if modo not in ('compartidos', 'asignados'):
        raise ValueError('Modalidad de operarios inválida.')
    n = numero(m.get('operarios'), 'Operarios', 1, 30, entero=True)
    ss = []
    for i, s in enumerate(estaciones, 1):
        if not isinstance(s, dict) or not isinstance(s.get('nombre'), str):
            raise ValueError(f'Estación {i}: nombre inválido.')
        nombre = s['nombre'].strip()
        if not nombre or len(nombre) > 80:
            raise ValueError(f'Estación {i}: nombre de 1 a 80 caracteres.')
        e = {'nombre': nombre, 'tiempo': numero(s.get('tiempo'), f'Tiempo estación {i}', .1, 1440)}
        if modo == 'asignados':
            e['operarios'] = numero(s.get('operarios', 1), f'Operarios estación {i}', 1, 30, entero=True)
        ss.append(e)
    if modo == 'asignados' and sum(s['operarios'] for s in ss) != n:
        raise ValueError('La asignación debe coincidir con el total de operarios.')
    return {'estaciones': ss, 'operarios': n,
            'horas': numero(m.get('horas'), 'Horas', .001, 24),
            'llegada': numero(m.get('llegada'), 'Intervalo de llegada', .1, 1440),
            'modo_operarios': modo}
