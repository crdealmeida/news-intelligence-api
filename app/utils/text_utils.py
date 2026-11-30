"""Utilitários de texto."""
import hashlib
import html
import re
import unicodedata

PT_STOPWORDS = frozenset("""
a o as os um uma uns umas de do da dos das em no na nos nas por para com sem sob sobre
e ou mas que se como mais menos muito muita muitos muitas ja nao sim ao aos pelo pela
pelos pelas este esta estes estas esse essa esses essas isso isto aquele aquela entre
apos ate desde ser sao foi era sera tem ha vai vao diz dizem contra quando
onde quem qual quais seu sua seus suas ele ela eles elas depois antes durante ainda
tambem so apenas novo nova novos novas mesmo pode podem deve devem ter fazer faz
""".split())

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_NON_WORD_RE = re.compile(r"[^\w\s]", re.UNICODE)


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([,.;:!?])")


def fix_punctuation_spacing(text: str) -> str:
    """'Unidos , sofreram' -> 'Unidos, sofreram' (sobra de tags HTML removidas)."""
    return _SPACE_BEFORE_PUNCT_RE.sub(r"\1", text)


def strip_html(text: str) -> str:
    text = _WS_RE.sub(" ", html.unescape(_TAG_RE.sub(" ", text or ""))).strip()
    return fix_punctuation_spacing(text)


def normalize_text(text: str) -> str:
    """minúsculas, sem acentos nem pontuação, espaços colapsados."""
    text = strip_accents((text or "").lower())
    return _WS_RE.sub(" ", _NON_WORD_RE.sub(" ", text)).strip()


def tokenize_for_similarity(text: str) -> str:
    """Normaliza e remove stopwords/palavras muito curtas (usado no TF-IDF)."""
    return " ".join(t for t in normalize_text(text).split() if t not in PT_STOPWORDS and len(t) > 2)


def title_hash(title: str) -> str:
    return hashlib.sha256(normalize_text(title).encode("utf-8")).hexdigest()


def truncate(text: str, max_chars: int) -> str:
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:-") + "…"


def split_sentences(text: str) -> list:
    parts = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    return [p.strip() for p in parts if len(p.strip()) > 20]


# --- Créditos/legendas de foto que vêm colados no texto dos feeds -----------
_CAP = r"[A-ZÀ-Ú][\wÀ-ú]*"
_CREDIT = (
    r"(?:Reprodução(?:/[^\s.!?]+(?:\s+" + _CAP + r"){0,3})?"
    r"|Divulgação(?:/[^\s.!?]+(?:\s+" + _CAP + r"){0,3})?"
    r"|Getty Images(?:\s+via\s+" + _CAP + r")?"
    r"|(?:Foto|Imagem|Crédito):\s*[^\s.!?]+(?:\s+" + _CAP + r"){0,2})"
)
# legenda (sem pontuação final) + crédito + início de uma nova frase
_CAPTION_RE = re.compile(
    r"(?:(?<=[.!?])\s+|^)[^.!?]{10,}?\s*" + _CREDIT + r"\s+(?=[A-ZÀ-Ú\"“])"
)
_TRAILING_CREDIT_RE = re.compile(r"(?:(?<=[.!?])\s+|^)[^.!?]{10,}?\s*" + _CREDIT + r"\s*$")


def strip_photo_credits(text: str) -> str:
    """Remove legendas de foto coladas ao texto (ex.: '... Reprodução A Defesa Civil...')."""
    text = text or ""
    previous = None
    while previous != text:  # várias legendas em sequência
        previous = text
        text = _CAPTION_RE.sub(" ", text, count=1)
    text = _TRAILING_CREDIT_RE.sub("", text)
    return fix_punctuation_spacing(_WS_RE.sub(" ", text).strip())


def ends_sentence(text: str) -> bool:
    return bool(re.search(r"[.!?][\"”')\]]*$", (text or "").strip()))


def truncate_words(text: str, max_chars: int) -> str:
    """Corta em limite de palavra e fecha com reticências (sem partir palavras)."""
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"


def strip_repeated_lead(sentence: str, lead_words: int = 3) -> str:
    """Remove legenda/manchete colada sem pontuação que repete o início da frase.

    'Novas imagens mostram X no RS Novas imagens mostram como ficou Y.'
        -> 'Novas imagens mostram como ficou Y.'
    Só age quando a repetição começa com maiúscula (novo início de frase).
    """
    words = (sentence or "").split()
    if len(words) < lead_words * 2:
        return sentence
    lead = words[:lead_words]
    for j in range(lead_words, len(words) - lead_words + 1):
        if words[j][:1].isupper() and words[j:j + lead_words] == lead:
            return " ".join(words[j:])
    return sentence
