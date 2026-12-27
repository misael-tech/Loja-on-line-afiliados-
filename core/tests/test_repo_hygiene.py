"""Garante que nenhum segredo real seja versionado e que os arquivos de deploy estejam seguros."""
import re
import subprocess
from pathlib import Path

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parents[2]

# Padrões típicos de credenciais reais.
SECRET_PATTERNS = [
    re.compile(r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\."),       # JWT (chaves anon/service_role do Supabase)
    re.compile(r"postgres(ql)?://[^:\s]+:(?!<|\$|SENHA|test|p%40ss)[^@\s<]{6,}@[a-z0-9.-]+\.supabase\.com"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sb_secret_[A-Za-z0-9_-]+"),
]


def tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=BASE_DIR, capture_output=True, text=True)
    if out.returncode != 0:
        return []
    return [BASE_DIR / f for f in out.stdout.splitlines() if (BASE_DIR / f).is_file()]


class RepoHygieneTests(SimpleTestCase):
    def test_env_files_are_ignored(self):
        gitignore = (BASE_DIR / ".gitignore").read_text()
        self.assertIn(".env", gitignore)
        self.assertIn("!.env.example", gitignore)
        names = [f.name for f in tracked_files()]
        self.assertNotIn(".env", names)
        self.assertNotIn("db.sqlite3", names)

    def test_no_secrets_in_tracked_files(self):
        for f in tracked_files():
            if f.suffix in {".png", ".jpg", ".ico", ".woff", ".woff2"}:
                continue
            text = f.read_text(errors="ignore")
            for pattern in SECRET_PATTERNS:
                self.assertIsNone(pattern.search(text), f"Possível segredo em {f.relative_to(BASE_DIR)}")

    def test_render_yaml_has_no_inline_secrets(self):
        text = (BASE_DIR / "render.yaml").read_text()
        for key in ("DATABASE_URL", "SUPABASE_S3_ACCESS_KEY_ID", "SUPABASE_S3_SECRET_ACCESS_KEY"):
            block = re.search(rf"- key: {key}\n(.*?)(?=\n      - key:|\Z)", text, re.S).group(1)
            self.assertIn("sync: false", block, key)
            self.assertNotIn("value:", block, key)
        self.assertIn("generateValue: true", text)

    def test_env_example_has_no_real_values_for_secrets(self):
        for line in (BASE_DIR / ".env.example").read_text().splitlines():
            m = re.match(r"#?\s*(SECRET_KEY|DATABASE_URL|SUPABASE_S3_SECRET_ACCESS_KEY|SUPABASE_S3_ACCESS_KEY_ID)=(.*)", line)
            if m:
                self.assertTrue(m.group(2).strip() == "" or "<" in m.group(2) or m.group(2).startswith("sqlite:"), line)

    def test_requirements_and_build_exist(self):
        self.assertTrue((BASE_DIR / "requirements.txt").exists())
        self.assertTrue((BASE_DIR / "build.sh").stat().st_mode & 0o111, "build.sh deve ser executável")

    def test_debug_never_enabled_in_prod_settings(self):
        self.assertIn("DEBUG = False", (BASE_DIR / "config/settings/prod.py").read_text())


class SiteIdentityDocsTests(SimpleTestCase):
    def test_site_name_and_tagline_documented(self):
        env_example = (BASE_DIR / ".env.example").read_text()
        readme = (BASE_DIR / "README.md").read_text()
        for var in ("SITE_NAME", "SITE_TAGLINE"):
            self.assertIn(f"{var}=", env_example, var)
            self.assertIn(var, readme, var)
        self.assertIn("Achados da Vez", env_example)
