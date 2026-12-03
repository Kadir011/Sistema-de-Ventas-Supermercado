from django.core.cache import cache
from django.test import TestCase, RequestFactory, override_settings
from django.urls import reverse
from core.security.client_ip import get_client_ip
from core.security.models import User


@override_settings(SECURE_SSL_REDIRECT=False)
class LoginRateLimitTests(TestCase):
    """#9: bloqueo temporal por cuenta, aunque cambie la IP."""

    def setUp(self):
        cache.clear()
        User.objects.create_user(username='cliente_demo', email='demo@ejemplo.com',
                                 password='Clave-Demo-123!')

    def test_bloquea_tras_5_intentos_desde_ips_distintas(self):
        url = reverse('security:login')
        for i in range(5):
            resp = self.client.post(url, {'username': 'cliente_demo', 'password': 'mala'},
                                    REMOTE_ADDR=f'203.0.113.{i + 1}')
            self.assertNotEqual(resp.status_code, 403)
        resp = self.client.post(url, {'username': 'cliente_demo', 'password': 'mala'},
                                REMOTE_ADDR='203.0.113.99')
        self.assertEqual(resp.status_code, 403)


class ClientIpTests(TestCase):
    def test_usa_true_client_ip_valida(self):
        req = RequestFactory().get('/', HTTP_TRUE_CLIENT_IP='198.51.100.7', REMOTE_ADDR='10.0.0.1')
        self.assertEqual(get_client_ip(req), '198.51.100.7')

    def test_ignora_cabecera_no_valida(self):
        req = RequestFactory().get('/', HTTP_TRUE_CLIENT_IP='no-es-ip', REMOTE_ADDR='10.0.0.1')
        self.assertEqual(get_client_ip(req), '10.0.0.1')
