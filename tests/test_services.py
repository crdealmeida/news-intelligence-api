"""Testes de agrupamento, ranking, resumo e do serviço de tendências."""
from datetime import timedelta

import pandas as pd

from app.collectors.base import RawArticle
from app.processors.clustering import build_text, build_vectors, cluster_vectors
from app.processors.ranking import rank_clusters
from app.repositories.news_repository import NewsRepository
from app.services.ai_service import AIService
from app.services.trend_service import TrendService
from app.utils.date_utils import utcnow

ECON = [
    ("A", "Governo anuncia novo pacote de medidas econômicas", "Medidas para estimular a economia e o crédito."),
    ("B", "Ministério divulga medidas para estimular a economia", "O pacote econômico inclui crédito."),
    ("C", "Novas medidas econômicas são anunciadas pelo governo", "Pacote de medidas econômicas do governo."),
]
ESPORTE = [
    ("A", "Seleção brasileira vence amistoso por 2 a 0", "A seleção venceu o amistoso com dois gols."),
    ("B", "Brasil derrota adversário em amistoso com dois gols", "Seleção brasileira marcou duas vezes no amistoso."),
]
TECH = [("C", "Empresa lança ferramenta de inteligência artificial", "Nova ferramenta de IA para atendimento.")]


def _articles():
    now = utcnow()
    out = []
    for i, (src, title, text) in enumerate(ECON + ESPORTE + TECH):
        out.append(RawArticle(title, f"https://x.test/{i}", src, "Geral", text,
                              now - timedelta(hours=i), 1 - i / 6))
    return out


def test_agrupamento_separa_assuntos():
    arts = _articles()
    texts = [build_text(a.title, a.content) for a in arts]
    clusters = cluster_vectors(build_vectors(texts), distance_threshold=0.85)
    groups = sorted(sorted(c) for c in clusters)
    assert [0, 1, 2] in groups and [3, 4] in groups and [5] in groups


def test_ranking_prioriza_assunto_com_mais_fontes():
    arts = _articles()
    df = pd.DataFrame([{"source": a.source, "published_at": a.published_at,
                        "prominence": a.prominence} for a in arts])
    weights = {"sources": 0.35, "recency": 0.30, "volume": 0.20, "relevance": 0.15}
    ranked = rank_clusters(df, [[0, 1, 2], [3, 4], [5]], utcnow(), weights)
    assert ranked.iloc[0]["cluster"] == 0
    assert ranked["score"].between(0, 100).all()


def test_resumo_extrativo_usa_conteudo_das_materias():
    arts = [{"title": t, "content": c, "source": s} for s, t, c in ECON]
    title, summary, method = AIService().summarize(arts, representative=0)
    assert method == "extractive" and title == ECON[0][1] and len(summary) <= 351


def test_parse_json_da_ia():
    title, summary = AIService._parse_json_reply('```json\n{"title": "T", "summary": "S"}\n```')
    assert (title, summary) == ("T", "S")


def test_trend_service_gera_topicos_ordenados(db):
    NewsRepository(db).add_many(_articles())
    topics = TrendService().run_analysis(db)
    assert len(topics) == 3
    assert [t.rank for t in topics] == [1, 2, 3]
    assert topics[0].news_count == 3 and topics[0].sources_count == 3
    assert topics[0].score >= topics[1].score >= topics[2].score


def test_reanalise_substitui_resultado_anterior(db):
    NewsRepository(db).add_many(_articles())
    TrendService().run_analysis(db)
    topics = TrendService().run_analysis(db)
    assert len(topics) == 3  # não duplica


def test_categorizador_por_assunto():
    from app.processors.categorizer import classify

    assert classify([{"title": "Defesa Civil emite alerta severo para chuvas em SP", "content": ""}]) == "Clima"
    assert classify([{"title": "Criciúma vence Fortaleza no playoff da Série B", "content": "gol"}]) == "Esportes"
    assert classify([{"title": "Unesp 2027: veja o gabarito do vestibular", "content": ""}]) == "Educação"
    assert classify([{"title": "Algo neutro sem palavras reconhecidas aqui", "content": ""}]) is None


def test_resumo_extrativo_ignora_frase_cortada_e_repeticao_da_manchete():
    arts = [
        {"title": "Governo anuncia pacote", "source": "A",
         "content": "Governo anuncia pacote econômico hoje. O pacote prevê crédito para pequenas empresas do país. Texto cortado sem"},
        {"title": "Medidas econômicas", "source": "B", "content": "Ministério detalha as medidas e o calendário de liberação."},
    ]
    title, summary, _ = AIService().summarize(arts, representative=0)
    assert summary.endswith(".") and "Texto cortado" not in summary
    assert "Governo anuncia pacote econômico hoje" not in summary


def test_minimo_de_fontes_por_topico(db):
    NewsRepository(db).add_many(_articles())
    service = TrendService()
    service.settings = service.settings.model_copy(update={"min_sources_per_topic": 2})
    topics = service.run_analysis(db)
    # ECON (3 fontes) e ESPORTE (2 fontes) ficam; TECH (1 fonte) é descartado
    assert len(topics) == 2
    assert all(t.sources_count >= 2 for t in topics)


def test_ia_sem_credito_cai_no_extrativo_e_nao_insiste():
    service = AIService()
    service.settings = service.settings.model_copy(update={"openai_api_key": "sk-teste"})
    calls = []

    def sem_credito(articles):
        calls.append(1)
        raise RuntimeError("Error code: 429 - insufficient_quota: You have no credits remaining")

    service._summarize_openai = sem_credito
    arts = [{"title": t, "content": c, "source": s} for s, t, c in ECON]

    _, _, method1 = service.summarize(arts, representative=0)
    _, _, method2 = service.summarize(arts, representative=0)
    assert method1 == method2 == "extractive"
    assert len(calls) == 1  # a segunda chamada nem tenta a OpenAI
