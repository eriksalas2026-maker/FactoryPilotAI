"""Puerta de acceso para demostraciones HTTPS compartidas; no sustituye cuentas individuales."""
import base64
import binascii
import hmac
from django.conf import settings
from django.http import HttpResponse


class DemoAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host().split(':')[0].lower()

        if settings.EXTERNAL_HOST:
            if host != settings.EXTERNAL_HOST or not request.is_secure():
                return HttpResponse(
                    'Use el dominio HTTPS autorizado.',
                    status=403
                )

            if not settings.PUBLIC_ACCESS:
                auth = request.headers.get('Authorization', '')

                try:
                    if not auth.startswith('Basic '):
                        raise ValueError()

                    usuario, clave = base64.b64decode(
                        auth[6:], validate=True
                    ).decode('utf-8').split(':', 1)

                    valido = (
                        hmac.compare_digest(usuario.encode(), b'demo')
                        and hmac.compare_digest(
                            clave.encode(),
                            settings.DEMO_PASSWORD.encode()
                        )
                    )

                except (ValueError, UnicodeError, binascii.Error):
                    valido = False

                if not valido:
                    response = HttpResponse(
                        'Acceso autorizado para la demostración.',
                        status=401
                    )
                    response['WWW-Authenticate'] = (
                        'Basic realm="FactoryPilot AI", charset="UTF-8"'
                    )
                    response['Cache-Control'] = 'no-store'
                    return response

        response = self.get_response(request)

        if settings.EXTERNAL_HOST:
            response['Cache-Control'] = 'no-store'

        return response