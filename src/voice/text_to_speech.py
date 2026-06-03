# src/voice/text_to_speech.py
#
# Converte texto em voz usando Piper TTS (100% local).
# A reprodução acontece em thread separada para não travar o chat.

import threading
import sounddevice as sd
import soundfile as sf
import tempfile
import os
from config.settings import PIPER_VOICE_PATH, PIPER_VOICE_CONFIG


class TextToSpeech:
    """
        Sintetiza fala a partir de texto usando Piper TTS.
        Roda em thread separada para não bloquear o streaming de texto.
    """

    def __init__(self):
        self._thread_atual: threading.Thread | None = None
        self._parar = threading.Event()
        self._model = None
        self._carregar_modelo()

    def _carregar_modelo(self) -> None:
        """
            Carrega o modelo Piper na inicialização.
        """
        
        try:
            from piper.voice import PiperVoice
            self._model = PiperVoice.load(PIPER_VOICE_PATH, config_path=PIPER_VOICE_CONFIG)
        except Exception as e:
            print(f"[Aviso] Piper TTS não pôde ser carregado: {e}")
            print("[Aviso] Modo voz (saída) desativado. Verifique se baixou o modelo.")
            self._model = None

    def falar(self, texto: str) -> None:
        """
            Fala o texto em uma thread separada.
            Para qualquer fala anterior antes de começar.
        """
        
        if self._model is None:
            return

        self.parar()  # Para qualquer fala em andamento

        self._parar.clear()
        self._thread_atual = threading.Thread(
            target=self._reproduzir,
            args=(texto,),
            daemon=True
        )
        self._thread_atual.start()

    def _reproduzir(self, texto: str) -> None:
        """
            Gera e reproduz o áudio (roda na thread separada).
        """
        
        try:
            # Gera áudio em arquivo temporário
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp_path = tmp.name

            with open(tmp_path, "wb") as f:
                self._model.synthesize(texto, f)

            # Reproduz o arquivo
            data, samplerate = sf.read(tmp_path)
            sd.play(data, samplerate)
            sd.wait()  # Aguarda terminar (ou ser interrompido)

        except Exception as e:
            print(f"\n[Aviso TTS] Erro na reprodução: {e}")
        finally:
            # Limpa o arquivo temporário
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def parar(self) -> None:
        """
            Para a reprodução atual imediatamente.
        """
        
        if self._thread_atual and self._thread_atual.is_alive():
            sd.stop()
            self._parar.set()
            self._thread_atual.join(timeout=1)

    def esta_falando(self) -> bool:
        """
            Retorna True se está reproduzindo áudio no momento.
        """
        
        return self._thread_atual is not None and self._thread_atual.is_alive()