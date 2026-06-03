# src/memory/long_term_memory.py
#
# Gerencia memórias de longo prazo: fatos sobre o usuário, preferências.
# Quando salva ou atualiza um fato, também:
#   1. Acrescenta um backlink no arquivo de memória apontando para o dia da conversa
#   2. Notifica o ConversationLogger para ele criar o link [[]] inverso no dia


import re
from datetime import datetime
from pathlib import Path
from config.settings import VAULT_MEMORY_DIR
from src.memory.vault_manager import VaultManager

class LongTermMemory:
    """
        Gerencia memórias persistentes sobre o usuário.

        Estrutura de sobre_voce.md com backlinks:

            # Sobre Você

            - **nome:** João
            → [[conversations/2025-05/2025-05-01]]
            - **cor_favorita:** preto
            → [[conversations/2025-05/2025-05-10]] *(atualizado de azul)*

        Os backlinks aparecem como conexões no Graph View do Obsidian.
    """
    
    def __init__(self, vault_manager: VaultManager):
        self.vault = vault_manager
        self._conversation_logger = None   # injetado pelo Jarvis após criação
        
        # Mapeia categorias para arquivos e seus caminhos relativos (para links)
        self.arquivos = {
            "pessoal": VAULT_MEMORY_DIR / "sobre_voce.md",
            "preferencias": VAULT_MEMORY_DIR / "preferencias.md",
            "conhecimentos": VAULT_MEMORY_DIR / "conhecimentos.md",
        }
        self.caminhos_relativos = {
            "pessoal": "memory/sobre_voce",
            "preferencias": "memory/preferencias",
            "conhecimentos": "memory/conhecimentos",
        }
    
    def definir_logger(self, conversation_logger) -> None:
        """
            Recebe a referência ao ConversationLogger para poder notificá-lo
            quando uma memória é tocada (gera o link bidirecional).
            Chamado pelo Jarvis.__init__ após criar ambos os objetos.
        """
        
        self._conversation_logger = conversation_logger

    def _link_dia_atual(self) -> str:
        """
            Retorna o link [[]] do Obsidian para o arquivo do dia atual.
        """
        
        agora = datetime.now()
        return f"conversations/{agora.strftime('%Y-%m/%Y-%m-%d')}"
    
    def salvar_fato(self, chave: str, valor: str, categoria: str = "pessoal") -> None:
        """
            Salva ou atualiza um fato sobre o usuário.
            Se a chave já existe, atualiza o valor e registra a mudança no backlink.
            Se não existe, cria com backlink para o dia atual.

            Args:
                chave: Identificador do fato (ex: "cor_favorita")
                valor: Valor do fato (ex: "preto")
                categoria: "pessoal", "preferencias" ou "conhecimentos"
        """
        
        if categoria not in self.arquivos:
            categoria = "pessoal"
        
        caminho = self.arquivos[categoria]
        caminho_rel = self.caminhos_relativos[categoria]
        conteudo = self.vault.ler(caminho)
        link_dia = self._link_dia_atual()
        
        # Padrão que captura a entrada completa (chave + valor + possível backlink)
        # Exemplo de linha: "- **cor_favorita:** azul"
        # Seguida de:       "  → [[conversations/2025-04/2025-04-28]]"
        
        padrao_bloco = re.compile(
            rf"(^- \*\*{re.escape(chave)}\*\*:.*(?:\n  →.*)?)",
            re.MULTILINE
        )
        
        match = padrao_bloco.search(conteudo)
        if match:
            # Chave existe — pega o valor antigo para registrar no backlink
            linha_atual = match.group(1).split("\n")[0]
            valor_antigo_match = re.search(r":\*\*\s*(.+)$", linha_atual)
            valor_antigo = valor_antigo_match.group(1).strip() if valor_antigo_match else "?"
            
            novo_bloco = (
                f"- **{chave}:** {valor}\n"
                f"  → [[{link_dia}]] *(atualizado de {valor_antigo})*"
            )
            conteudo = padrao_bloco.sub(novo_bloco, conteudo)
            motivo = f"{chave} atualizado ({valor_antigo} → {valor})"
        else:
            # Chave nova — adiciona ao final com backlink de origem
            if not conteudo.endswith("\n"):
                conteudo += "\n"
            conteudo += (
                f"- **{chave}:** {valor}\n"
                f"  → [[{link_dia}]]\n"
            )
            motivo = f"{chave} registrado"
        
        self.vault.escrever(caminho, conteudo)
        
        # Notifica o logger para adicionar o link [[]] no arquivo do dia
        if self._conversation_logger:
            self._conversation_logger.adicionar_link_memoria(caminho_rel, motivo)
    
    def buscar_fato(self, chave: str) -> str | None:
        """
            Busca o valor de um fato pelo nome da chave.
            Retorna None se não encontrado.
        """
        
        for caminho in self.arquivos.values():
            conteudo = self.vault.ler(caminho)
            padrao = re.compile(
                rf"^- \*\*{re.escape(chave)}\*\*:\s*(.+)$", re.MULTILINE
            )
            match = padrao.search(conteudo)
            if match:
                return match.group(1).strip()
        
        return None
    
    def carregar_todas_memorias(self) -> str:
        """
            Carrega o conteúdo de todos os arquivos de memória.
            Retorna texto formatado para injetar no prompt.
            Remove os backlinks (→ [[...]]) para não poluir o contexto do modelo.
        """
        
        partes = []

        for caminho in self.arquivos.values():
            conteudo = self.vault.ler(caminho).strip()
            # Remove linhas de backlink — o modelo não precisa delas
            linhas = [
                l for l in conteudo.split("\n")
                if l.strip()
                and not l.startswith("#")
                and not l.strip().startswith("→ [[")
                and not l.strip().startswith(">")
            ]
            if linhas:
                partes.append("\n".join(linhas))

        if not partes:
            return "Nenhuma memória salva ainda."

        return "\n\n".join(partes)