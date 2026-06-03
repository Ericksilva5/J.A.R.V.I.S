# src/ollama_client/client.py
#
# Responsabilidade: única ponte entre o Python e o Ollama local.
# Não faz nada além de enviar prompts e receber respostas.

import ollama
from typing import Generator

class OllamaClient:
    """
        Gerencia a comunicação com o servidor Ollama local.
        Usa streaming para exibir respostas palavra por palavra.
    """
    
    def __init__(self, model: str, base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self._verificar_conexao()
    
    def _verificar_conexao(self) -> None:
        """
            Testa se o Ollama está rodando antes de qualquer coisa.
        """
        try:
            ollama.list()
        except Exception as e:
            raise ConnectionError(
                "\n\n[ERRO] Não foi possível estabelecer conexão com o Ollama!\n"
                "Abra um terminal separado e execute: ollama serve\n"
                "Depois tente novamente.\n"
            )
    
    def enviar(self, mensagens: list[dict]) -> Generator[str, None, None]:
        """
            Envia uma lista de mensagens e retorna um gerador de chunks (streaming).
            
            Args:
                mensagens: Lista de dicts no formato [{"role": "user", "content": "..."}]

            Yields:
                Partes do texto conforme chegam do modelo (streaming)

            Exemplo de uso:
                for chunk in client.enviar(mensagens):
                    print(chunk, end="", flush=True)
        """
        
        try:
            stream = ollama.chat(
                model=self.model,
                messages=mensagens,
                stream=True,
            )
            for chunk in stream:
                # chunk.message.content pode ser None nos últimos chunks
                conteudo = chunk.message.content
                if conteudo:
                    yield conteudo
        except ollama.ResponseError as e:
            raise RuntimeError(f"Erro no modelo Ollama: {e}")
    
    def enviar_completo(self, mensagens: list[dict]) -> str:
        """
            Versão sem streaming — retorna a resposta completa de uma vez.
            Usado internamente pelo detector de intenções.
        """
        
        try:
            resposta = ollama.chat(
                model=self.model,
                mensagens=mensagens,
                stream=False,
            )
            return resposta.message.content
        except ollama.ResponseError as e:
            raise RuntimeError(f"Erro do modelo Ollama: {e}")