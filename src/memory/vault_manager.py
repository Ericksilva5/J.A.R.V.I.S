# src/memory/vault_manager.py
#
# Camada BASE de acesso ao vault.
# Todos os outros módulos de memória usam esse para ler/escrever arquivos.
# Regra: este arquivo não sabe NADA sobre o que os dados significam.


from pathlib import Path
from config.settings import VAULT_DIR, VAULT_CONVERSATIONS_DIR, VAULT_MEMORY_DIR, VAULT_REMINDERS_DIR

class VaultManager:
    """
        Gerencia o acesso físico aos arquivos do vault do Obsidian.
        Cria a estrutura de pastas se não existir.
    """
    
    def __init__(self):
        self._garantir_estrutura()
    
    def _garantir_estrutura(self) -> None:
        """
            Cria todas as pastas do vault se não existirem.
        """
        
        for pasta in [VAULT_DIR, VAULT_CONVERSATIONS_DIR, VAULT_MEMORY_DIR, VAULT_REMINDERS_DIR]:
            pasta.mkdir(parents=True, exist_ok=True)
        
        # Cria arquivos de memória base se não existirem
        arquivos_base = {
            VAULT_MEMORY_DIR / "sobre_voce.md": (
                "# Sobre Você\n\n"
                "> Fatos pessoais aprendidos pelo J.A.R.V.I.S. ao longo das conversas.\n\n"
            ),
            VAULT_MEMORY_DIR / "preferencias.md": (
                "# Preferências\n\n"
                "> Gostos e preferências suas atualizados automaticamente.\n\n"
            ),
            VAULT_MEMORY_DIR / "conhecimentos.md": (
                "# Conhecimentos\n\n"
                "> Contextos e situações aprendidos sobre sua vida.\n\n"
            ),
            VAULT_REMINDERS_DIR / "lembretes_ativos.md": "# Lembretes Ativos\n\n",
            VAULT_REMINDERS_DIR / "lembretes_concluidos.md": "# Lembretes Concluídos\n\n",
            VAULT_DIR / "index.md": (
                "# J.A.R.V.I.S. — Índice do Vault\n\n"
                "## 🗂 Memória\n"
                "- [[memory/sobre_voce|Sobre Você]]\n"
                "- [[memory/preferencias|Preferências]]\n"
                "- [[memory/conhecimentos|Conhecimentos]]\n\n"
                "## 🔔 Lembretes\n"
                "- [[reminders/lembretes_ativos|Lembretes Ativos]]\n"
                "- [[reminders/lembretes_concluidos|Lembretes Concluídos]]\n\n"
                "## 💬 Conversas\n"
                "As conversas ficam em `conversations/AAAA-MM/AAAA-MM-DD.md`\n"
            ),
        }
        
        for caminho, conteudo_inicial in arquivos_base.items():
            if not caminho.exists():
                caminho.write_text(conteudo_inicial, encoding="utf-8")

    def ler(self, caminho: Path) -> str:
        """
            Lê o conteúdo de um arquivo. Retorna string vazia se não existir.
        """
        
        if not caminho.exists():
            return ""
        return caminho.read_text(encoding="utf-8")
    
    def escrever(self, caminho: Path, conteudo: str) -> None:
        """
            Sobrescreve completamente um arquivo com novo conteúdo.
        """
        
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(conteudo, encoding="utf-8")
    
    def acrescentar(self, caminho: Path, conteudo: str) -> None:
        """
            Adiciona conteúdo ao final de um arquivo (sem apagar o que já existe).
        """
        
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with open(caminho, "a", encoding="utf-8") as f:
            f.write(conteudo)
    
    def buscar_em_arquivo(self, caminho: Path, termo: str) -> list[str]:
        """
            Busca um termo em um arquivo e retorna as linhas que contêm o termo.
            Busca case-insensitive.
        """
        
        if not caminho.exists():
            return []
        conteudo = self.ler(caminho)
        linhas = conteudo.split("\n")
        return [linha for linha in linhas if termo.lower() in linha.lower()]

    def buscar_em_pasta_recursivo(self, pasta: Path, termo: str) -> dict[str, list[str]]:
        """
        Busca um termo em todos os arquivos .md de uma pasta e subpastas.
        Retorna dict: {caminho_relativo: [linhas encontradas]}
        Usa rglob para navegar a estrutura mês/dia.
        """
        resultados = {}
        if not pasta.exists():
            return resultados

        for arquivo in pasta.rglob("*.md"):   # rglob entra nas subpastas de mês
            linhas = self.buscar_em_arquivo(arquivo, termo)
            if linhas:
                # Guarda o caminho relativo como chave (ex: "2025-05/2025-05-10.md")
                chave = str(arquivo.relative_to(pasta))
                resultados[chave] = linhas

        return resultados