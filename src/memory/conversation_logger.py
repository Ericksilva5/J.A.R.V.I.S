# src/memory/conversation_logger.py
#
# Salva o histórico de conversas no vault com estrutura:
#   conversations/AAAA-MM/AAAA-MM-DD.md
#
# Cada mês é uma pasta. Cada dia é um arquivo separado.
# Os arquivos contêm links [[]] do Obsidian para as memórias
# usadas/atualizadas naquele dia — isso gera o Graph View.

from datetime import datetime
from pathlib import Path
from config.settings import VAULT_CONVERSATIONS_DIR, VAULT_DIR
from src.memory.vault_manager import VaultManager

# Nomes dos meses em português
MESES = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
}

class ConversationLogger:
    """
        Registra conversas no vault com estrutura pasta-por-mês / arquivo-por-dia.

        Estrutura gerada no Obsidian:

            conversations/
            └── 2025-05/
                ├── 2025-05-10.md   ← arquivo do dia, com links para memórias
                └── 2025-05-11.md

        Cada arquivo de dia termina com uma seção de links:

            ## 🔗 Memórias referenciadas hoje
            - [[memory/preferencias]] — cor_favorita atualizada
            - [[memory/sobre_voce]]
    """
    
    def __init__(self, vault_manager: VaultManager):
        self.vault = vault_manager
        # Guarda quais arquivos de memória foram tocados no dia atual
        # para escrever os links no final do arquivo do dia
        self._memorias_do_dia: dict[str, str] = {}   # {caminho_relativo: motivo}

    # ── Caminhos ──────────────────────────────────────────────────────────

    def _pasta_mes(self, agora: datetime) -> Path:
        """
            Retorna o Path da pasta do mês (cria se não existir).
        """

        pasta = VAULT_CONVERSATIONS_DIR / agora.strftime("%Y-%m")
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta

    def _caminho_dia(self, agora: datetime) -> Path:
        """
            Retorna o Path do arquivo do dia atual.
        """

        pasta = self._pasta_mes(agora)
        return pasta / agora.strftime("%Y-%m-%d.md")

    def _caminho_relativo_dia(self, agora: datetime) -> str:
        """
            Caminho relativo do arquivo do dia para usar em links [[]] do Obsidian.
            Ex: "conversations/2025-05/2025-05-10"  (sem .md — Obsidian não precisa)
        """

        return f"conversations/{agora.strftime('%Y-%m/%Y-%m-%d')}"
    
    # ── Cabeçalho do dia ──────────────────────────────────────────────────
    
    def _garantir_cabecalho_dia(self, caminho: Path, agora: datetime) -> None:
        """
            Cria o cabeçalho do arquivo se for a primeira conversa do dia.
        """
        
        if not caminho.exists():
            mes_nome = MESES[agora.month]
            dia_semana = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"][agora.weekday()]
            cabecalho = (
                f"# {dia_semana}, {agora.day:02d} de {mes_nome} de {agora.year}\n\n"
                f"#conversa #{agora.strftime('%Y-%m')}\n\n"
                f"---\n\n"
            )
            self.vault.escrever(caminho, cabecalho)
    
    # ── Registro principal ─────────────────────────────────────────────────
    
    def registrar(self, mensagem_usuario: str, resposta_assistente: str, via_voz: bool = False, memorias_atualizadas: list[tuple[str, str]] | None = None,) -> None:
        """
            Registra um par mensagem/resposta no arquivo do dia atual.

            Args:
                mensagem_usuario: O que o usuário disse
                resposta_assistente: O que o assistente respondeu
                via_voz: Se True, marca a mensagem com [voz]
                memorias_atualizadas: Lista de (caminho_relativo, motivo) das memórias que foram criadas/atualizadas nestainteração — usada para gerar os links [[]]
        """
        
        agora = datetime.now()
        caminho = self._caminho_dia(agora)
        self._garantir_cabecalho_dia(caminho, agora)

        timestamp = agora.strftime("%Hh%M")
        prefixo_voz = "🎙 " if via_voz else ""

        entrada = (
            f"## {timestamp}\n"
            f"**Você:** {prefixo_voz}{mensagem_usuario}\n\n"
            f"**J.A.R.V.I.S.:** {resposta_assistente}\n\n"
            f"---\n\n"
        )
        self.vault.acrescentar(caminho, entrada)

        # Registra memórias tocadas para os links do dia
        if memorias_atualizadas:
            for caminho_mem, motivo in memorias_atualizadas:
                self._memorias_do_dia[caminho_mem] = motivo
    
    def salvar_links_do_dia(self) -> None:
        """
            Escreve (ou atualiza) a seção de links [[]] no final do arquivo do dia.
            Chamado pelo agente ao encerrar a sessão ou periodicamente.
            Gera as conexões visíveis no Graph View do Obsidian.
        """
        
        if not self._memorias_do_dia:
            return

        agora = datetime.now()
        caminho = self._caminho_dia(agora)

        # Remove seção de links anterior se já existir (para não duplicar)
        conteudo = self.vault.ler(caminho)
        marcador = "\n## 🔗 Memórias referenciadas"
        if marcador in conteudo:
            conteudo = conteudo[:conteudo.index(marcador)]
            self.vault.escrever(caminho, conteudo)

        # Escreve seção atualizada de links
        linhas_links = ["\n## 🔗 Memórias referenciadas\n"]
        for caminho_mem, motivo in self._memorias_do_dia.items():
            # Formato: - [[memory/preferencias]] — cor_favorita atualizada
            linhas_links.append(f"- [[{caminho_mem}]] — {motivo}")

        self.vault.acrescentar(caminho, "\n".join(linhas_links) + "\n")
    
    def adicionar_link_memoria(self, caminho_relativo: str, motivo: str) -> None:
        """
            Registra que uma memória foi tocada neste dia.
            Chamado pelo LongTermMemory quando salva ou atualiza um fato.

            Args:
                caminho_relativo: Ex: "memory/preferencias"
                motivo: Ex: "cor_favorita atualizada"
        """
        
        self._memorias_do_dia[caminho_relativo] = motivo
    
    # ── Busca ─────────────────────────────────────────────────────────────
    
    def buscar_nas_conversas(self, termo: str) -> str:
        """
            Busca um termo em todos os arquivos de conversa (incluindo subpastas de mês).
            Retorna um resumo formatado para injetar no prompt.
        """
        
        resultados = self.vault.buscar_em_pasta_recursivo(
            VAULT_CONVERSATIONS_DIR, termo
        )

        if not resultados:
            return ""

        linhas = [f"Encontrei menções a '{termo}' em conversas anteriores:"]
        for caminho_rel, ocorrencias in resultados.items():
            linhas.append(f"\n[{caminho_rel}]")
            for linha in ocorrencias[:3]:      # máximo 3 linhas por arquivo
                linhas.append(f"  {linha.strip()}")

        return "\n".join(linhas)
    
    def buscar_conversas_hoje(self) -> str:
        """
            Retorna o conteúdo das conversas de hoje para injetar no prompt.
            Usado quando o utilizador pergunta sobre o que foi dito mais cedo.
        """
        agora = datetime.now()
        caminho = self._caminho_dia(agora)

        conteudo = self.vault.ler(caminho)
        if not conteudo or conteudo.strip() == "":
            return ""

        # Remove a seção de links para não poluir o contexto
        marcador = "\n## 🔗 Memórias referenciadas"
        if marcador in conteudo:
            conteudo = conteudo[:conteudo.index(marcador)]

        return f"Histórico de conversas de hoje:\n\n{conteudo}"
    
    def buscar_conversas_recentes(self, dias: int = 30) -> str:
        from datetime import timedelta
        agora = datetime.now()
        conteudos = []
        total_chars = 0
        LIMITE_CHARS = 4000  # máximo a injetar no prompt

        for i in range(dias):
            data = agora - timedelta(days=i)
            caminho = self._caminho_dia(data)
            conteudo = self.vault.ler(caminho)

            if not conteudo or conteudo.strip() == "":
                continue

            # Remove seção de links
            marcador = "\n## 🔗 Memórias referenciadas"
            if marcador in conteudo:
                conteudo = conteudo[:conteudo.index(marcador)]

            conteudo = conteudo.strip()

            # Para se ultrapassar o limite
            if total_chars + len(conteudo) > LIMITE_CHARS:
                # Inclui só o que cabe
                espaco_restante = LIMITE_CHARS - total_chars
                if espaco_restante > 200:
                    conteudos.append(conteudo[:espaco_restante] + "\n[... truncado]")
                break

            conteudos.append(conteudo)
            total_chars += len(conteudo)

        if not conteudos:
            return ""

        return "Histórico de conversas recentes:\n\n" + "\n\n---\n\n".join(conteudos)