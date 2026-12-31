# [front-21-perguntas-frequentes]
# [front-31] antes: conferia o prazo de postagem, que saiu das perguntas com os textos novos
def test_home_mostra_as_perguntas_em_grupos(client):
    html = client.get("/").get_data(as_text=True)
    assert 'id="perguntas"' in html
    assert html.count('<details class="pergunta"') == 18
    assert html.count('class="perguntas__titulo"') == 4
    assert "<strong>Lavagem:</strong>" in html  # resposta em tópicos
    assert "Em quanto tempo meu pedido chega?" not in html


def test_rodape_e_peca_levam_as_perguntas(client):
    assert 'href="/#perguntas"' in client.get("/loja").get_data(as_text=True)
    assert client.get("/produto/vaso-azul").get_data(as_text=True).count('href="/#perguntas"') == 2
