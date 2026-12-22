"""Regras puras (datas e texto). Não conhece banco nem interface."""
import unicodedata
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")
MARCOS = (0, 1, 7, 15, 30)  # 0 = vence hoje ou já venceu


def hoje() -> date:
    return datetime.now(FUSO).date()


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


def data_limite(congelamento: date, dias: int) -> date:
    return congelamento + timedelta(days=dias)


def dias_restantes(limite: date, ref: date) -> int:
    return (limite - ref).days


def marco_atual(restantes: int):
    """Menor marco já alcançado; None se faltam mais de 30 dias.
    Usa <= para não perder avisos se o PC ficar desligado."""
    return next((m for m in MARCOS if restantes <= m), None)
