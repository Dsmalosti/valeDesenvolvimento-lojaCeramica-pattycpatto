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
