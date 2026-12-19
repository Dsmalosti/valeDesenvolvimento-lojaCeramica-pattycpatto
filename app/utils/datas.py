# [back-12-promocoes] Arquivo novo: a data de hoje no horário da Patricia.
from datetime import date, datetime, timedelta, timezone

# O servidor usa UTC. O dia da Patricia vira à meia-noite de São Paulo (UTC-3; o Brasil não tem
# horário de verão desde 2019). Antes esta constante ficava no metrics_service.py.
FUSO = timedelta(hours=-3)


def hoje() -> date:
    return (datetime.now(timezone.utc) + FUSO).date()
