from decimal import Decimal
import uuid
from django.test import TestCase
from core.super.services.payment_processors import get_processor, CashPaymentProcessor, CardPaymentProcessor, TransferPaymentProcessor
from core.super.services.idempotency_service import IdempotencyService
from core.super.models import Sale, Customer, Seller, PaymentMethod


class PaymentProcessorTestCase(TestCase):
    def test_cash_processor_calculates_received_and_change(self):
        processor = get_processor('efectivo')
        self.assertIsInstance(processor, CashPaymentProcessor)

        total = Decimal('100.00')
        post_data = {'amount_received': '150.00'}
        received, change = processor.calculate_received_and_change(total, post_data)
        self.assertEqual(received, Decimal('150.00'))
        self.assertEqual(change, Decimal('50.00'))

    def test_card_processor_returns_total_no_change(self):
        processor = get_processor('tarjeta de crédito')
        self.assertIsInstance(processor, CardPaymentProcessor)
        total = Decimal('100.00')
        received, change = processor.calculate_received_and_change(total, {})
        self.assertEqual(received, total)
        self.assertEqual(change, Decimal('0.00'))

    def test_unknown_processor_falls_back_to_cash(self):
        processor = get_processor('cheque no válido')
        self.assertIsInstance(processor, CashPaymentProcessor)


class IdempotencyServiceTestCase(TestCase):
    def test_singleton_instance(self):
        s1 = IdempotencyService()
        s2 = IdempotencyService()
        self.assertIs(s1, s2)

    def test_parse_key_valid_and_invalid(self):
        valid_id = str(uuid.uuid4())
        parsed = IdempotencyService().parse_key(valid_id)
        self.assertEqual(str(parsed), valid_id)

        parsed_none = IdempotencyService().parse_key('invalid-uuid-0000')
        self.assertIsNone(parsed_none)

    def test_find_existing_sale_by_idempotency_key(self):
        sale = Sale.objects.create(total=Decimal('5.00'))
        key = uuid.uuid4()
        sale.idempotency_key = key
        sale.save()

        found = IdempotencyService().find_existing(key)
        self.assertEqual(found.pk, sale.pk)

        missing = IdempotencyService().find_existing(uuid.uuid4())
        self.assertIsNone(missing)



# ─────────────────────────────────────────────────────────────────────
# Tests de los controles de seguridad corregidos (datos ficticios)
# ─────────────────────────────────────────────────────────────────────
import json
from datetime import timedelta
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from core.security.models import User
from core.security.validators import validate_image_upload, MAX_IMAGE_SIZE
from core.super.form.profile import ProfileInfoForm
from core.super.models import Product, SaleDetail
from core.super.services.checkout_service import parse_quantity, mask_card, mask_account


class ProfileEmailTakeoverTests(TestCase):
    """#2: no se puede adoptar la ficha Customer de otra persona cambiando el email."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='ana_demo', email='ana@ejemplo.com', password='Clave-Demo-123!')
        Customer.objects.create(dni='0000000001', email='ana@ejemplo.com', name='Ana')
        Customer.objects.create(
            dni='0000000002', email='victima@ejemplo.com', name='Victima',
            discount_percentage=Decimal('20.00'),
            discount_expiry=timezone.localdate() + timedelta(days=30))

    def _form(self, email):
        return ProfileInfoForm(data={
            'first_name': 'Ana', 'last_name': 'Demo', 'email': email,
            'phone_number': '', 'address': '', 'date_of_birth': '', 'gender': '',
            'current_password': 'Clave-Demo-123!',
        }, instance=self.user)

    def test_rechaza_email_de_otro_customer(self):
        form = self._form('VICTIMA@ejemplo.com')
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_permite_mantener_su_propio_email(self):
        self.assertTrue(self._form('ana@ejemplo.com').is_valid())


class MaskingTests(TestCase):
    """#6: el servidor nunca guarda el número completo de tarjeta o cuenta."""

    def test_tarjeta_completa_queda_enmascarada(self):
        self.assertEqual(mask_card('4111111111111111'), '4111 XXXX XXXX 1111')
        self.assertEqual(mask_card('4111 XXXX XXXX 1111'), '4111 XXXX XXXX 1111')
        self.assertEqual(mask_card(''), '')

    def test_cuenta_completa_queda_enmascarada(self):
        self.assertEqual(mask_account('2200123456'), 'XXX456')
        self.assertEqual(mask_account(None), '')


