"""Geração do título e resumo de cada assunto.

Com OPENAI_API_KEY definida usa a API; sem chave (ou em caso de erro) usa um
resumo extrativo local, de modo que a aplicação funciona offline.
"""
import json
import logging
import re
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Tuple

from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from app.config.settings import get_settings
from app.core.exceptions import AIServiceError
from app.utils.text_utils import (
    ends_sentence, normalize_text, split_sentences, strip_photo_credits, strip_repeated_lead,
    truncate, truncate_words,
)

logger = logging.getLogger(__name__)

# Erros que não adianta repetir: sem crédito, chave inválida, modelo sem acesso etc.
_PERMANENT_TYPES = {"AuthenticationError", "PermissionDeniedError", "NotFoundError", "BadRequestError"}
_PERMANENT_MARKERS = (
    "insufficient_quota", "credit_balance", "invalid_api_key", "incorrect api key",
    "model_not_found", "does not exist", "do not have access",
)


def _is_permanent_error(exc: BaseException) -> bool:
    if type(exc).__name__ in _PERMANENT_TYPES:
        return True
    text = str(exc).lower()
    return any(marker in text for marker in _PERMANENT_MARKERS)

SYSTEM_PROMPT = (
    "Você é um editor de jornal. Receberá manchetes e trechos de notícias de vários "
    "portais sobre o MESMO assunto. Escreva em português do Brasil, de forma neutra e "
    "objetiva. Use SOMENTE as informações fornecidas; não invente fatos, números ou "
    "citações. Responda apenas com JSON no formato "
    '{"title": "título curto (máx. 90 caracteres)", "summary": "resumo de 2 a 3 frases (máx. 350 caracteres)"}.'
)


class AIService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._openai_disabled = False  # vira True após erro permanente (ex.: sem crédito)

    # ------------------------------------------------------------------ API
    def summarize(self, articles: List[Dict], representative: int = 0) -> Tuple[str, str, str]:
        """Retorna (título, resumo, método). `articles`: dicts com title/content/source."""
        if self.settings.openai_api_key and not self._openai_disabled:
            try:
                title, summary = self._summarize_openai(articles)
                return title, summary, "openai"
            except Exception as exc:
                if _is_permanent_error(exc):
                    # não insiste nos demais tópicos desta análise
                    self._openai_disabled = True
                    logger.warning(
                        "OpenAI indisponível (%s: %s). Usando resumo extrativo nesta análise.",
                        type(exc).__name__, str(exc)[:200],
                    )
                else:
                    logger.warning("Resumo via OpenAI falhou; usando resumo extrativo.", exc_info=True)
        title, summary = self._summarize_extractive(articles, representative)
        return title, summary, "extractive"

    # ------------------------------------------------------------- OpenAI
    @retry(
        retry=retry_if_exception(lambda exc: not _is_permanent_error(exc)),
        stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4), reraise=True,
    )
    def _summarize_openai(self, articles: List[Dict]) -> Tuple[str, str]:
        from openai import OpenAI  # import tardio: só é necessário com chave configurada

        lines = []
        for art in articles[:8]:
            snippet = truncate(strip_photo_credits(art.get("content") or ""), 300)
            lines.append(f"- [{art['source']}] {art['title']}" + (f" — {snippet}" if snippet else ""))

        client = OpenAI(api_key=self.settings.openai_api_key, timeout=30)
        response = client.chat.completions.create(
            model=self.settings.openai_model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "Notícias do mesmo assunto:\n" + "\n".join(lines)},
            ],
        )
        raw = response.choices[0].message.content or ""
        return self._parse_json_reply(raw)

    @staticmethod
    def _parse_json_reply(raw: str) -> Tuple[str, str]:
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        try:
            data = json.loads(match.group(0) if match else raw)
            title = str(data["title"]).strip()
            summary = str(data["summary"]).strip()
        except (ValueError, KeyError, TypeError) as exc:
            raise AIServiceError(f"Resposta da IA fora do formato esperado: {raw[:120]!r}") from exc
        if not title or not summary:
            raise AIServiceError("Resposta da IA veio vazia.")
        return truncate(title, 120), truncate(summary, 450)

    # ---------------------------------------------------------- Extrativo
    MAX_SUMMARY_CHARS = 350

    @classmethod
    def _summarize_extractive(cls, articles: List[Dict], representative: int = 0) -> Tuple[str, str]:
        """Título da matéria mais central + 1-2 frases COMPLETAS de fontes diferentes."""
        rep = articles[representative]
        title = rep["title"]
        titles_norm = [normalize_text(a["title"]) for a in articles]

        ordered = [rep] + [a for i, a in enumerate(articles) if i != representative]
        chosen: List[str] = []
        for art in ordered:
            text = strip_photo_credits(art.get("content") or "")
            for sentence in split_sentences(text):
                sentence = strip_repeated_lead(sentence)
                if not ends_sentence(sentence):  # frase cortada pelo feed
                    continue
                norm = normalize_text(sentence)
                if any(norm.startswith(t) or t.startswith(norm) for t in titles_norm):
                    continue  # o resumo só repetiria a manchete
                if any(SequenceMatcher(None, sentence.lower(), c.lower()).ratio() > 0.7 for c in chosen):
                    continue
                chosen.append(sentence)
                break  # no máximo uma frase por matéria => visões de várias fontes
            if len(chosen) >= 2:
                break

        summary = ""
        for sentence in chosen:  # só acrescenta frases que cabem inteiras
            candidate = (summary + " " + sentence).strip()
            if len(candidate) <= cls.MAX_SUMMARY_CHARS:
                summary = candidate
        if not summary and chosen:
            summary = truncate_words(chosen[0], cls.MAX_SUMMARY_CHARS)
        if not summary:  # feeds sem resumo aproveitável: usa as manchetes
            others = [a["title"] for a in ordered[1:3]]
            summary = truncate_words(" | ".join([title] + others), cls.MAX_SUMMARY_CHARS)
        return title, summary
