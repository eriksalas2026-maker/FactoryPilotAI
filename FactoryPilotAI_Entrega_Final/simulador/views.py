import json
import logging
from copy import deepcopy
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.views.decorators.csrf import ensure_csrf_cookie
from django.core.exceptions import RequestDataTooBig
from .models import Modelo
from .motor import DEFAULT, simular, comparar
from .validacion import normalizar_modelo
from .comandos import interpretar_reglas, OrdenNoReconocida
from .asistente_ia import interpretar_instruccion

log = logging.getLogger(__name__)


@require_GET
@ensure_csrf_cookie
def home(request):
    return render(request, 'index.html')


def api(request):
    if request.method != 'POST':
        response = JsonResponse({'error': 'Use POST.'}, status=405)
        response['Allow'] = 'POST'
        return response
    if request.content_type != 'application/json':
        return JsonResponse({'error': 'Se requiere JSON.'}, status=415)
    try:
        if len(request.body) > 32768:
            return JsonResponse({'error': 'Solicitud demasiado grande.'}, status=413)
        d = json.loads(request.body)
        if not isinstance(d, dict):
            raise ValueError('Solicitud inválida.')
        a = d.get('accion')
        if a == 'listar':
            return JsonResponse({'modelos': list(Modelo.objects.order_by('nombre').values('nombre', 'datos'))})
        if a not in ('simular', 'comparar', 'guardar', 'asistente', 'confirmar_asistente'):
            raise ValueError('Acción desconocida.')
        m = normalizar_modelo(d.get('modelo', deepcopy(DEFAULT)))
        if a == 'simular':
            return JsonResponse(simular(m))
        if a == 'comparar':
            return JsonResponse({'escenarios': comparar(m)})
        if a == 'guardar':
            nombre = d.get('nombre')
            if not isinstance(nombre, str) or not 1 <= len(nombre.strip()) <= 120:
                raise ValueError('Nombre del modelo: 1 a 120 caracteres.')
            _, creado = Modelo.objects.update_or_create(nombre=nombre.strip(), defaults={'datos': m})
            return JsonResponse({'ok': True, 'creado': creado, 'mensaje': 'Modelo guardado.' if creado else 'Modelo actualizado.'})
        texto = d.get('texto')
        if not isinstance(texto, str) or not 1 <= len(texto.strip()) <= 500:
            raise ValueError('Ingrese una instrucción de 1 a 500 caracteres.')
        if a == 'confirmar_asistente':
            return JsonResponse(ejecutar_orden(texto, m, 'Propuesta de IA confirmada'))
        modo = d.get('modo_ia', 'auto')
        if modo not in ('auto', 'reglas', 'ollama'):
            raise ValueError('Modo de asistente inválido.')
        if modo != 'ollama':
            try:
                return JsonResponse(ejecutar_orden(texto, m, 'Asistente por reglas'))
            except OrdenNoReconocida:
                if modo == 'reglas':
                    raise
        # Nunca ejecutar una inferencia sin mostrar la propuesta y obtener confirmación.
        try:
            propuesta = interpretar_instruccion(texto, m)
        except Exception:
            log.warning('Ollama no disponible o respuesta inválida.', exc_info=False)
            # En modo IA, una orden exacta sigue siendo utilizable con reglas.
            try:
                return JsonResponse(ejecutar_orden(texto, m, 'Asistente por reglas (Ollama no disponible)'))
            except OrdenNoReconocida:
                raise ValueError('Ollama no disponible. Revise el modelo local o utilice los comandos de ejemplo.') from None
        if not propuesta:
            raise ValueError('La IA no encontró una instrucción válida. Reformule la orden.')
        _, accion, cambios, canon = interpretar_reglas(propuesta, m)
        resumen = cambios + ({'simular': ['Ejecutar simulación'], 'comparar': ['Comparar escenarios']}.get(accion, []))
        return JsonResponse({'modelo': m, 'propuesta': canon, 'cambios': resumen,
                             'mensaje': 'Ollama generó una propuesta. Revísela antes de aplicar.'})
    except RequestDataTooBig:
        return JsonResponse({'error': 'Solicitud demasiado grande.'}, status=413)
    except (ValueError, TypeError, KeyError) as e:
        return JsonResponse({'error': str(e) if isinstance(e, ValueError) else 'Datos incompletos o inválidos.'}, status=400)
    except Exception:
        log.exception('Error interno en API FactoryPilot')
        return JsonResponse({'error': 'Error interno. Consulte la terminal del servidor.'}, status=500)


def ejecutar_orden(texto, modelo, origen):
    nuevo, accion, cambios, _ = interpretar_reglas(texto, modelo)
    out = {'modelo': nuevo, 'origen': origen}
    if accion == 'comparar':
        out['escenarios'] = comparar(nuevo)
        cambios.append('Comparación calculada')
    elif accion == 'simular':
        r = simular(nuevo)
        out['resultado'] = r
        cambios += [f"Simulación completada: {r['produccion']} unidades", f"Espera media: {r['espera']} min", f"Pendientes: {r['pendientes']}"]
    out['mensaje'] = origen + ': ' + '. '.join(cambios)
    return out
