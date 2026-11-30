"""Exceções específicas da aplicação."""


class NewsIntelligenceError(Exception):
    """Erro base da aplicação."""


class CollectorError(NewsIntelligenceError):
    """Falha ao coletar notícias de uma fonte."""


class SourceConfigError(NewsIntelligenceError):
    """Arquivo/entrada de fontes inválido."""


class AIServiceError(NewsIntelligenceError):
    """Falha ao gerar resumo com o provedor de IA."""
