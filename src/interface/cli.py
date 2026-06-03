# src/interface/cli.py
#
# Interface principal no terminal.
# Usa a biblioteca 'rich' para cores e formatação bonita.
# Esta é a versão BASE — será expandida na Etapa 9 para suportar voz.

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt
from rich import print as rprint

console = Console()

def exibir_boas_vindas(nome_assistente: str) -> None:
    """
        Exibe o cabeçalho ao iniciar.
    """
    
    console.print(Panel.fit(
        f"[bold cyan]{nome_assistente}[/bold cyan] - Seu assistente pessoal local\n"
        "[dim]Digite !sair para encerrar | !voz para ativar voz [dim]",
        border_style="cyan"
    )
)

def exibir_mensagem_usuario(texto: str, via_voz: bool = False) -> None:
    """
        Exibe a mensagem do usuário no chat.
    """
    
    prefixo = "[Voz] " if via_voz else ""
    console.print(f"[bold green]Você:[bold green] {prefixo}{texto}")

def exibir_resposta_inicio(nome_assistente: str) -> None:
    """
        Exibe o nome do assistente antes da resposta (para streaming).
    """
    
    console.print(f"[bold cyan]{nome_assistente}:[/bold cyan] ", end="")

def exibir_resposta_chunk(chunk: str) -> None:
    """
        Exibe um pedaço da resposta (streaming palavra por palavra).
    """
    
    console.print(chunk, end="", markup=False)

def exibir_resposta_fim() -> None:
    """
        Adiciona quebra de linha após o streaming terminar.
    """
    
    console.print()
    console.print()

def exibir_aviso(mensagem: str) -> None:
    """
        Exibe uma notificação amarela (lembretes, avisos do sistema).
    """
    
    console.print(f"[bold yellow]⚠ {mensagem}[/bold yellow]")

def exibir_erro(mensagem: str) -> None:
    """
        Exibe uma mensagem de erro em vermelho.
    """
    
    console.print(f"[bold red]✗ Erro: {mensagem}[/bold red]")

def exibir_status(mensagem: str) -> None:
    """
        Exibe uma mensagem de status cinza (informações do sistema).
    """
    
    console.print(f"[dim]◦ {mensagem}[/dim]")

def exibir_modo_voz_ativado() -> None:
    
    console.print("[bold magenta]🎙 Modo voz ativado. Pode falar![/bold magenta]")
    console.print("[dim]Digite !texto para voltar ao modo texto[/dim]")
    console.print()


def exibir_modo_voz_desativado() -> None:

    console.print("[bold cyan]⌨ Modo texto ativado.[/bold cyan]")
    console.print()

def obter_input_usuario() -> str:
    """
        Lê o input do usuário pelo teclado.
    """
    
    try:
        return console.input("[bold green]Você:[/bold green] ").strip()
    except (KeyboardInterrupt, EOFError):
        return "!sair"

def exibir_separador() -> None:
    """
        Linha divisória visual.
    """
    
    console.print("[dim]─" * 60 + "[/dim]")