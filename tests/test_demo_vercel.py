# [back-06-demo-vercel] A entrada da Vercel só pode gravar na pasta temporária.
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROTEIRO = """
import re
from index import app
c = app.test_client()
html = c.get("/loja").get_data(as_text=True)
fotos = re.findall(r"/static/uploads/products/[\\w.-]+", html)
assert fotos, "loja sem fotos"
assert c.get(fotos[0]).status_code == 200
assert c.get("/static/uploads/products/..%2Fdemo.db").status_code == 404
assert c.get("/static/css/style.css").status_code == 200
sumiu = c.get("/static/uploads/products/foto-que-sumiu.webp")  # [back-20] textura no lugar de imagem quebrada
assert sumiu.status_code == 200 and sumiu.mimetype == "image/webp"
print("ok")
"""


def rodar(pasta, **extra):
    env = {**os.environ, "DEMO_PASTA": str(pasta), "DEMO_ADMIN_EMAIL": "", "DEMO_ADMIN_PASSWORD": "", **extra}
    return subprocess.run([sys.executable, "-c", ROTEIRO], cwd=RAIZ, env=env, capture_output=True, text=True)


def test_vercel_usa_so_a_pasta_temporaria(tmp_path):
    r = rodar(tmp_path / "demo", SECRET_KEY="chave-so-do-teste")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "demo" / "demo.db").exists()
    assert list((tmp_path / "demo" / "fotos").glob("*.webp"))


def test_vercel_recusa_chave_padrao(tmp_path):
    r = rodar(tmp_path / "demo", SECRET_KEY="dev-inseguro")
    assert r.returncode != 0
    assert "SECRET_KEY" in r.stderr


# [back-20-banco-da-demo]
def endereco(**extra):
    codigo = "from config import DemoConfig as c; print(c.SQLALCHEMY_DATABASE_URI)"
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env={**os.environ, **extra}, capture_output=True, text=True)
    return r.stdout.strip()


def test_demo_usa_postgres_quando_existe():
    assert endereco(DATABASE_URL="postgres://u:s@servidor/banco?sslmode=require") == \
        "postgresql+psycopg://u:s@servidor/banco?sslmode=require"


def test_demo_nunca_usa_o_sqlite_de_quem_programa():
    assert endereco(DATABASE_URL="sqlite:///loja.db").endswith("demo.db")
