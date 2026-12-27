from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from catalog.models import Category, Product


def make_image(name="foto.png", size=(20, 20)):
    buf = BytesIO()
    Image.new("RGB", size, "red").save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def make_product(title="Fone Bluetooth", **kwargs):
    defaults = dict(affiliate_url="https://shopee.com.br/produto-1", platform=Product.Platform.SHOPEE,
                    image=make_image(), price="100.00")
    defaults.update(kwargs)
    product = Product.objects.create(title=title, **defaults)
    product.refresh_from_db()  # converte preços para Decimal, como no uso real
    return product


def make_category(name="Eletrônicos", **kwargs):
    return Category.objects.create(name=name, **kwargs)
