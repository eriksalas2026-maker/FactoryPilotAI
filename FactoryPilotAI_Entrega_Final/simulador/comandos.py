"""Intérprete determinista. La IA solo propone texto; no ejecuta código."""
import re
import unicodedata
from copy import deepcopy
from .validacion import normalizar_modelo, numero

class OrdenNoReconocida(ValueError):
    pass

NUMEROS = dict(zip('cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte'.split(), range(21)))
NUMEROS.update(una=1, un=1, veintiuno=21, veintidos=22, veintitres=23, veinticuatro=24, veinticinco=25, veintiseis=26, veintisiete=27, veintiocho=28, veintinueve=29, treinta=30)
NUM = r'([+-]?\d+(?:[.,]\d+)?)'


def limpio(t):
    t = ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')
    t = re.sub(r'\b(' + '|'.join(NUMEROS) + r')\b', lambda m: str(NUMEROS[m[0]]), t)
    t = re.sub(r'\b(?:trabajadores?|empleados?|operadoras?)\b', 'operarios', t)
    t = re.sub(r'\bdisimula\b', 'simula', t)
    return re.sub(r'\s+', ' ', t).strip().strip('.!?')


def interpretar_reglas(texto, modelo):
    if not isinstance(texto, str) or not 1 <= len(texto.strip()) <= 500:
        raise ValueError('Ingrese una instrucción de 1 a 500 caracteres.')
    m = normalizar_modelo(modelo)
    t = limpio(texto)
    partes = re.split(r'\s*;\s*|\s+y\s+|,\s+(?=[a-z])', t)
    cambios, canon = [], []
    accion = None

    def asignados():
        m['modo_operarios'] = 'asignados'
        for s in m['estaciones']:
            s.setdefault('operarios', 1)
        m['operarios'] = sum(s['operarios'] for s in m['estaciones'])

    def indice(valor):
        if valor.isdigit():
            i = int(valor) - 1
            if 0 <= i < len(m['estaciones']):
                return i
        else:
            ids = [i for i, s in enumerate(m['estaciones']) if limpio(s['nombre']) == valor]
            if len(ids) == 1:
                return ids[0]
        raise ValueError('Estación inexistente o nombre ambiguo; use su número.')

    def set_accion(nueva):
        nonlocal accion
        if accion and accion != nueva:
            raise ValueError('Solicite simular o comparar en una sola orden.')
        accion = nueva

    def valor(x, nombre, a, b, entero=False):
        return numero(x.replace(',', '.'), nombre, a, b, entero)

    for p in partes:
        p = re.sub(r'^(?:por favor\s+|quiero\s+|necesito\s+|puedes\s+|por favor,\s+)+', '', p).strip()
        if re.fullmatch(r'(?:activa\s+|usar\s+)?operarios compartidos', p):
            m['modo_operarios'] = 'compartidos'; cambios.append('Operarios compartidos'); canon.append('operarios compartidos'); continue
        if re.fullmatch(r'(?:activa\s+|usar\s+)?operarios (?:por estacion|asignados)', p):
            asignados(); cambios.append('Operarios por estación'); canon.append('operarios por estación'); continue
        r = re.fullmatch(r'(?:asigna(?:r)?\s+|pon\s+|configura\s+)?' + NUM + r'\s*operarios?(?:\s+compartidos)?(?:\s+(?:a|en|para)\s+(?:la\s+)?estacion\s+(\d+))?(?:\s+(?:en|durante|por)\s+' + NUM + r'\s*horas?)?', p)
        if r:
            n = valor(r[1], 'Operarios', 1, 30, True)
            if r[2]:
                j = indice(r[2]); asignados(); m['estaciones'][j]['operarios'] = n; asignados()
                cambios.append(f'{n} operarios en estación {j+1}'); canon.append(f'asigna {n} operarios a estación {j+1}')
            else:
                m['operarios'] = n; m['modo_operarios'] = 'compartidos'; cambios.append(f'{n} operarios compartidos'); canon.append(f'asigna {n} operarios')
            if r[3]:
                h = valor(r[3], 'Horas', .001, 24); m['horas'] = h; cambios.append(f'Jornada: {h:g} horas'); canon.append(f'jornada {h:g} horas')
            continue
        r = re.fullmatch(r'(?:simula(?:r)?|ejecuta(?:r)? (?:la )?simulacion)(?:\s+(?:una jornada de\s+|durante\s+)?' + NUM + r'\s*horas?)?', p)
        if r:
            set_accion('simular')
            if r[1]:
                h = valor(r[1], 'Horas', .001, 24); m['horas'] = h; cambios.append(f'Jornada: {h:g} horas'); canon.append(f'simula {h:g} horas')
            else: canon.append('simula')
            continue
        r = re.fullmatch(r'(?:jornada(?: de)?|horas a|configura(?:r)? jornada(?: de)?)\s+' + NUM + r'\s*horas?', p)
        if r:
            h=valor(r[1], 'Horas', .001, 24); m['horas']=h; cambios.append(f'Jornada: {h:g} horas'); canon.append(f'jornada {h:g} horas'); continue
        if re.fullmatch(r'(?:compara(?:r)?(?: los)?(?: tres| 3)? (?:escenarios(?: de produccion)?|alternativas)|consulta(?:r)? (?:la )?produccion)', p):
            a='comparar' if p.startswith('compar') else 'simular'; set_accion(a); canon.append('compara escenarios' if a=='comparar' else 'simula'); continue
        r = re.fullmatch(r'(?:cambia(?:r)?\s+|reduce\s+|aumenta\s+|modifica\s+)?(?:el tiempo de\s+)?(?:la\s+)?(?:estacion\s+)?(.+?)\s+a\s+' + NUM + r'\s*min(?:utos?)?', p)
        if r:
            j=indice(r[1]); v=valor(r[2], 'Tiempo', .1, 1440); m['estaciones'][j]['tiempo']=v; cambios.append(f'Estación {j+1}: {v:g} minutos'); canon.append(f'estación {j+1} a {v:g} minutos'); continue
        r = re.fullmatch(r'(?:configura\s+)?llegadas? cada\s+' + NUM + r'\s*min(?:utos?)?', p)
        if r:
            v=valor(r[1], 'Llegada', .1, 1440); m['llegada']=v; cambios.append(f'Llegada cada {v:g} minutos'); canon.append(f'llegadas cada {v:g} minutos'); continue
        raise OrdenNoReconocida('Orden no reconocida. Use los ejemplos o solicite una propuesta de IA.')
    return normalizar_modelo(m), accion, cambios, '; '.join(canon)