class ParseQuantityTests(TestCase):
    """#5: solo enteros entre 1 y el máximo."""

    def test_valores_validos(self):
        self.assertEqual(parse_quantity('1'), 1)
        self.assertEqual(parse_quantity(1000), 1000)

    def test_valores_invalidos(self):
        for bad in (-5, 0, 1001, 'abc', None):
            with self.assertRaises(ValueError):
                parse_quantity(bad)


@override_settings(SECURE_SSL_REDIRECT=False)
class AdminSalePriceTests(TestCase):
    """#4 y #5: la venta del admin usa precios y totales del servidor."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username='admin_demo', email='admin@ejemplo.com', password='Clave-Demo-123!')
        self.client.force_login(self.admin)
        self.product = Product.objects.create(
            name='Producto Demo', price=Decimal('10.00'), stock=50, barcode='0000000000001')

    def _post(self, details, discount='0'):
        payload = {'discount': discount, 'subtotal': '0.01', 'iva': '0', 'total': '0.01',
                   'details': details}
        return self.client.post(reverse('super:sale_create'), data=json.dumps(payload),
                                content_type='application/json')

    def test_ignora_precio_y_total_del_navegador(self):
        resp = self._post([{'product': self.product.pk, 'quantity': 2,
                            'price': '0.01', 'subtotal': '0.02'}])
        self.assertEqual(resp.status_code, 200)
        sale = Sale.objects.get()
        detail = SaleDetail.objects.get(sale=sale)
        self.assertEqual(detail.price, Decimal('10.00'))
        self.assertEqual(sale.subtotal, Decimal('20.00'))
        self.assertEqual(sale.total, Decimal('23.00'))

    def test_cantidad_negativa_no_suma_stock_ni_deja_venta(self):
        resp = self._post([{'product': self.product.pk, 'quantity': -100}])
        self.assertEqual(resp.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 50)
        self.assertFalse(Sale.objects.exists())

    def test_descuento_mayor_al_total_se_rechaza(self):
        resp = self._post([{'product': self.product.pk, 'quantity': 1}], discount='999')
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(Sale.objects.exists())


@override_settings(SECURE_SSL_REDIRECT=False)
class AccessControlTests(TestCase):
    """#1: escáner con login y productos inactivos ocultos al público."""

    def test_producto_inactivo_no_visible_para_visitante(self):
        p = Product.objects.create(name='Oculto', price=Decimal('1.00'), state=False,
                                   barcode='0000000000002')
        resp = self.client.get(reverse('super:product_detail', args=[p.pk]))
        self.assertEqual(resp.status_code, 404)

    def test_escaner_exige_login(self):
        resp = self.client.get(reverse('super:scan_barcode'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('security:login'), resp['Location'])


class ImageUploadValidatorTests(TestCase):
    """#12: tamaño y extensión de imágenes subidas."""

    def test_rechaza_imagen_grande(self):
        big = SimpleUploadedFile('foto.jpg', b'0' * (MAX_IMAGE_SIZE + 1), content_type='image/jpeg')
        with self.assertRaises(ValidationError):
            validate_image_upload(big)

    def test_rechaza_extension_no_permitida(self):
        f = SimpleUploadedFile('foto.svg', b'<svg/>', content_type='image/svg+xml')
        with self.assertRaises(ValidationError):
            validate_image_upload(f)

    def test_acepta_imagen_pequena(self):
        f = SimpleUploadedFile('foto.png', b'0' * 100, content_type='image/png')
        validate_image_upload(f)  # no lanza


# ─────────────────────────────────────────────────────────────────────
# Ronda 3 · CSRF, carrito por POST, contacto, errores y webhook
# ─────────────────────────────────────────────────────────────────────
import hashlib
import hmac
from unittest.mock import patch
from django.core import mail
from django.core.cache import cache
from django.contrib.messages import get_messages
from django.test import Client
from core.super.models import Cart, CartItem


@override_settings(SECURE_SSL_REDIRECT=False)
class ChatbotCsrfTests(TestCase):
    def test_post_sin_token_csrf_es_rechazado(self):
        client = Client(enforce_csrf_checks=True)
        resp = client.post(reverse('super:chatbot_api'), data='{"message": "hola"}',
                           content_type='application/json')
        self.assertEqual(resp.status_code, 403)


@override_settings(SECURE_SSL_REDIRECT=False)
class CartPostOnlyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='cliente_demo', email='c@ejemplo.com',
                                             password='Clave-Demo-123!')
        self.client.force_login(self.user)
        self.product = Product.objects.create(name='Producto Demo', price=Decimal('2.00'),
                                              stock=10, barcode='0000000000003')

    def test_get_no_modifica_el_carrito(self):
        resp = self.client.get(reverse('super:add_to_cart', args=[self.product.pk]))
        self.assertEqual(resp.status_code, 405)
        self.assertFalse(CartItem.objects.exists())

    def test_post_agrega_al_carrito(self):
        resp = self.client.post(reverse('super:add_to_cart', args=[self.product.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(CartItem.objects.get().quantity, 1)

    def test_eliminar_solo_por_post(self):
        cart = Cart.objects.create(user=self.user)
        item = CartItem.objects.create(cart=cart, product=self.product, quantity=1)
        self.assertEqual(self.client.get(reverse('super:remove_from_cart', args=[item.pk])).status_code, 405)
        self.assertTrue(CartItem.objects.filter(pk=item.pk).exists())
        self.client.post(reverse('super:remove_from_cart', args=[item.pk]))
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())


@override_settings(SECURE_SSL_REDIRECT=False, EMAIL_HOST_USER='buzon@ejemplo.com',
                   DEFAULT_FROM_EMAIL='no-reply@ejemplo.com',
                   EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class ContactFormTests(TestCase):
    def setUp(self):
        cache.clear()

    def _post(self, **overrides):
        data = {'name': 'Persona Demo', 'email': 'persona@ejemplo.com',
                'subject': 'Consulta', 'message': 'Hola'}
        data.update(overrides)
        return self.client.post(reverse('super:contact'), data)

    def test_html_del_usuario_llega_escapado(self):
        self._post(message='<a href="http://malo.ejemplo">clic</a>')
        self.assertEqual(len(mail.outbox), 1)
        html = mail.outbox[0].alternatives[0][0]
        self.assertNotIn('<a href="http://malo.ejemplo">', html)
        self.assertIn('&lt;a href=', html)
        self.assertEqual(mail.outbox[0].reply_to, ['persona@ejemplo.com'])

    def test_email_invalido_no_se_envia(self):
        self._post(email='no-es-un-email')
        self.assertEqual(len(mail.outbox), 0)

    def test_limite_de_envios(self):
        for _ in range(5):
            self._post()
        self.assertEqual(self._post().status_code, 403)


@override_settings(SECURE_SSL_REDIRECT=False)
class ErrorLeakTests(TestCase):
    def test_checkout_no_muestra_detalle_interno(self):
        user = User.objects.create_user(username='cliente_err', email='e@ejemplo.com',
                                        password='Clave-Demo-123!')
        self.client.force_login(user)
        with patch.object(Cart.objects, 'get', side_effect=RuntimeError('secreto-interno')):
            resp = self.client.post(reverse('super:checkout'), {'accepted_terms': 'on'})
        msgs = ' '.join(str(m) for m in get_messages(resp.wsgi_request))
        self.assertNotIn('secreto-interno', msgs)
        self.assertIn('No pudimos procesar la compra', msgs)

    def test_detalle_venta_inexistente_da_404(self):
        admin = User.objects.create_superuser(username='admin_err', email='a@ejemplo.com',
                                              password='Clave-Demo-123!')
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse('super:sale_detail', args=[999999])).status_code, 404)


@override_settings(SECURE_SSL_REDIRECT=False, WHATSAPP_APP_SECRET='secreto-ficticio')
class WhatsAppWebhookTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(enforce_csrf_checks=True)
        self.body = json.dumps({'entry': [{'changes': [{'value': {'statuses': []}}]}]})

    def test_firma_invalida_403(self):
        resp = self.client.post(reverse('super:whatsapp_webhook'), data=self.body,
                                content_type='application/json',
                                HTTP_X_HUB_SIGNATURE_256='sha256=000')
        self.assertEqual(resp.status_code, 403)
        self.assertIn(b'Firma', resp.content)

    def test_firma_valida_pasa_sin_csrf(self):
        sig = hmac.new(b'secreto-ficticio', self.body.encode(), hashlib.sha256).hexdigest()
        resp = self.client.post(reverse('super:whatsapp_webhook'), data=self.body,
                                content_type='application/json',
                                HTTP_X_HUB_SIGNATURE_256=f'sha256={sig}')
        self.assertEqual(resp.status_code, 200)
