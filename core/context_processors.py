from django.conf import settings


def site(request):
    """Disponibiliza nome e dados da loja em todos os templates."""
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_TAGLINE": settings.SITE_TAGLINE,
        "SITE_CONTACT_EMAIL": settings.SITE_CONTACT_EMAIL,
    }
