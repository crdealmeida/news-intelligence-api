"""Testes de coleta, limpeza e deduplicação (sem acesso à internet)."""
from datetime import timedelta

import pytest

from app.collectors.api_collector import parse_api_payload
from app.collectors.base import RawArticle, load_sources
from app.collectors.rss_collector import parse_feed_content
from app.core.exceptions import SourceConfigError
from app.processors.cleaner import clean_articles, normalize_url
from app.processors.deduplicator import deduplicate
from app.utils.date_utils import utcnow

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Teste</title>
<item><title>Governo anuncia pacote econômico</title>
<link>https://exemplo.test/a?utm_source=x</link>
<description>&lt;p&gt;O governo anunciou medidas.&lt;/p&gt;</description>
<pubDate>Sun, 22 Nov 2026 12:00:00 GMT</pubDate></item>
<item><title></title><link>https://exemplo.test/sem-titulo</link></item>
<item><title>Segundo item do feed de teste</title><link>https://exemplo.test/b</link></item>
</channel></rss>"""


def test_parse_feed_content_filtra_itens_invalidos():
    source = {"name": "Teste", "category": "Geral"}
    items = parse_feed_content(RSS, source, max_items=10)
    assert [i.url for i in items][0].startswith("https://exemplo.test/a")
    assert len(items) == 2  # o item sem título é descartado
    assert items[0].content == "O governo anunciou medidas."  # HTML removido
    assert items[0].prominence > items[1].prominence  # topo do feed tem mais destaque


def test_parse_api_payload_mapeia_campos():
    source = {"name": "API", "items_path": "articles", "title_field": "title", "url_field": "url",
              "content_field": "description", "date_field": "publishedAt"}
    payload = {"articles": [{"title": "Título de teste longo", "url": "https://x.test/1",
                             "description": "Resumo", "publishedAt": "2026-11-22T10:00:00Z"}]}
    items = parse_api_payload(payload, source, 10)
    assert len(items) == 1 and items[0].published_at.hour == 10


def test_normalize_url_remove_rastreamento():
    assert normalize_url("https://Site.com/a?utm_source=x&id=1#topo") == "https://site.com/a?id=1"


def test_clean_articles_descarta_antigas_e_curtas():
    now = utcnow()
    arts = [
        RawArticle("Título válido e suficiente", "https://x.test/1", "A", published_at=now),
        RawArticle("Curto", "https://x.test/2", "A", published_at=now),
        RawArticle("Notícia antiga demais para a janela", "https://x.test/3", "A",
                   published_at=now - timedelta(days=3)),
    ]
    assert [a.url for a in clean_articles(arts, window_hours=24)] == ["https://x.test/1"]


def test_deduplicate_mesma_fonte_mas_preserva_outras_fontes():
    now = utcnow()
    arts = [
        RawArticle("Governo anuncia novo pacote econômico", "https://a.test/1", "A", published_at=now),
        RawArticle("Governo anuncia novo pacote econômico!", "https://a.test/2", "A", published_at=now),
        RawArticle("Governo anuncia novo pacote econômico", "https://b.test/1", "B", published_at=now),
    ]
    result = deduplicate(arts)
    assert [a.source for a in result] == ["A", "B"]


def test_load_sources_valida_estrutura(tmp_path):
    bad = tmp_path / "s.json"
    bad.write_text('{"sources": [{"name": "X"}]}', encoding="utf-8")
    with pytest.raises(SourceConfigError):
        load_sources(bad)


def test_strip_photo_credits_remove_legendas_coladas():
    from app.utils.text_utils import strip_photo_credits

    texto = ("Defesa Civil de Niterói emite alerta severo Reprodução "
             "A Defesa Civil emitiu um alerta neste domingo (22).")
    assert strip_photo_credits(texto) == "A Defesa Civil emitiu um alerta neste domingo (22)."
    getty = "O gosto dos italianos por sorvetes é antigo Getty Images via BBC A cada verão, milhões viajam."
    assert strip_photo_credits(getty) == "A cada verão, milhões viajam."
    normal = "Texto normal sem créditos, apenas uma frase longa o suficiente."
    assert strip_photo_credits(normal) == normal


def test_normalize_url_resolve_redirecionador_e_parametros_at():
    assert normalize_url(
        "https://redir.folha.com.br/redir/online/emcimadahora/rss091/*https://www1.folha.uol.com.br/x.shtml"
    ) == "https://www1.folha.uol.com.br/x.shtml"
    assert normalize_url("https://www.bbc.com/portuguese/articles/abc?at_medium=RSS&at_campaign=rss") == \
        "https://www.bbc.com/portuguese/articles/abc"


def test_strip_repeated_lead_remove_manchete_colada():
    from app.utils.text_utils import strip_repeated_lead

    texto = ("Novas imagens mostram destruição em Tupanciretã após supercélula no RS "
             "Novas imagens mostram como ficou o município após a passagem da supercélula.")
    assert strip_repeated_lead(texto) == "Novas imagens mostram como ficou o município após a passagem da supercélula."
    # repetição em minúscula (meio de frase) não é mexida
    ok = "O governo federal disse que o governo federal vai agir amanhã com novas medidas."
    assert strip_repeated_lead(ok) == ok


def test_strip_html_corrige_espaco_antes_da_virgula():
    from app.utils.text_utils import strip_html

    assert strip_html("<b>Estados Unidos</b> , sofreram atrasos") == "Estados Unidos, sofreram atrasos"
