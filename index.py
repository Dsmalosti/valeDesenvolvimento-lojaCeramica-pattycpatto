# [back-06-demo-vercel] Entrada do site de demonstração na Vercel (só para teste).
# A Vercel procura uma variável "app" neste arquivo. No computador, continue usando o run.py.
# [back-20-banco-da-demo] antes o banco nascia de novo, na pasta temporária, cada vez que a Vercel ligava o site.
# Agora fica no Postgres (variável DATABASE_URL da Vercel). Sem essa variável, continua como antes.
import os
import tempfile

os.environ["FLASK_ENV"] = "demo"
os.environ.setdefault("DEMO_PASTA", os.path.join(tempfile.gettempdir(), "patty-demo"))

from app import create_app  # noqa: E402  (precisa vir depois das variáveis acima)
from app.demo import preparar  # noqa: E402  [back-20-banco-da-demo]

app = create_app("demo")

with app.app_context():
    preparar()  # [back-20-banco-da-demo] antes: db.create_all() e seed_demo_data() direto aqui
