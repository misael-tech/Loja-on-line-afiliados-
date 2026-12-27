from urllib.parse import urlparse

from django.core.exceptions import ValidationError

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_http_url(value):
    """Aceita apenas http/https (bloqueia javascript:, data:, ftp: etc.)."""
    if urlparse(value).scheme not in ("http", "https"):
        raise ValidationError("Use um link que comece com http:// ou https://.")


def validate_image_size(image):
    if image.size > MAX_IMAGE_BYTES:
        raise ValidationError("A imagem deve ter no máximo 5 MB.")
