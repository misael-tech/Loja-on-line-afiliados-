from django.conf import settings
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView


@never_cache
def healthz(request):
    """Health check para o Render: confirma que o app responde e o banco está acessível."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status": "error"}, status=503)
    return JsonResponse({"status": "ok"})


class StaticPage(TemplateView):
    """Páginas institucionais simples (sobre, privacidade, aviso de afiliados)."""


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /painel-admin/",
        "Disallow: /ir/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")
