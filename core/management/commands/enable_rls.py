"""
Ativa Row Level Security (RLS) nas tabelas do Django (somente PostgreSQL).

Por quê: o Supabase expõe o schema `public` por uma API REST pública (chave `anon`).
Tabelas criadas pelo Django nascem SEM RLS e ficariam legíveis/graváveis por essa API.
Com RLS ativado e nenhuma policy criada, a API pública não acessa nada, enquanto o Django
(que conecta como dono das tabelas / role com BYPASSRLS) continua funcionando normalmente.

É idempotente e executado pelo build.sh após as migrations. Em SQLite não faz nada.
"""

from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Ativa RLS em todas as tabelas do Django no PostgreSQL (idempotente)."

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            self.stdout.write("Banco não é PostgreSQL: nada a fazer.")
            return
        # table_names() inclui também django_migrations (que não pertence a nenhum app).
        tables = sorted(connection.introspection.table_names())
        with connection.cursor() as cursor:
            for table in tables:
                cursor.execute(f"ALTER TABLE {connection.ops.quote_name(table)} ENABLE ROW LEVEL SECURITY")
        self.stdout.write(self.style.SUCCESS(f"RLS ativado em {len(tables)} tabela(s)."))
