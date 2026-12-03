import json, hmac, hashlib
from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import get_user_model

from core.super.services.chat_context import ChatContextDirector
from core.super.services.ai_client import GeminiAIClient
from core.super.services.whatsapp_service import WhatsAppService
from core.super.views.chatbot import _build_customer_prompt, _build_guest_prompt
from django_ratelimit.decorators import ratelimit
from django.views.decorators.csrf import csrf_exempt

User = get_user_model()

_ai_client = GeminiAIClient(api_key=settings.GEMINI_API_KEY)

# TTL de la marca "ya se presentó a este número". Pasado este tiempo sin
# escribir, se vuelve a presentar — igual que hacen los bots de WhatsApp
# reales cuando el cliente reaparece después de un buen rato.
GREETED_CACHE_TTL = 60 * 60 * 6  # 6 horas


def _verify_signature(request) -> bool:
    """Verifica que el request venga realmente de Meta, comparando la firma
    HMAC-SHA256 que Meta envía en el header contra una firma calculada
    localmente con el App Secret (nunca se comparan directo por timing attack)."""
    signature_header = request.headers.get('X-Hub-Signature-256', '')
    if not signature_header.startswith('sha256=') or not settings.WHATSAPP_APP_SECRET:
        return False

    expected_signature = signature_header.split('sha256=')[1]
    computed_signature = hmac.new(
        key=settings.WHATSAPP_APP_SECRET.encode('utf-8'),
        msg=request.body,
        digestmod=hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected_signature, computed_signature)


@csrf_exempt
@ratelimit(key='ip', rate='30/m', method='POST', block=True)
def whatsapp_webhook(request):
    if request.method == 'GET':
        return _verify_webhook(request)
    if request.method == 'POST':
        if not _verify_signature(request):
            return HttpResponse('Firma inválida', status=403)
        return _handle_incoming_message(request)
    return HttpResponse(status=405)


def _verify_webhook(request):
    """Meta llama esto UNA VEZ al configurar el webhook, para confirmar que es tuyo."""
    mode = request.GET.get('hub.mode')
    token = request.GET.get('hub.verify_token')
    challenge = request.GET.get('hub.challenge')

    if mode == 'subscribe' and token == settings.WHATSAPP_VERIFY_TOKEN:
        return HttpResponse(challenge, content_type='text/plain')
    return HttpResponse('Token inválido', status=403)


def _handle_incoming_message(request):
    """Meta llama esto cada vez que alguien le escribe al número de WhatsApp."""
    try:
        data = json.loads(request.body)
        entry = data['entry'][0]['changes'][0]['value']

        if 'messages' not in entry:
            # Puede ser un evento de "mensaje leído"/estado, no un mensaje nuevo
            return JsonResponse({'status': 'ignored'})

        message = entry['messages'][0]
        from_number = message['from']  # ej: "593998222804", sin el "+"
        text = message.get('text', {}).get('body', '')

        if not text:
            WhatsAppService().send_message(
                from_number, "Por ahora solo puedo leer mensajes de texto 🙂"
            )
            return JsonResponse({'status': 'ok'})

        user = _find_user_by_phone(from_number)
        reply_text = _generate_reply(user, text, from_number)

        WhatsAppService().send_message(from_number, reply_text)
        return JsonResponse({'status': 'ok'})

    except (KeyError, IndexError, json.JSONDecodeError) as exc:
        print(f"[WhatsApp] Payload inesperado: {exc}")
        return JsonResponse({'status': 'error'}, status=200)  # 200 para que Meta no reintente


def _find_user_by_phone(phone_number: str):
    """
    Busca al User asociado a ese teléfono, comparando contra User.phone_number
    (no Customer.phone) porque ese es el campo que el cliente mantiene
    actualizado desde su propio perfil (ProfileInfoForm). Customer.phone solo
    se sincroniza una vez, al momento del registro, y puede quedar obsoleto
    si el cliente cambia su número después.

    Meta manda el número sin "+" y con código de país (ej: 593998222804).
    Comparamos por los últimos 9 dígitos para tolerar diferencias de formato
    (con/sin código de país, con/sin el 0 inicial ecuatoriano).
    """
    digits_only = ''.join(filter(str.isdigit, phone_number))
    local_digits = digits_only[-9:]

    return User.objects.filter(phone_number__icontains=local_digits).first()


def _is_first_contact(phone_number: str) -> bool:
    """
    True si este número no ha escrito en las últimas GREETED_CACHE_TTL horas
    (o nunca). Marca el número como "ya saludado" en el mismo paso.

    WhatsApp no manda `history` como el chat web — cada mensaje es un turno
    aislado — así que sin esto el bot se presentaría en TODOS los mensajes,
    no solo en el primero.
    """
    cache_key = f"whatsapp_greeted_{phone_number}"
    if cache.get(cache_key):
        return False
    cache.set(cache_key, True, GREETED_CACHE_TTL)
    return True


def _generate_reply(user, message_text: str, from_number: str) -> str:
    """
    Reutiliza EXACTAMENTE el mismo pipeline que ChatbotProxyView (chat web):
    ChatContextDirector arma el contexto por rol, el prompt correspondiente
    lo envuelve, y GeminiAIClient genera la respuesta real.

    Nota de alcance: WhatsApp no mantiene el `history` de la conversación
    (cada mensaje se trata como turno único, sin memoria de mensajes previos).
    Eso es una limitación consciente del MVP, no un error — se puede agregar
    después guardando el historial reciente por número de teléfono.
    """
    director = ChatContextDirector()

    if user is not None:
        ctx = director.build_for_role(role='customer', user=user)
        user_name = user.first_name or user.username
        system_prompt = _build_customer_prompt(user_name, ctx)
    else:
        ctx = director.build_for_role(role='guest')
        system_prompt = _build_guest_prompt(ctx)

    # El prompt base dice "preséntate si el historial está vacío" — como aquí
    # el historial SIEMPRE es [], esa condición se cumpliría en cada mensaje.
    # Sobreescribimos la instrucción explícitamente según si ya se presentó
    # o no a este número recientemente.
    if _is_first_contact(from_number):
        system_prompt += "\n\nEste es el PRIMER mensaje de este número en las últimas horas — preséntate por tu nombre de forma breve antes de responder."
    else:
        system_prompt += "\n\nYa te presentaste a este número recientemente — NO vuelvas a decir tu nombre ni a presentarte, responde directo al mensaje."

    try:
        return _ai_client.generate(system_prompt, [], message_text)
    except Exception as exc:
        print(f"[WhatsApp] Error generando respuesta con Gemini: {exc}")
        return "⚠️ Tuvimos un problema técnico. Inténtalo de nuevo en unos segundos."
