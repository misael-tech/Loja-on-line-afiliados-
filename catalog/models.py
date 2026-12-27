import uuid
from decimal import Decimal
from pathlib import Path

from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .validators import validate_http_url, validate_image_size


def unique_slug(instance, source, max_length=190):
    """Gera um slug único para o model a partir de `source`."""
    model = type(instance)
    base = slugify(source)[: max_length - 8] or "item"
    slug, n = base, 2
    while model.objects.filter(slug=slug).exclude(pk=instance.pk).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


def product_image_path(instance, filename):
    """Nome aleatório: evita colisões e caracteres problemáticos no bucket."""
    ext = Path(filename).suffix.lower()
    return f"produtos/{uuid.uuid4().hex}{ext}"


class Category(models.Model):
    name = models.CharField("nome", max_length=80, unique=True)
    slug = models.SlugField("slug", max_length=100, unique=True, blank=True)
    is_active = models.BooleanField("ativa", default=True)
    order = models.PositiveSmallIntegerField("ordem", default=0, help_text="Menor número aparece primeiro.")

    class Meta:
        verbose_name = "categoria"
        verbose_name_plural = "categorias"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, 100)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:category", args=[self.slug])


class Product(models.Model):
    class Platform(models.TextChoices):
        SHOPEE = "shopee", "Shopee"
        AMAZON = "amazon", "Amazon"
        MERCADO_LIVRE = "mercadolivre", "Mercado Livre"
        OTHER = "other", "Outra loja"

    title = models.CharField("título", max_length=200)
    slug = models.SlugField("slug", max_length=200, unique=True, blank=True,
                            help_text="Gerado automaticamente a partir do título.")
    category = models.ForeignKey(Category, verbose_name="categoria", on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name="products")
    short_description = models.CharField("resumo", max_length=200, blank=True)
    description = models.TextField("descrição", blank=True)
    image = models.ImageField("imagem", upload_to=product_image_path, validators=[validate_image_size])

    platform = models.CharField("plataforma", max_length=20, choices=Platform.choices, default=Platform.OTHER)
    store_name = models.CharField("nome da loja", max_length=80, blank=True,
                                  help_text="Opcional. Útil quando a plataforma é 'Outra loja'.")
    affiliate_url = models.URLField("link de afiliado", max_length=2000, validators=[validate_http_url])

    price = models.DecimalField("preço (R$)", max_digits=10, decimal_places=2, null=True, blank=True)
    old_price = models.DecimalField("preço anterior (R$)", max_digits=10, decimal_places=2, null=True, blank=True,
                                    help_text="Opcional. Se maior que o preço, exibe o desconto.")

    is_active = models.BooleanField("ativo", default=True)
    is_featured = models.BooleanField("destaque", default=False)
    click_count = models.PositiveIntegerField("cliques", default=0, editable=False)

    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "produto"
        verbose_name_plural = "produtos"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_active", "-created_at"]),
            models.Index(fields=["is_active", "-click_count"]),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:detail", args=[self.slug])

    def get_redirect_url(self):
        """URL interna que registra o clique e redireciona ao link de afiliado."""
        return reverse("tracking:go", args=[self.slug])

    @property
    def store_label(self):
        if self.platform == self.Platform.OTHER and self.store_name:
            return self.store_name
        return self.get_platform_display()

    @property
    def discount_percent(self):
        if self.price and self.old_price and self.old_price > self.price:
            return int(((self.old_price - self.price) / self.old_price * Decimal(100)).quantize(Decimal(1)))
        return None
