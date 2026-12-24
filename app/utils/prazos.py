# [back-19-data-de-entrega] Arquivo novo: transforma "7 dias úteis" em um dia do calendário.
from datetime import date, datetime, timedelta, timezone

BRASILIA = timezone(timedelta(hours=-3))  # o servidor roda em outro fuso; "hoje" é o de Brasília
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
# Feriados nacionais de data fixa: (dia, mês). Os municipais e estaduais não entram na conta.
FIXOS = {(1, 1), (21, 4), (1, 5), (7, 9), (12, 10), (2, 11), (15, 11), (20, 11), (25, 12)}


def pascoa(ano: int) -> date:
    """Domingo de Páscoa (conta conhecida como algoritmo de Meeus)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    mes, dia = divmod(h + m - 7 * n + 114, 31)
    return date(ano, mes, dia + 1)


def dia_util(d: date) -> bool:
    # Contados da Páscoa: segunda e terça de Carnaval, Sexta-feira Santa e Corpus Christi.
    return (d.weekday() < 5 and (d.day, d.month) not in FIXOS
            and (d - pascoa(d.year)).days not in (-48, -47, -2, 60))


def somar_dias_uteis(inicio: date, quantos: int) -> date:
    d = inicio
    while quantos > 0:
        d += timedelta(days=1)
        quantos -= dia_util(d)
    return d


# [back-26-area-da-cliente] novo: antes a conta do fuso ficava só dentro de dia_em_brasilia
def em_brasilia(quando: datetime) -> datetime:
    return quando.replace(tzinfo=timezone.utc).astimezone(BRASILIA)


def dia_em_brasilia(quando: datetime | None = None) -> date:
    """Sem data, é hoje. O banco guarda a hora em UTC, sem dizer o fuso."""
    if quando is None:
        return datetime.now(BRASILIA).date()
    return em_brasilia(quando).date()


def por_extenso(d: date) -> str:
    """date(2026, 12, 29) -> 'terça, 29/dez'"""
    return f"{DIAS[d.weekday()]}, {d.day}/{MESES[d.month - 1]}"
