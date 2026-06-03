# src/tools/datetime_tool.py
#
# Retorna data e hora atual em português.
# Simples mas essencial — o modelo não sabe o dia de hoje sem isso.

from datetime import datetime

DIAS_SEMANA = {
    0: "segunda-feira", 1: "terça-feira", 2: "quarta-feira",
    3: "quinta-feira", 4: "sexta-feira", 5: "sábado", 6: "domingo"
}

MESES = {
    1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril",
    5: "maio", 6: "junho", 7: "julho", 8: "agosto",
    9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro"
}

def obter_datetime_formatado() -> str:
    """
        Retorna a data e hora atual formatada em português.
        
        Exemplo de retorno:
        "Agora são 14h32 de quinta-feira, 05 de maio de 2025."
    """
    
    agora = datetime.now()
    dia_semana = DIAS_SEMANA[agora.weekday()]
    mes = MESES[agora.month]

    return (
        f"Agora são {agora.hour}h{agora.minute:02d} de {dia_semana}, "
        f"{agora.day:02d} de {mes} de {agora.year}."
    )


def obter_data_simples() -> str:
    """
        Retorna só a data no formato DD/MM/AAAA.
    """
    
    return datetime.now().strftime("%d/%m/%Y")