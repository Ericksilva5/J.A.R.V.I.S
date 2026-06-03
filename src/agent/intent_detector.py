# src/agent/intent_detector.py
#
# Classifica a intenção de cada mensagem do usuário.
# Funciona em duas camadas: primeiro tenta regex rápido,
# depois usa o modelo para casos ambíguos.

import re
from enum import Enum
from config.settings import COMANDO_ATIVAR_VOZ, COMANDO_DESATIVAR_VOZ

class Intencao(Enum):
    """
        Todas as intenções possíveis que o sistema reconhece.
    """
    
    ATIVAR_VOZ = "ativar_voz"
    DESATIVAR_VOZ = "desativar_voz"
    CRIAR_LEMBRETE = "criar_lembrete"
    LISTAR_LEMBRETES = "listar_lembretes"
    ATUALIZAR_MEMORIA = "atualizar_memoria"
    BUSCAR_CONVERSA = "buscar_conversa"
    BUSCAR_WEB = "buscar_web"
    CONSULTAR_CLIMA = "consultar_clima"
    CONSULTAR_DATA_HORA = "consultar_data_hora"
    CONVERSA_GERAL = "conversa_geral"

# Padrões de regex para detecção rápida (sem chamar o modelo)
PADROES_INTENCAO = {
    Intencao.ATIVAR_VOZ: [
        r"\!voz",
        r"(quero|ativa|ativar|modo)\s+(falar|voz|áudio|audio)",
        r"falar\s+por\s+voz",
    ],
    Intencao.DESATIVAR_VOZ: [
        r"\!texto",
        r"(volta|voltar|modo)\s+texto",
        r"(desativa|desativar)\s+voz",
    ],
    Intencao.CRIAR_LEMBRETE: [
        r"me\s+lembr[ea]",
        r"lembrete\s+de",
        r"não\s+me\s+(deixa|deixe)\s+esquecer",
        r"preciso\s+lembrar",
        r"anota\s+(aí|isso)",
    ],
    Intencao.LISTAR_LEMBRETES: [
        r"(quais|quais são|mostra|lista)\s+(meus\s+)?lembretes",
        r"o\s+que\s+tenho\s+pra\s+fazer",
        r"tenho\s+algo\s+pendente",
    ],
    Intencao.ATUALIZAR_MEMORIA: [
        r"(minha|meu)\s+\w+\s+(é|são|agora\s+é|favorit)",
        r"me\s+chamo",
        r"meu\s+nome\s+é",
        r"trabalho\s+(em|como|na|no)",
        r"moro\s+(em|na|no)",
        r"agora\s+(gosto|prefiro|odeio|curto)",
    ],
    Intencao.BUSCAR_CONVERSA: [
        r"(falamos?|conversamos?|disse|falei)\s+(sobre|de)",
        r"semana\s+passada",
        r"ontem\s+(você|vc|falou|disse)",
        r"o\s+que\s+a\s+gente\s+falou",
        r"você\s+(disse|falou|mencionou)",
        r"lembra\s+(do\s+que|oque)\s+falamos",
        r"lembra\s+da\s+nossa\s+conversa",
        r"primeira\s+conversa",
        r"\bmais\s+cedo\b",
        r"conversa\s+de\s+hoje",
        r"hoje\s+mais\s+cedo",
        r"oque\s+perguntei",
        r"o\s+que\s+perguntei",
        r"oque\s+falei",
        r"o\s+que\s+falei",
        r"nossa\s+conversa\s+anterior",
        r"antes\s+de\s+agora",
        r"pouco\s+mais\s+cedo",
        r"andavamos\s+a\s+falar",
        r"andamos\s+a\s+falar",
        r"estavamos\s+a\s+falar",
        r"est[aá]vamos\s+a\s+falar",
        r"me\s+dis\s+oque",
        r"me\s+diz\s+oque",
        r"me\s+dis\s+o\s+que",
        r"tem\s+certeza\s+que\s+n[aã]o\s+falamos",
        r"n[aã]o\s+falamos\s+nada",
        r"falamos\s+nada",
        r"nossa\s+(ultima|última)\s+conversa",
        r"anteriormente\s+(falamos|disse|conversamos)",
        r"recentemente\s+(falamos|disse|conversamos)",
        r"ha\s+pouco",
        r"h[aá]\s+pouco",
        r"ultimas?\s+conversas",
        r"[uú]ltima[s]?\s+conversa[s]?",
        r"ultima\s+vez\s+que\s+conversamos",
        r"[uú]ltima\s+vez\s+que\s+conversamos",
        r"ultima\s+vez\s+que\s+falamos",
        r"[uú]ltima\s+vez\s+que\s+falamos",
        r"quando\s+(foi\s+a\s+ultima|foi\s+a\s+[uú]ltima)",
        r"quando\s+conversamos\s+pela\s+ultima",
        r"historico\s+de\s+conversas",
        r"hist[oó]rico\s+de\s+conversas",
        r"conversas\s+anteriores",
        r"conversas\s+passadas",
        r"j[aá]\s+conversamos",
        r"j[aá]\s+falamos",
    ],
    Intencao.BUSCAR_WEB: [
        # padrões que já existem...
        r"(últimas?|recentes?)\s+notícias",
        r"pesquisa\s+(sobre|a\s+respeito)",
        r"o\s+que\s+(está\s+acontecendo|tá\s+rolando)",
        r"novidades\s+(em|sobre|de|do|da)",
        r"me\s+(traz?|busca|procura|pesquisa)",
        r"(busca|pesquisa|procura)\s+na\s+internet",
        # novos padrões para linguagem informal
        r"o\s+que\s+t[aá]\s+rolando",
        r"oque\s+t[aá]\s+rolando",
        r"t[aá]\s+rolando\s+no\s+mundo",
        r"novidade[s]?\s+do\s+mundo",
        r"o\s+que\s+aconteceu",
        r"me\s+conta\s+as?\s+novidade",
        r"notícia[s]?\s+de\s+hoje",
        r"o\s+que\s+h[aá]\s+de\s+novo",
        r"t[aá]\s+acontecendo",
        r"verifica\s+novamente",
        r"verifica\s+de\s+novo",
        r"pesquisa\s+de\s+novo",
        r"busca\s+de\s+novo",
        r"me\s+tras\s+as\s+fontes",
        r"qual\s+a\s+fonte",
        r"de\s+onde\s+tirou",
        r"me\s+tras\s+mais\s+detalhes",
        r"me\s+conta\s+mais\s+sobre",
        r"(doença|virus|surto)\s+que\s+(preocupou|assustou|tá|está)",
        r"nova\s+doença",
        r"surto\s+de",
    ],
    Intencao.CONSULTAR_CLIMA: [
        r"(tempo|clima|temperatura|chuva|sol)\s+(hoje|agora|amanhã)",
        r"como\s+está\s+o\s+(tempo|clima)",
        r"vai\s+chover",
        r"preciso\s+de\s+guarda.chuva",
        r"(faz?|está)\s+frio",
        r"(faz?|está)\s+calor",
        r"clima\s+atual",
        r"tempo\s+atual",
        r"temperatura\s+atual",
        r"clima\s+agora",
        r"tempo\s+agora",
        r"temperatura\s+agora",
        r"como\s+t[aá]\s+o\s+(tempo|clima)",
        r"como\s+est[aá]\s+o\s+(tempo|clima)",
        r"qual\s+(o|a)\s+(clima|temperatura|tempo)",
        r"que\s+temperatura",
        r"quantos\s+graus",
        r"t[aá]\s+(frio|calor|quente|fresco)",
        r"previs[aã]o\s+do\s+tempo",
        r"previs[aã]o\s+para\s+hoje",
        r"como\s+fica\s+o\s+tempo",
        r"como\s+estar[aá]\s+o\s+tempo",
    ],
    Intencao.CONSULTAR_DATA_HORA: [
        r"que\s+horas?\s+(são|é)",
        r"qual\s+(é\s+a\s+data|o\s+dia)",
        r"que\s+dia\s+é",
        r"que\s+horas?\s+(são|está)\s+agora",
    ],
}

