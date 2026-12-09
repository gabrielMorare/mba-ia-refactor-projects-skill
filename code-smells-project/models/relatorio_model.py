"""Consultas agregadas de vendas (uma consulta em vez de cinco)."""
from constants import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE
from database import get_db

SQL_TOTAIS_PEDIDOS = """
    SELECT COUNT(*) AS total_pedidos,
           SUM(total) AS faturamento,
           COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS pendentes,
           COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS aprovados,
           COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS cancelados
    FROM pedidos
"""


def totais_pedidos():
    linha = get_db().execute(
        SQL_TOTAIS_PEDIDOS, (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO)
    ).fetchone()
    return dict(linha)
