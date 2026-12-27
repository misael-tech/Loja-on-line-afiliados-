from django.db import models


class Click(models.Model):
    """Um clique no botão de compra de um produto (dados mínimos, sem IP bruto)."""

    product = models.ForeignKey("catalog.Product", verbose_name="produto", on_delete=models.CASCADE,
                                related_name="clicks")
    created_at = models.DateTimeField("data", auto_now_add=True, db_index=True)
    referrer = models.CharField("origem", max_length=300, blank=True)
    user_agent = models.CharField("navegador", max_length=300, blank=True)
    visitor_hash = models.CharField("visitante (hash)", max_length=64, blank=True,
                                    help_text="Hash anônimo (IP + navegador + dia). Não guarda o IP.")

    class Meta:
        verbose_name = "clique"
        verbose_name_plural = "cliques"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.product_id} @ {self.created_at:%Y-%m-%d %H:%M}"
