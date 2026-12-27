import hashlib
import logging
from datetime import timedelta
from urllib.parse import urlparse

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET

from catalog.models import Product

from .models import Click

logger = logging.getLogger(__name__)

BOT_MARKERS = ("bot", "crawl", "spider", "slurp", "preview", "facebookexternalhit", "curl", "wget",
               "python-requests", "httpx", "headless")
DEDUPE_WINDOW = timedelta(seconds=30)


def _is_bot(user_agent):
    ua = user_agent.lower()
    return not ua or any(marker in ua for marker in BOT_MARKERS)


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (forwarded.split(",")[0].strip() if forwarded else "") or request.META.get("REMOTE_ADDR", "")


def _visitor_hash(request, user_agent):
    """Hash anônimo e diário: permite evitar contagem dupla sem armazenar o IP."""
    raw = f"{settings.SECRET_KEY}|{_client_ip(request)}|{user_agent}|{timezone.localdate()}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _register_click(request, product):
    user_agent = request.META.get("HTTP_USER_AGENT", "")[:300]
    if _is_bot(user_agent):
        return
    visitor = _visitor_hash(request, user_agent)
    recent = Click.objects.filter(product=product, visitor_hash=visitor,
                                  created_at__gte=timezone.now() - DEDUPE_WINDOW)
    if recent.exists():
        return
    with transaction.atomic():
        Click.objects.create(product=product, visitor_hash=visitor, user_agent=user_agent,
                             referrer=request.META.get("HTTP_REFERER", "")[:300])
        Product.objects.filter(pk=product.pk).update(click_count=F("click_count") + 1)


@require_GET
def go(request, slug):
    """Registra o clique e redireciona para o link de afiliado."""
    product = get_object_or_404(Product, slug=slug, is_active=True)
    if urlparse(product.affiliate_url).scheme not in ("http", "https"):
        raise Http404
    try:
        _register_click(request, product)
    except Exception:  # a contagem nunca pode impedir o cliente de chegar à oferta
        logger.exception("Falha ao registrar clique do produto %s", product.pk)
    response = HttpResponseRedirect(product.affiliate_url)
    response["Cache-Control"] = "no-store"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
