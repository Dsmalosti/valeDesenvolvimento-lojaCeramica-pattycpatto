# [front-21-perguntas-frequentes]
def test_home_mostra_as_perguntas_com_o_prazo_da_config(client, app):
    app.config["DIAS_PARA_POSTAR"] = 5
    html = client.get("/").get_data(as_text=True)
    assert 'id="perguntas"' in html
    assert "posta em até 5 dias úteis" in html


def test_rodape_e_peca_levam_as_perguntas(client):
    assert 'href="/#perguntas"' in client.get("/loja").get_data(as_text=True)
    assert client.get("/produto/vaso-azul").get_data(as_text=True).count('href="/#perguntas"') == 2
