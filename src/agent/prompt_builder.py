# src/agent/prompt_builder.py
#
# Monta o prompt completo que vai para o Ollama a cada mensagem.
# O modelo não tem memória — tudo precisa estar dentro do prompt.

from pathlib import Path
from config.settings import CONFIG_DIR, HISTORICO_MAXIMO
from src.tools.datetime_tool import obter_datetime_formatado


class PromptBuilder:
    """
        Constrói o prompt completo para cada chamada ao modelo.
        
        O prompt final tem esta estrutura:
        
        [SISTEMA]
        Personalidade + data/hora + memórias + contexto de ferramentas
        
        [HISTÓRICO]
        Últimas N mensagens da sessão
        
        [MENSAGEM ATUAL]
        O que o usuário acabou de dizer
    """

    def __init__(self):
        self.system_prompt_base = self._carregar_system_prompt()

    def _carregar_system_prompt(self) -> str:
        """
            Carrega o system_prompt.txt do disco.
        """
        
        caminho = CONFIG_DIR / "system_prompt.txt"
        if not caminho.exists():
            return "Você é J.A.R.V.I.S., um assistente pessoal inteligente."
        return caminho.read_text(encoding="utf-8")

    def construir_system_prompt(
        self,
        memorias: str = "",
        contexto_ferramentas: str = ""
    ) -> str:
        """
            Monta o system prompt com as variáveis injetadas.
            
            Args:
                memorias: Memórias do usuário carregadas do vault
                contexto_ferramentas: Resultado de clima, web search, etc.
        """
        
        return (
            self.system_prompt_base
            .replace("{datetime}", obter_datetime_formatado())
            .replace("{memories}", memorias or "Nenhuma memória salva ainda.")
            .replace("{tool_context}", contexto_ferramentas or "Nenhum contexto adicional.")
        )

    def construir_mensagens(
        self,
        historico: list[dict],
        mensagem_atual: str,
        memorias: str = "",
        contexto_ferramentas: str = ""
    ) -> list[dict]:
        """
            Monta a lista completa de mensagens para enviar ao Ollama.
            
            Args:
                historico: Lista de mensagens anteriores da sessão
                mensagem_atual: Mensagem que o usuário acabou de enviar
                memorias: Contexto de memória do vault
                contexto_ferramentas: Resultado das ferramentas usadas
                
            Returns:
                Lista de dicts no formato esperado pelo Ollama
        """
        
        system_prompt = self.construir_system_prompt(memorias, contexto_ferramentas)

        # Limita o histórico para não explodir o contexto do modelo
        historico_recente = historico[-HISTORICO_MAXIMO:] if len(historico) > HISTORICO_MAXIMO else historico

        mensagens = [
            {"role": "system", "content": system_prompt},
            *historico_recente,
            {"role": "user", "content": mensagem_atual},
        ]

        return mensagens