class IntentDetector:
    """
        Detecta a intenção de uma mensagem usando regex rápido.
        Retorna Intencao.CONVERSA_GERAL quando nenhum padrão bate.
    """

    def detectar(self, mensagem: str) -> Intencao:
        """
            Analisa a mensagem e retorna a intenção detectada.
            
            A ordem importa: padrões mais específicos são verificados primeiro.
        """
        
        msg = mensagem.lower().strip()

        # Verifica cada intenção na ordem definida
        for intencao, padroes in PADROES_INTENCAO.items():
            for padrao in padroes:
                if re.search(padrao, msg):
                    return intencao

        return Intencao.CONVERSA_GERAL

    def requer_busca_web(self, intencao: Intencao) -> bool:
        return intencao == Intencao.BUSCAR_WEB

    def requer_clima(self, intencao: Intencao) -> bool:
        return intencao == Intencao.CONSULTAR_CLIMA

    def requer_busca_memoria(self, intencao: Intencao) -> bool:
        return intencao == Intencao.BUSCAR_CONVERSA

    def é_comando_voz(self, intencao: Intencao) -> tuple[bool, bool]:
        """
            Retorna (é_comando_voz, deve_ativar).
            Ex: (True, True) = ativar voz | (True, False) = desativar voz
        """
        if intencao == Intencao.ATIVAR_VOZ:
            return True, True
        if intencao == Intencao.DESATIVAR_VOZ:
            return True, False
        return False, False