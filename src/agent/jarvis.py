# src/agent/jarvis.py

import re
from src.ollama_client.client import OllamaClient
from src.agent.intent_detector import IntentDetector, Intencao
from src.agent.prompt_builder import PromptBuilder
from src.memory.vault_manager import VaultManager
from src.memory.conversation_logger import ConversationLogger
from src.memory.long_term_memory import LongTermMemory
from src.memory.reminder_manager import ReminderManager
from src.tools.web_search import buscar_web, extrair_query_da_mensagem
from src.tools.weather import buscar_clima
from config.settings import NOME_ASSISTENTE
from typing import Generator


class Jarvis:

    def __init__(self, ollama_client: OllamaClient):
        self.cliente = ollama_client
        self.detector = IntentDetector()
        self.prompt_builder = PromptBuilder()

        self.vault = VaultManager()
        self.conversation_log = ConversationLogger(self.vault)
        self.long_term = LongTermMemory(self.vault)
        self.reminders = ReminderManager(self.vault)

        self.long_term.definir_logger(self.conversation_log)
        self.historico_sessao: list[dict] = []

    def verificar_lembretes_iniciais(self) -> list[str]:
        return self.reminders.verificar_lembretes_hoje()

    def encerrar_sessao(self) -> None:
        self.conversation_log.salvar_links_do_dia()

    def _extrair_termo_busca_conversa(self, mensagem: str) -> str:
        """
        Extrai um termo de busca limpo da mensagem do usuário.
        Remove frases de contexto e fica só com o assunto relevante.
        """
        msg = mensagem.lower().strip()

        # Frases que indicam busca no histórico do dia — retorna vazio
        # para buscar as conversas de hoje de forma ampla
        frases_hoje = [
            "mais cedo", "conversa de hoje", "hoje mais cedo",
            "primeira conversa", "conversa anterior", "antes de agora",
            "nossa conversa", "o que falamos", "oque falamos",
            "o que perguntei", "oque perguntei", "o que falei", "oque falei",
            "lembra do que falamos", "lembra oque falamos",
            "ultimas conversas", "últimas conversas",
            "ultima vez que conversamos", "última vez que conversamos",
            "ultima vez que falamos", "última vez que falamos",
            "conversas anteriores", "conversas passadas",
            "historico", "histórico",
            "ja conversamos", "já conversamos",
            "ja falamos", "já falamos",
        ]
        for frase in frases_hoje:
            if frase in msg:
                # Retorna string vazia — o sistema vai buscar as conversas de hoje
                return ""

        # Remove prefixos comuns e fica com o assunto
        prefixos = [
            "o que a gente falou sobre ", "o que falamos sobre ",
            "oque falamos sobre ", "você disse sobre ",
            "falamos sobre ", "conversamos sobre ",
            "você mencionou sobre ", "o que disse sobre ",
        ]
        for prefixo in prefixos:
            if msg.startswith(prefixo):
                return mensagem[len(prefixo):].strip()

        return mensagem

    def processar(self, mensagem: str, via_voz: bool = False) -> Generator[str, None, None]:

        # ── 1. Detectar intenção
        intencao = self.detector.detectar(mensagem)

        # ── 2. Buscar memórias
        memorias = self.long_term.carregar_todas_memorias()

        if self.detector.requer_busca_memoria(intencao):
            termo = self._extrair_termo_busca_conversa(mensagem)

            if termo == "":
                # Busca ampla nas conversas de hoje
                contexto_conversas = self.conversation_log.buscar_conversas_hoje()
                if not contexto_conversas:
                    contexto_conversas = self.conversation_log.buscar_conversas_recentes(dias=30)
            else:
                # Busca pelo termo específico em todas as conversas
                contexto_conversas = self.conversation_log.buscar_nas_conversas(termo)

            if contexto_conversas:
                memorias = f"{memorias}\n\n{contexto_conversas}"

        # ── 3. Ferramentas
        contexto_ferramentas = ""

        if self.detector.requer_busca_web(intencao):
            query = extrair_query_da_mensagem(mensagem)
            contexto_ferramentas = buscar_web(query)

        elif self.detector.requer_clima(intencao):
            contexto_ferramentas = buscar_clima()

        # ── 4. Montar prompt e enviar
        mensagens = self.prompt_builder.construir_mensagens(
            historico=self.historico_sessao,
            mensagem_atual=mensagem,
            memorias=memorias,
            contexto_ferramentas=contexto_ferramentas,
        )

        resposta_completa = ""
        for chunk in self.cliente.enviar(mensagens):
            resposta_completa += chunk
            yield chunk

        # ── 5. Salvar memórias e conversa
        self._extrair_e_salvar_memoria(mensagem, intencao)

        self.conversation_log.registrar(
            mensagem_usuario=mensagem,
            resposta_assistente=resposta_completa,
            via_voz=via_voz,
        )

        self.historico_sessao.append({"role": "user", "content": mensagem})
        self.historico_sessao.append({"role": "assistant", "content": resposta_completa})

    def _extrair_e_salvar_memoria(self, mensagem: str, intencao: Intencao) -> None:
        padroes_memoria = [
            (r"meu nome é\s+(\w+)", "nome", "pessoal"),
            (r"me\s+chamo\s+(\w+)", "nome", "pessoal"),
            (r"minha cor favorita (?:agora )?é\s+(\w+)", "cor_favorita", "preferencias"),
            (r"moro em\s+(.+?)(?:\.|$)", "cidade", "pessoal"),
            (r"trabalho como\s+(.+?)(?:\.|$)", "profissao", "pessoal"),
            (r"meu time (?:é|favorito é)\s+(.+?)(?:\.|$)", "time", "preferencias"),
        ]

        msg = mensagem.lower()
        for padrao, chave, categoria in padroes_memoria:
            match = re.search(padrao, msg)
            if match:
                valor = match.group(1).strip()
                self.long_term.salvar_fato(chave, valor, categoria)