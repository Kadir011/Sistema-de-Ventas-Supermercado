"""
Vistas para el carrito de compras y el proceso de compra.
"""

from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.contrib import messages
from django.db import transaction
from django.db.models import F
import decimal
import uuid
from decimal import Decimal
import logging
from core.super.models import Cart, CartItem, Product, Customer, PaymentMethod, ProductAffinity
from core.super.services.checkout_service import CheckoutService, mask_card, mask_account
from core.super.services.payment_processors import get_processor
from core.super.services.idempotency_service import IdempotencyService
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)


@require_POST
@login_required
def add_to_cart(request, product_id):
    """Agrega un producto al carrito del usuario."""
    product = get_object_or_404(Product, pk=product_id, state=True)

    if product.stock <= 0:
        return JsonResponse({'success': False, 'error': 'Producto sin stock'}, status=400)

    if product.is_expired:
        return JsonResponse({'success': False, 'error': 'Este producto está caducado y no se puede vender'}, status=400)

    with transaction.atomic():
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart_item, item_created = CartItem.objects.select_for_update().get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': 1}
        )
        if not item_created:
            cart_item.refresh_from_db()
            if cart_item.quantity >= product.stock:
                return JsonResponse({'success': False, 'error': 'No hay suficiente stock'}, status=400)
            CartItem.objects.filter(pk=cart_item.pk).update(quantity=F('quantity') + 1)

    messages.success(request, f'{product.name} agregado al carrito')
    cart.refresh_from_db()
    return JsonResponse({'success': True, 'cart_count': cart.get_item_count()})


@require_POST
@login_required
def update_cart_item(request, item_id):
    """Actualiza la cantidad de un producto en el carrito."""
    if request.method == 'POST':
        cart_item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
        try:
            quantity = int(request.POST.get('quantity', 1))
        except (TypeError, ValueError):
            messages.error(request, 'Cantidad no válida')
            return redirect('super:cart')
        if quantity <= 0:
            cart_item.delete()
            messages.info(request, 'Producto eliminado del carrito')
        elif cart_item.product.is_expired:
            cart_item.delete()
            messages.error(request, f'{cart_item.product.name} caducó y fue eliminado del carrito')
        elif quantity > cart_item.product.stock:
            messages.error(request, f'Solo hay {cart_item.product.stock} unidades disponibles')
        else:
            cart_item.quantity = quantity
            cart_item.save()
            messages.success(request, 'Cantidad actualizada')
    return redirect('super:cart')


@require_POST
@login_required
def remove_from_cart(request, item_id):
    """Elimina un producto del carrito del usuario."""
    cart_item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    product_name = cart_item.product.name
    cart_item.delete()
    messages.success(request, f'{product_name} eliminado del carrito')
    return redirect('super:cart')


@login_required
def cart_count(request):
    """Devuelve el número de productos en el carrito del usuario."""
    try:
        cart = Cart.objects.get(user=request.user)
        count = cart.get_item_count()
    except Cart.DoesNotExist:
        count = 0
    return JsonResponse({'count': count})


class CartView(LoginRequiredMixin, TemplateView):
    """Vista de carrito de compras."""
    template_name = 'super/shop/cart.html'
    login_url = '/security/login/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            cart = Cart.objects.get(user=self.request.user)
            items = CartItem.objects.filter(cart=cart).select_related('product')
            context['cart'] = cart
            context['items'] = items
            context['subtotal'] = cart.get_subtotal()
            context['iva'] = cart.get_iva()
            context['total'] = cart.get_total()
            context['suggestions'] = self._get_combo_suggestions(items)
        except Cart.DoesNotExist:
            context['cart'] = None
            context['items'] = []
            context['subtotal'] = 0
            context['iva'] = 0
            context['total'] = 0
            context['suggestions'] = []
        context['title'] = 'Mi Carrito'
        return context

    def _get_combo_suggestions(self, cart_items):
        """
        Para cada producto ya en el carrito, busca su combinación más
        confiable (ProductAffinity) que el cliente todavía NO tenga en
        el carrito. Máximo 3 sugerencias, para no saturar la página.
        """
        product_ids_in_cart = {item.product_id for item in cart_items}
        if not product_ids_in_cart:
            return []

        affinities = (
            ProductAffinity.objects
            .filter(product_a_id__in=product_ids_in_cart)
            .exclude(product_b_id__in=product_ids_in_cart)
            .select_related('product_a', 'product_b')
            .order_by('-confidence')
        )

        seen_targets = set()
        suggestions = []
        for affinity in affinities:
            if affinity.product_b_id in seen_targets:
                continue
            seen_targets.add(affinity.product_b_id)
            suggestions.append({
                'product': affinity.product_b,
                'because_of': affinity.product_a,
                'confidence_pct': round(affinity.confidence * 100),
            })
            if len(suggestions) >= 3:
                break
        return suggestions


