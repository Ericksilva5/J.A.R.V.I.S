# src/memory/reminder_manager.py
#
# Cria, lista e verifica lembretes.
# Verifica lembretes vencidos toda vez que o assistente é iniciado.

from datetime import datetime
import re
from config.settings import VAULT_REMINDERS_DIR
from src.memory.vault_manager import VaultManager

class ReminderManager:
    """
        Gerencia lembretes armazenados no vault.
        
        Estrutura do lembretes_ativos.md:
        
        # Lembretes Ativos
        
        - [ ] **20/05/2025** — Renovar a CNH
        - [ ] **15/05/2025 10:00** — Ligar pro João
    """

    def __init__(self, vault_manager: VaultManager):
        self.vault = vault_manager
        self.arquivo_ativos = VAULT_REMINDERS_DIR / "lembretes_ativos.md"
        self.arquivo_concluidos = VAULT_REMINDERS_DIR / "lembretes_concluidos.md"

    def criar_lembrete(self, descricao: str, data_str: str) -> str:
        """
            Cria um novo lembrete.
            
            Args:
                descricao: O que lembrar (ex: "Ligar pro médico")
                data_str: Data formatada (ex: "20/05/2025" ou "20/05/2025 10:00")
                
            Returns:
                Mensagem de confirmação
        """
        
        conteudo = self.vault.ler(self.arquivo_ativos)
        nova_linha = f"- [ ] **{data_str}** — {descricao}\n"
        self.vault.acrescentar(self.arquivo_ativos, nova_linha)
        return f"Lembrete criado: {descricao} para {data_str}"

    def verificar_lembretes_hoje(self) -> list[str]:
        """
            Verifica se há lembretes para hoje ou atrasados.
            Retorna lista de descrições dos lembretes encontrados.
        """
        
        hoje = datetime.now().date()
        conteudo = self.vault.ler(self.arquivo_ativos)
        lembretes_vencidos = []

        padrao = re.compile(r"- \[ \] \*\*(\d{2}/\d{2}/\d{4}(?:\s+\d{2}:\d{2})?)\*\* — (.+)")

        for match in padrao.finditer(conteudo):
            data_str_raw = match.group(1).strip().split()[0]  # Pega só a data
            descricao = match.group(2).strip()

            try:
                data_lembrete = datetime.strptime(data_str_raw, "%d/%m/%Y").date()
                if data_lembrete <= hoje:
                    lembretes_vencidos.append(descricao)
            except ValueError:
                continue

        return lembretes_vencidos

    def listar_ativos(self) -> str:
        """
            Retorna o conteúdo dos lembretes ativos formatado.
        """
        
        conteudo = self.vault.ler(self.arquivo_ativos)
        linhas = [l for l in conteudo.split("\n") if l.startswith("- [ ]")]
        if not linhas:
            return "Nenhum lembrete ativo."
        return "\n".join(linhas)
