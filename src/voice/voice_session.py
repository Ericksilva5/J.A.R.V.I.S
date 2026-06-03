# src/voice/voice_session.py
#
# Controla o estado do modo voz durante a sessão.
# Simples e deliberadamente minimalista.

class VoiceSession:
    """
        Guarda o estado atual do modo voz.
        Centraliza a lógica de ativação/desativação.
    """

    def __init__(self):
        self._ativo = False

    def ativar(self) -> None:
        self._ativo = True

    def desativar(self) -> None:
        self._ativo = False

    def esta_ativo(self) -> bool:
        return self._ativo

    def alternar(self) -> bool:
        """
            Alterna entre ativo/inativo. Retorna o novo estado.
        """
        
        self._ativo = not self._ativo
        return self._ativo