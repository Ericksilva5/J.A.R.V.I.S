# src/tools/web_search.py
#
# Busca na internet via DuckDuckGo.
# Sem API key, sem cadastro, sem custo.

from ddgs import DDGS
from config.settings import WEB_SEARCH_MAX_RESULTADOS


def buscar_web(query: str) -> str:
    """
        Faz uma busca no DuckDuckGo e retorna os resultados formatados.

        Args:
            query: O que buscar

        Returns:
            String formatada com os resultados para injetar no prompt
    """
    
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(
                query,
                region="pt-br",
                max_results=WEB_SEARCH_MAX_RESULTADOS
            ))

        if not resultados:
            return f"Nenhum resultado encontrado para '{query}'."

        partes = [f"Resultados da busca por '{query}':\n"]
        for i, r in enumerate(resultados, 1):
            titulo = r.get("title", "Sem título")
            corpo = r.get("body", "").strip()
            partes.append(f"{i}. {titulo}\n   {corpo}\n")

        return "\n".join(partes)

    except Exception as e:
        return f"Erro na busca web: {str(e)}"


def extrair_query_da_mensagem(mensagem: str) -> str:
    """
        Extrai o termo de busca da mensagem do usuário.
        Remove frases comuns e detecta pedidos genéricos de notícias.
    """

    prefixos = [
        "pesquisa sobre ", "pesquisa a respeito de ",
        "me traz notícias sobre ", "me traz notícias de ",
        "me tras noticias sobre ", "me tras noticias de ",
        "busca sobre ", "procura sobre ",
        "o que está acontecendo com ", "o que tá rolando com ",
        "novidades sobre ", "novidades de ",
        "me fala sobre ", "me conta sobre ",
        "busca na internet sobre ", "pesquisa na internet ",
        "da uma olhada na internet sobre ",
        "procura na internet por ",
        "da uma olhada sobre ", "procura por ", "busca por ",
        "me tras oque ta rolando ",
        "me tras oque tá rolando ",
        "me tras o que ta rolando ",
        "me tras o que tá rolando ",
        "oque ta rolando ",
        "oque tá rolando ",
        "me tras as novidades ",
        "me tras novidades ",
        "me traz novidades ",
        "me traz as novidades ",
    ]

    msg = mensagem.lower().strip()

    # Tenta remover prefixo conhecido
    for prefixo in prefixos:
        if msg.startswith(prefixo):
            return mensagem[len(prefixo):].strip()

    # Detecta pedidos genéricos de notícias do mundo
    termos_noticias_globais = [
        "rolando pelo mundo", "rolando no mundo",
        "acontecendo no mundo", "acontecendo pelo mundo",
        "novidades do mundo", "noticias do mundo",
        "notícias do mundo", "rolando no mundo",
        "de novo no mundo", "novo no mundo",
    ]
    for termo in termos_noticias_globais:
        if termo in msg:
            return "principais notícias do mundo hoje"

    return mensagem