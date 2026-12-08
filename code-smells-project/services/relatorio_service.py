"""Relatório de vendas: faturamento, desconto por faixa e ticket médio."""
from constants import CASAS_DECIMAIS_MOEDA, FAIXAS_DESCONTO
from models import relatorio_model


def calcular_desconto(faturamento):
    for limite, taxa in FAIXAS_DESCONTO:
        if faturamento > limite:
            return faturamento * taxa
    return 0


def gerar_relatorio_vendas():
    totais = relatorio_model.totais_pedidos()
    total_pedidos = totais["total_pedidos"]
    faturamento = totais["faturamento"]
    if faturamento is None:
        faturamento = 0
    desconto = calcular_desconto(faturamento)
    ticket_medio = round(faturamento / total_pedidos, CASAS_DECIMAIS_MOEDA) if total_pedidos > 0 else 0

    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, CASAS_DECIMAIS_MOEDA),
        "desconto_aplicavel": round(desconto, CASAS_DECIMAIS_MOEDA),
        "faturamento_liquido": round(faturamento - desconto, CASAS_DECIMAIS_MOEDA),
        "pedidos_pendentes": totais["pendentes"],
        "pedidos_aprovados": totais["aprovados"],
        "pedidos_cancelados": totais["cancelados"],
        "ticket_medio": ticket_medio,
    }
