# [front-13-menu-principal] O menu do topo: Home, Loja, Promoções e Nossa história, nesta ordem.
import re

import pytest

ROTAS = ["/", "/loja", "/promocoes", "/sobre"]


@pytest.mark.parametrize("url", ROTAS)
@pytest.mark.parametrize("menu", ["Principal", "Menu"])  # computador e celular
def test_menu_igual_em_todas_as_paginas(client, url, menu):
    html = client.get(url).get_data(as_text=True)
    nav = re.search(rf'<nav[^>]*aria-label="{menu}">(.*?)</nav>', html, re.S).group(1)
    links = re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)</a>', nav)
    assert links[:4] == list(zip(ROTAS, ["Home", "Loja", "Promoções", "Nossa história"]))
    assert re.findall(r'<a href="([^"]+)" aria-current="page"', nav) == [url]
