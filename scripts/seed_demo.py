"""Insere notícias fictícias para testar o pipeline sem internet.

Uso:  python scripts/seed_demo.py   &&   python scripts/run_analysis.py
"""
import _bootstrap  # noqa: F401
from datetime import timedelta

from app.collectors.base import RawArticle
from app.database.connection import SessionLocal, init_db
from app.repositories.news_repository import NewsRepository
from app.utils.date_utils import utcnow

DEMO = [
    ("Portal A", "Economia", "Governo anuncia novo pacote de medidas econômicas",
     "O governo federal anunciou nesta manhã um pacote de medidas para estimular a economia e conter a inflação."),
    ("Portal B", "Economia", "Ministério divulga medidas para estimular a economia",
     "As medidas econômicas foram detalhadas pelo ministério e incluem crédito e redução de impostos."),
    ("Portal C", "Economia", "Novas medidas econômicas são anunciadas pelo governo federal",
     "Pacote de medidas econômicas do governo prevê estímulo ao crédito para pequenas empresas."),
    ("Portal A", "Esportes", "Seleção brasileira vence amistoso por 2 a 0",
     "A seleção brasileira venceu o amistoso com gols no primeiro e no segundo tempo."),
    ("Portal B", "Esportes", "Brasil derrota adversário em amistoso com dois gols",
     "Em amistoso disputado na noite de ontem, a seleção brasileira marcou duas vezes e venceu."),
    ("Portal C", "Tecnologia", "Nova ferramenta de inteligência artificial é lançada para empresas",
     "Empresa lança ferramenta de inteligência artificial voltada ao atendimento ao cliente."),
]


def main() -> None:
    init_db()
    now = utcnow()
    articles = [
        RawArticle(title=t, url=f"https://exemplo.test/{i}", source=src, category=cat, content=txt,
                   published_at=now - timedelta(hours=i), prominence=1 - i / len(DEMO))
        for i, (src, cat, t, txt) in enumerate(DEMO)
    ]
    with SessionLocal() as db:
        print("Inseridas:", NewsRepository(db).add_many(articles))


if __name__ == "__main__":
    main()