class CheckoutView(LoginRequiredMixin, TemplateView):
    """Vista de proceso de compra."""
    template_name = 'super/shop/checkout.html'
    login_url = '/security/login/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            cart = Cart.objects.get(user=self.request.user)
            items = CartItem.objects.filter(cart=cart).select_related('product')

            customer = Customer.objects.filter(email=self.request.user.email).first()

            # ── Información de descuento para el template ─────────────────────
            # Se muestra al cliente si tiene descuento vigente.
            # El cálculo real del total se hace en el POST (con método de pago ya
            # conocido). En el GET mostramos el descuento potencial máximo para
            # que el cliente sepa que tiene beneficio.
            discount_pct = Decimal('0.00')
            discount_active = False
            discount_expiry = None

            if customer and customer.has_active_discount():
                discount_pct = customer.discount_percentage
                discount_active = True
                discount_expiry = customer.discount_expiry

            cart_total = cart.get_total()
            # En el GET asumimos pago elegible (Efectivo/Tarjeta) para mostrar
            # el descuento potencial. Si el usuario elige Consumidor Final o
            # Transferencia, el JS ocultará la sección y el POST recalculará.
            discount_amount_preview = cart_total * (discount_pct / 100) if discount_active else Decimal('0.00')
            final_total_preview = cart_total - discount_amount_preview

            context['items'] = items
            context['subtotal'] = cart.get_subtotal()
            context['iva'] = cart.get_iva()
            context['discount'] = discount_amount_preview
            context['discount_pct'] = discount_pct
            context['discount_active'] = discount_active
            context['discount_expiry'] = discount_expiry
            context['total'] = final_total_preview
            context['total_sin_descuento'] = cart_total   # para el JS
            context['payment_methods'] = PaymentMethod.objects.all()
            context['customer_dni'] = customer.dni if customer else ''
            context['idempotency_key'] = str(uuid.uuid4())
            # Aviso preventivo en la página de checkout, por si algo caducó
            # mientras estaba en el carrito (el bloqueo real ocurre en el POST).
            context['expired_items'] = [item for item in items if item.product.is_expired]

        except Cart.DoesNotExist:
            pass

        context['title'] = 'Finalizar Compra'
        return context

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        idempotency_service = IdempotencyService()
        raw_key = request.POST.get('idempotency_key', '').strip()
        idempotency_key = idempotency_service.parse_key(raw_key)

        if idempotency_key:
            existing_sale = idempotency_service.find_existing(idempotency_key)
            if existing_sale:
                messages.info(request, 'Esta compra ya fue procesada.')
                return redirect('super:order_detail', pk=existing_sale.pk)

        if 'accepted_terms' not in request.POST:
            messages.error(
                request,
                'Debes aceptar los Términos de Servicio y la Política de Reembolsos para finalizar la compra.'
            )
            return redirect('super:checkout')

        try:
            service = CheckoutService()
            cart = Cart.objects.get(user=request.user)
            items = CartItem.objects.filter(cart=cart).select_related('product')

            if not items.exists():
                return redirect('super:cart')

            dni_type = request.POST.get('dni_type', 'personal')

            customer = service.resolve_customer(
                request.user,
                dni_type,
                request.POST.get('dni')
            )

            # Obtener el nombre del método de pago para validar descuento
            payment_method_id = request.POST.get('payment_method')
            payment_method = PaymentMethod.objects.get(id_payment_method=payment_method_id)

            totals = service.calculate_totals(
                cart,
                customer,
                payment_name=payment_method.name,
                dni_type=dni_type,
            )

            processor = get_processor(payment_method.name)
            amount_received, change = processor.calculate_received_and_change(totals['total'], request.POST)

            if amount_received < totals['total']:
                messages.error(request, 'Monto recibido insuficiente')
                return redirect('super:checkout')

            sale = service.create_sale(
                request.user,
                customer,
                payment_method_id,
                totals,
                amount_received,
                change,
                idempotency_key,
                card_number_masked=mask_card(request.POST.get('card_number_masked')),
                transfer_account_masked=mask_account(request.POST.get('transfer_account_masked')),
            )

            service.register_items(sale, items)
            cart.delete()

            messages.success(request, '¡Compra finalizada!')
            return redirect('super:order_detail', pk=sale.pk)

        except Customer.DoesNotExist:
            messages.error(request, 'Error al procesar el cliente')
            return redirect('super:checkout')
        except PaymentMethod.DoesNotExist:
            messages.error(request, 'Método de pago inválido')
            return redirect('super:checkout')
        except ValueError as e:
            messages.error(request, f'Error en los datos: {e}')
            return redirect('super:checkout')
        except decimal.InvalidOperation:
            messages.error(request, 'Revisa los montos ingresados.')
            return redirect('super:checkout')
        except Exception:
            logger.exception('Error inesperado en el checkout')
            messages.error(request, 'No pudimos procesar la compra. Inténtalo de nuevo.')
            return redirect('super:checkout')
