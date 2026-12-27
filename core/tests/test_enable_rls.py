from io import StringIO

from django.core.management import call_command
from django.db import connection
from django.test import TestCase, skipUnlessDBFeature


class EnableRlsTests(TestCase):
    def run_cmd(self):
        out = StringIO()
        call_command("enable_rls", stdout=out)
        return out.getvalue()

    def test_noop_on_non_postgres(self):
        if connection.vendor == "postgresql":
            self.skipTest("Somente para bancos não-PostgreSQL")
        self.assertIn("nada a fazer", self.run_cmd())

    def test_enables_rls_on_all_django_tables_and_is_idempotent(self):
        if connection.vendor != "postgresql":
            self.skipTest("Requer PostgreSQL")
        self.run_cmd()
        self.run_cmd()  # idempotente
        with connection.cursor() as cur:
            cur.execute("""SELECT c.relname FROM pg_class c WHERE c.relnamespace = 'public'::regnamespace
                           AND c.relkind = 'r' AND NOT c.relrowsecurity""")
            without_rls = [r[0] for r in cur.fetchall()]
        self.assertEqual(without_rls, [])
        # a aplicação continua funcionando normalmente (usuário dono das tabelas)
        self.assertEqual(self.client.get("/healthz").status_code, 200)

    def test_build_script_runs_enable_rls_after_migrate(self):
        from pathlib import Path

        text = (Path(__file__).resolve().parents[2] / "build.sh").read_text()
        self.assertLess(text.index("migrate"), text.index("enable_rls"))
