import os
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-inseguro")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "instance", "loja.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads", "products")
    # [back-27-seguranca] novos
    SESSION_COOKIE_SAMESITE = REMEMBER_COOKIE_SAMESITE = "Lax"  # outro site não envia formulário usando a sessão da pessoa
    WTF_CSRF_TIME_LIMIT = None  # antes: 1 hora. Quem demorava no fechamento perdia o que digitou. Continua preso à sessão
    # Quantos intermediários existem entre a visita e o site (0 = não sei). Serve para limitar tentativas por endereço.
    PROXIES = int(os.getenv("PROXIES") or 0)
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB por upload

    PAYMENT_PROVIDER = os.getenv("PAYMENT_PROVIDER", "fake")
    MERCADOPAGO_ACCESS_TOKEN = os.getenv("MERCADOPAGO_ACCESS_TOKEN", "")
    MERCADOPAGO_WEBHOOK_SECRET = os.getenv("MERCADOPAGO_WEBHOOK_SECRET", "")
    PAGAMENTO_SIMULADO = True  # [back-24-pagamento-real] novo: False no site de verdade (ProductionConfig)
    # [back-24-pagamento-real] novo: tempo para pagar. Enquanto isso, a peça fica guardada. O Mercado Pago aceita no mínimo 30.
    MINUTOS_PARA_PAGAR = max(30, int(os.getenv("MINUTOS_PARA_PAGAR", "60")))
    BASE_URL = os.getenv("BASE_URL", "http://localhost:5000")

    # [back-17-frete-e-dados-de-entrega] novo: frete. "fake" = valores inventados; "superfrete" = valores reais.
    SHIPPING_PROVIDER = os.getenv("SHIPPING_PROVIDER", "fake")
    SUPERFRETE_TOKEN = os.getenv("SUPERFRETE_TOKEN", "")
    SUPERFRETE_URL = os.getenv("SUPERFRETE_URL", "https://api.superfrete.com")  # testes: https://sandbox.superfrete.com
    SUPERFRETE_CONTATO = os.getenv("SUPERFRETE_CONTATO", "")  # e-mail técnico que a SuperFrete exige em cada consulta
    SUPERFRETE_SERVICOS = os.getenv("SUPERFRETE_SERVICOS", "1,2")  # 1 PAC, 2 SEDEX, 17 Mini Envios
    LOJA_CEP = os.getenv("LOJA_CEP", "")  # de onde os pacotes saem
    # [back-23-etiqueta-no-painel] novo: quem envia (vai impresso na etiqueta) e o segredo dos avisos de rastreio. Ficam só no servidor.
    REMETENTE_NOME = os.getenv("REMETENTE_NOME", "")
    REMETENTE_RUA = os.getenv("REMETENTE_RUA", "")
    REMETENTE_NUMERO = os.getenv("REMETENTE_NUMERO", "")
    REMETENTE_COMPLEMENTO = os.getenv("REMETENTE_COMPLEMENTO", "")
    REMETENTE_BAIRRO = os.getenv("REMETENTE_BAIRRO", "")
    REMETENTE_CIDADE = os.getenv("REMETENTE_CIDADE", "")
    REMETENTE_ESTADO = os.getenv("REMETENTE_ESTADO", "").upper()
    REMETENTE_DOCUMENTO = os.getenv("REMETENTE_DOCUMENTO", "")  # CPF ou CNPJ; vazio = o da conta SuperFrete
    SUPERFRETE_WEBHOOK_SECRET = os.getenv("SUPERFRETE_WEBHOOK_SECRET", "")
    # [back-19-data-de-entrega] novo: dias úteis que a Patricia leva para embalar e postar. Entra na data prevista de chegada.
    DIAS_PARA_POSTAR = int(os.getenv("DIAS_PARA_POSTAR") or 3)

    # [back-25-emails] novo: e-mails pelo Resend. "fake" não manda nada: no computador, cada e-mail vira um arquivo em instance/emails.
    EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "fake")
    RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
    EMAIL_REMETENTE = os.getenv("EMAIL_REMETENTE", "")  # precisa ser do domínio confirmado no Resend
    LOJA_EMAIL = os.getenv("LOJA_EMAIL", "")  # onde a Patricia recebe as vendas e as respostas das clientes

    # [back-01-base-vitrine] Dados da loja usados no topo, rodapé e botão de WhatsApp.
    # Antes não existia: o nome "Cerâmica Pat" estava escrito direto no base.html.
    LOJA = {
        "nome": "Patty C Patto",
        "subtitulo": "Cerâmica Artesanal",
        "instagram": "ceramicapattycpatto",
        "whatsapp": os.getenv("LOJA_WHATSAPP", "5511987827888"),
        "whatsapp_exibicao": "(11) 98782-7888",
        "horario": "Segunda a sexta, das 9h às 18h",
        "cidade": "São Paulo, SP",
        # [back-28-paginas-legais] novos: quem vende. A lei pede nome, CPF ou CNPJ e endereço à vista no site.
        # Ficam no servidor, e não aqui, porque este repositório é público. Vazio = a página mostra o que falta.
        "nome_legal": os.getenv("LOJA_NOME_LEGAL", ""),
        "documento": os.getenv("LOJA_DOCUMENTO", ""),
        "endereco": os.getenv("LOJA_ENDERECO", ""),
        "email": os.getenv("LOJA_EMAIL_PUBLICO", ""),
        "hospedagem": os.getenv("LOJA_HOSPEDAGEM", ""),
        # Dia em que os textos foram aprovados, já revisados por advogado (ex.: 10/02/2027). Vazio = aparecem como rascunho.
        "textos_aprovados": os.getenv("LOJA_TEXTOS_APROVADOS", ""),
    }


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    PAYMENT_PROVIDER = "fake"
    SHIPPING_PROVIDER = "fake"  # [back-17-frete-e-dados-de-entrega]
    EMAIL_PROVIDER, LOJA_EMAIL = "fake", "patricia@example.com"  # [back-25-emails] teste nunca manda e-mail


