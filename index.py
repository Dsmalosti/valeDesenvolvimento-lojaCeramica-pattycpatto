# [back-06-demo-vercel] Entrada do site de demonstração na Vercel (só para teste).
# A Vercel procura uma variável "app" neste arquivo. No computador, continue usando o run.py.
# Cada vez que a Vercel liga o site, o banco nasce de novo na pasta temporária com as peças de exemplo.
import os
import secrets
import tempfile

os.environ["FLASK_ENV"] = "demo"
os.environ.setdefault("DEMO_PASTA", os.path.join(tempfile.gettempdir(), "patty-demo"))

from app import create_app  # noqa: E402  (precisa vir depois das variáveis acima)
from app.cli import seed_demo_data  # noqa: E402
from app.extensions import db  # noqa: E402

app = create_app("demo")

with app.app_context():
    db.create_all()
    # Sem senha definida na Vercel, o painel fica trancado com uma senha sorteada que ninguém sabe.
    seed_demo_data(
        os.getenv("DEMO_ADMIN_EMAIL") or "painel@example.com",
        os.getenv("DEMO_ADMIN_PASSWORD") or secrets.token_urlsafe(32),
    )
