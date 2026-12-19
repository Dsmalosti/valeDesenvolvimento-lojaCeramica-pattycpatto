# [back-17-frete-e-dados-de-entrega] Arquivo novo: calcula o frete.
# O preço SEMPRE sai daqui (servidor). O navegador só informa o CEP e qual entrega foi escolhida.
import json
import re
import time
import urllib.request
from decimal import ROUND_HALF_UP, Decimal

from flask import current_app, session

SESSION_KEY = "frete"
VALIDADE = 30 * 60      # a cotação vale 30 minutos; depois é feita de novo
TEMPO_LIMITE = 8        # segundos esperando a SuperFrete
INDISPONIVEL = "Não deu para calcular a entrega agora. Tente de novo em instantes ou fale com a Patricia no WhatsApp."

# Peça sem peso e medidas no cadastro usa esta caixa (gramas, altura, largura, comprimento), para a venda
# não travar. O painel avisa quais peças estão assim.
CAIXA_PADRAO = (700, 12, 18, 22)


class ShippingError(Exception):
    """Mensagem já pronta para mostrar a quem está comprando."""


class ShippingService:
    def __init__(self):
        self.config = current_app.config

    @property
    def is_demo(self) -> bool:
        return self.config["SHIPPING_PROVIDER"] == "fake"

    def quote(self, cep: str, items: list[dict]) -> list[dict]:
        """Opções de entrega, da mais barata para a mais cara: [{id, name, cents, days}]."""
        cep = re.sub(r"\D", "", cep or "")
        if len(cep) != 8:
            raise ShippingError("O CEP tem 8 números.")
        if not items:
            raise ShippingError("Sua sacola está vazia.")
        guardada = self._cached(cep, items)
        if guardada:
            return guardada
        opcoes = self._fake(cep) if self.is_demo else self._superfrete(cep, items)
        if not opcoes:
            raise ShippingError("Não achamos entrega para esse CEP. Fale com a Patricia no WhatsApp.")
        opcoes.sort(key=lambda o: o["cents"])
        session[SESSION_KEY] = {"chave": self._key(cep, items), "hora": int(time.time()), "opcoes": opcoes}
        return opcoes

    def chosen(self, cep: str, items: list[dict], option_id: str | None) -> dict | None:
        """A entrega escolhida, se ela veio de uma cotação válida para ESTE CEP e ESTA sacola.
        Assim ninguém paga um valor diferente do que viu na tela."""
        opcoes = self._cached(re.sub(r"\D", "", cep or ""), items) or []
        return next((o for o in opcoes if o["id"] == option_id), None)

    # ---------- Cotação guardada na sessão (assinada pelo Flask, o visitante não consegue alterar) ----------
    def _key(self, cep, items) -> str:
        pecas = sorted([i["product"].id, i["quantity"], *self._box(i["product"])] for i in items)
        return json.dumps([self.config["SHIPPING_PROVIDER"], cep, pecas])

    def _cached(self, cep, items) -> list[dict] | None:
        dados = session.get(SESSION_KEY)
        if dados and dados["chave"] == self._key(cep, items) and time.time() - dados["hora"] < VALIDADE:
            return dados["opcoes"]
        return None

    @staticmethod
    def _box(product) -> tuple:
        medidas = (product.weight_g, product.height_cm, product.width_cm, product.length_cm)
        return medidas if all(medidas) else CAIXA_PADRAO

    # ---------- De onde vem o preço ----------
    def _fake(self, cep) -> list[dict]:
        """Valores inventados, para desenvolver e para a demonstração."""
        regiao = int(cep[0])
        base = 1890 + regiao * 160
        return [{"id": "1", "name": "PAC", "cents": base, "days": 6 + regiao % 4},
                {"id": "2", "name": "SEDEX", "cents": base * 165 // 100, "days": 2 + regiao % 2}]

    def _superfrete(self, cep, items) -> list[dict]:
        """Documentação: https://superfrete.readme.io/reference/cotacao-de-frete"""
        origem = re.sub(r"\D", "", self.config["LOJA_CEP"])
        if not self.config["SUPERFRETE_TOKEN"] or len(origem) != 8:
            current_app.logger.error("Frete: falta SUPERFRETE_TOKEN ou LOJA_CEP no .env.")
            raise ShippingError(INDISPONIVEL)
        produtos = []
        for i in items:
            peso, altura, largura, comprimento = self._box(i["product"])
            produtos.append({"quantity": i["quantity"], "weight": peso / 1000, "height": altura,
                             "width": largura, "length": comprimento})
        pedido = urllib.request.Request(
            self.config["SUPERFRETE_URL"].rstrip("/") + "/api/v0/calculator", method="POST",
            data=json.dumps({"from": {"postal_code": origem}, "to": {"postal_code": cep},
                             "services": self.config["SUPERFRETE_SERVICOS"],
                             "options": {"own_hand": False, "receipt": False,
                                         "insurance_value": 0, "use_insurance_value": False},
                             "products": produtos}).encode(),
            headers={"Authorization": "Bearer " + self.config["SUPERFRETE_TOKEN"],
                     "User-Agent": f"PattyCPatto 1.0 ({self.config['SUPERFRETE_CONTATO']})",
                     "Accept": "application/json", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(pedido, timeout=TEMPO_LIMITE) as resposta:
                dados = json.load(resposta)
            # Serviço que não atende o trecho vem com erro ou sem preço: fica de fora.
            return [self._option(s) for s in dados if not s.get("error") and float(s.get("price") or 0) > 0]
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as erro:
            # Recusa (HTTPError) e tempo esgotado são OSError; resposta fora do formato cai nos outros.
            current_app.logger.error("Frete: a SuperFrete falhou (%s).", erro)
            raise ShippingError(INDISPONIVEL) from erro

    @staticmethod
    def _option(s) -> dict:
        prazo = (s.get("delivery_range") or {}).get("max") or s["delivery_time"]
        centavos = (Decimal(str(s["price"])) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        return {"id": str(s["id"]), "name": str(s["name"])[:40], "cents": int(centavos), "days": int(prazo)}
