"""Classificação do assunto por palavras-chave (sem IA, rápida e previsível).

Convenção das palavras (já sem acentos, minúsculas):
  - 'chuv'  -> casa qualquer palavra que COMECE com 'chuv' (chuva, chuvoso...)
  - 'eua|'  -> casa só a palavra exata 'eua'
"""
import re
from typing import Dict, List, Optional, Pattern, Sequence, Tuple

from app.utils.text_utils import normalize_text

# A ordem é o critério de desempate.
KEYWORDS: Dict[str, List[str]] = {
    "Clima": [
        "chuv", "temporal", "tempestad", "alagament", "inundac", "granizo", "vendaval",
        "ciclone", "supercelula", "defesa civil", "enchente", "deslizament", "inmet",
        "previsao do tempo", "onda de calor", "frente fria", "queimada", "estiagem",
    ],
    "Esportes": [
        "futebol", "gol|", "gols|", "campeonat", "brasileirao", "serie a|", "serie b|",
        "libertadores", "copa", "selecao", "rodada", "tenis", "formula 1", "nba|",
        "olimpiad", "atleta", "treinador", "torneio", "playoff", "partida", "estadio",
        "flamengo", "corinthians", "palmeiras", "vasco", "cruzeiro", "atletico",
    ],
    "Economia": [
        "econom", "inflac", "juros", "selic", "banco central", "dolar", "bolsa de valores",
        "ibovespa", "pib|", "imposto", "tribut", "fiscal", "desemprego", "salario",
        "petroleo", "petrobras", "orcamento", "divida", "receita federal", "varejo",
        "exportac", "importac", "tarifa", "mercado financeiro", "empresa", "bilhoes",
    ],
    "Política": [
        "governo", "presidente", "congresso", "senado", "camara dos", "deputad", "senador",
        "ministro", "stf|", "supremo", "eleic", "partido", "lula|", "bolsonaro", "planalto",
        "votacao", "tse|", "prefeit", "governador", "oposicao", "cpi|", "ministerio",
    ],
    "Internacional": [
        "eua|", "estados unidos", "china", "russia", "ucrania", "israel", "gaza", "hamas",
        "europa", "uniao europeia", "onu|", "otan|", "trump", "putin", "coreia", "japao",
        "italia", "franca|", "alemanha", "venezuela", "mexico", "reino unido", "guerra",
        "ira|", "canada", "argentina", "paises",
    ],
    "Segurança": [
        "policia", "prend", "preso", "prisao", "assassinat", "homicid", "roubo", "furto",
        "tiroteio", "traficante", "trafico", "crime", "criminos", "suspeito", "delegacia",
        "feminicid", "sequestr", "facca", "pcc|", "operacao policial",
    ],
    "Saúde": [
        "saude", "hospital", "vacina", "doenca", "virus", "sus|", "anvisa", "cancer",
        "epidemia", "dengue", "covid", "medic", "pacient", "cirurgia", "gripe", "surto",
    ],
    "Tecnologia": [
        "inteligencia artificial", "ia|", "tecnolog", "aplicativo", "smartphone", "iphone",
        "google", "apple", "microsoft", "openai", "chatgpt", "startup", "cibernet",
        "hacker", "robo|", "internet", "redes sociais", "tiktok", "instagram", "software",
    ],
    "Educação": [
        "vestibular", "enem|", "escola", "universidade", "estudante", "professor",
        "educacao", "gabarito", "unesp", "usp|", "unicamp", "mec|", "faculdade", "alunos",
    ],
    "Cultura": [
        "show|", "shows|", "filme", "cinema", "musica", "cantor", "cantora", "ator|",
        "atriz", "festival", "novela", "artista", "teatro", "livro", "premio", "documentario",
        "album", "turne", "serie de tv", "streaming",
    ],
    "Transporte": [
        "rodovia", "transito", "congestionament", "aeroporto", "voo|", "voos|", "aviao",
        "aereo", "trem|", "metro|", "onibus", "estrada", "acidente", "ferrovia", "motorista",
        "companhia aerea", "passageiro",
    ],
}

TITLE_WEIGHT = 3
MIN_SCORE = 2


def _compile() -> Dict[str, List[Pattern]]:
    compiled: Dict[str, List[Pattern]] = {}
    for category, words in KEYWORDS.items():
        patterns = []
        for word in words:
            if word.endswith("|"):
                patterns.append(re.compile(r"\b" + re.escape(word[:-1]) + r"\b"))
            else:
                patterns.append(re.compile(r"\b" + re.escape(word)))
        compiled[category] = patterns
    return compiled


_PATTERNS = _compile()


def _score_text(norm_text: str, weight: int, scores: Dict[str, int]) -> None:
    for category, patterns in _PATTERNS.items():
        hits = sum(1 for p in patterns if p.search(norm_text))  # cada palavra conta 1x por texto
        if hits:
            scores[category] = scores.get(category, 0) + hits * weight


def classify(articles: Sequence[dict]) -> Optional[str]:
    """Categoria de um grupo de matérias (dicts com 'title' e 'content'), ou None."""
    scores: Dict[str, int] = {}
    for art in articles:
        _score_text(normalize_text(art.get("title") or ""), TITLE_WEIGHT, scores)
        _score_text(normalize_text((art.get("content") or "")[:500]), 1, scores)
    if not scores:
        return None
    order = list(KEYWORDS)
    best = max(scores.items(), key=lambda kv: (kv[1], -order.index(kv[0])))
    return best[0] if best[1] >= MIN_SCORE else None
