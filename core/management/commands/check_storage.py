"""
Verifica o armazenamento de mídia configurado (disco local ou Supabase Storage).

Uso (somente quando VOCÊ quiser testar, com as variáveis SUPABASE_* configuradas):
    python manage.py check_storage

Envia um arquivo de teste, lê a URL pública e apaga o arquivo. Nunca é executado
automaticamente (nem no build, nem nos testes).
"""

import uuid
from urllib.request import Request, urlopen

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Testa upload, URL pública e remoção no storage padrão de mídia."

    def add_arguments(self, parser):
        parser.add_argument("--skip-http", action="store_true", help="Não tenta baixar a URL pública.")

    def handle(self, *args, **options):
        backend = type(default_storage).__name__
        self.stdout.write(f"Storage em uso: {backend}")
        name = f"_healthcheck/{uuid.uuid4().hex}.txt"
        try:
            saved = default_storage.save(name, ContentFile(b"ok"))
            self.stdout.write(self.style.SUCCESS(f"Upload OK: {saved}"))
            url = default_storage.url(saved)
            self.stdout.write(f"URL: {url}")
            if not options["skip_http"] and url.startswith("http"):
                with urlopen(Request(url, headers={"User-Agent": "check_storage"}), timeout=15) as resp:
                    if resp.status != 200:
                        raise CommandError(f"URL pública respondeu {resp.status} (bucket é público?)")
                self.stdout.write(self.style.SUCCESS("Leitura pública OK"))
            default_storage.delete(saved)
            self.stdout.write(self.style.SUCCESS("Remoção OK"))
        except CommandError:
            raise
        except Exception as exc:
            raise CommandError(f"Falha no storage ({type(exc).__name__}): {exc}") from exc
