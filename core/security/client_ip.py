import ipaddress


def get_client_ip(request):
    """IP real del cliente detrás de Cloudflare/Render; en local, REMOTE_ADDR."""
    candidate = request.META.get('HTTP_TRUE_CLIENT_IP', '').strip()
    try:
        ipaddress.ip_address(candidate)
        return candidate
    except ValueError:
        return request.META.get('REMOTE_ADDR', '')