class ProductionConfig(Config):
    PAGAMENTO_SIMULADO = False  # [back-24-pagamento-real]
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True
    # [back-17-frete-e-dados-de-entrega] no site de verdade nunca cobrar frete inventado por esquecimento
    SHIPPING_PROVIDER = os.getenv("SHIPPING_PROVIDER", "superfrete")
    EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "resend")  # [back-25-emails]


# [back-05-deploy-render] novo: site de demonstração publicado (Render grátis).
# Cookies seguros como em produção, mas com pagamento simulado e SQLite descartável:
# a cada reinício do servidor o banco nasce de novo com as peças de exemplo.
class DemoConfig(ProductionConfig):
    DEMO = True
    PAGAMENTO_SIMULADO = True  # [back-24-pagamento-real] a demonstração não cobra ninguém
    PAYMENT_PROVIDER = "fake"
    SHIPPING_PROVIDER = "fake"  # [back-17-frete-e-dados-de-entrega]
    EMAIL_PROVIDER = "fake"  # [back-25-emails] a demonstração não manda e-mail para ninguém
    # [back-06-demo-vercel] antes o banco ficava sempre em instance/ e as fotos em static/uploads.
    # A Vercel só deixa gravar na pasta temporária: o index.py informa qual é em DEMO_PASTA.
    DEMO_PASTA = os.getenv("DEMO_PASTA", "")
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(
        DEMO_PASTA or os.path.join(BASE_DIR, "instance"), "demo.db").replace("\\", "/")
    # [back-20-banco-da-demo] novo: com um Postgres na DATABASE_URL, a demonstração guarda tudo lá.
    # Só aceita Postgres, para nunca usar por engano o banco SQLite do computador de quem programa.
    _banco = os.getenv("DATABASE_URL", "")
    if _banco.startswith(("postgres://", "postgresql://")):
        SQLALCHEMY_DATABASE_URI = "postgresql+psycopg://" + _banco.split("://", 1)[1]
        # O banco grátis dorme quando ninguém usa: pre_ping refaz a conexão que caiu.
        # prepare_threshold=None: necessário com o agrupador de conexões da Neon.
        SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 240,
                                     "connect_args": {"prepare_threshold": None, "connect_timeout": 10}}
    if DEMO_PASTA:
        PROXIES = 1  # [back-27-seguranca] a Vercel é um intermediário só, e apaga o endereço que a visita tentar inventar
        UPLOAD_FOLDER = os.path.join(DEMO_PASTA, "fotos")


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "demo": DemoConfig,  # [back-05-deploy-render]
}
