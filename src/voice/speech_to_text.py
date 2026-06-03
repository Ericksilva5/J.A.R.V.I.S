# src/voice/speech_to_text.py
#
# Capta áudio do microfone e transcreve usando Faster-Whisper.
# Usa detecção de silêncio (webrtcvad) para saber quando parar de gravar.

import numpy as np
import sounddevice as sd
import webrtcvad
from faster_whisper import WhisperModel
from config.settings import (
    WHISPER_MODEL, WHISPER_IDIOMA, WHISPER_DEVICE,
    WHISPER_COMPUTE_TYPE, AUDIO_SAMPLE_RATE,
    AUDIO_INPUT_DEVICE, SILENCIO_TIMEOUT
)


class SpeechToText:
    """
        Captura áudio do microfone e transcreve em texto.
        
        Funcionamento:
        1. Fica gravando em chunks de 30ms
        2. Usa VAD (Voice Activity Detection) para detectar fala vs silêncio
        3. Quando detecta silêncio prolongado, para de gravar
        4. Envia o áudio para o Whisper transcrever
    """

    def __init__(self):
        self.vad = webrtcvad.Vad(2)  # Agressividade 2/3 (equilíbrio)
        self.model = None
        self._carregar_modelo()

    def _carregar_modelo(self) -> None:
        """
            Carrega o modelo Whisper. Pode demorar na primeira vez.
        """
        
        print("Carregando modelo de reconhecimento de voz...")
        try:
            self.model = WhisperModel(
                WHISPER_MODEL,
                device=WHISPER_DEVICE,
                compute_type=WHISPER_COMPUTE_TYPE,
                download_root="models/whisper"
            )
            print("Modelo de voz pronto.")
        except Exception as e:
            print(f"[Aviso] Faster-Whisper não pôde ser carregado: {e}")
            print("[Aviso] Modo voz (entrada) desativado.")
            self.model = None

    def ouvir(self) -> str | None:
        """
            Grava áudio do microfone até detectar silêncio prolongado.
            
            Returns:
                Texto transcrito, ou None se não conseguiu transcrever
        """
        
        if self.model is None:
            return None

        print("[Ouvindo... fale agora]")

        CHUNK_DURACAO_MS = 30  # WebRTC VAD suporta 10, 20 ou 30ms
        CHUNK_SAMPLES = int(AUDIO_SAMPLE_RATE * CHUNK_DURACAO_MS / 1000)
        MAX_SILENCIO_CHUNKS = int(SILENCIO_TIMEOUT * 1000 / CHUNK_DURACAO_MS)

        chunks_audio = []
        chunks_silencio = 0
        gravando_fala = False

        try:
            with sd.InputStream(
                samplerate=AUDIO_SAMPLE_RATE,
                channels=1,
                dtype="int16",
                device=AUDIO_INPUT_DEVICE,
                blocksize=CHUNK_SAMPLES
            ) as stream:
                while True:
                    chunk, _ = stream.read(CHUNK_SAMPLES)
                    chunk_bytes = chunk.tobytes()

                    # Verifica se há fala neste chunk
                    tem_fala = self.vad.is_speech(chunk_bytes, AUDIO_SAMPLE_RATE)

                    if tem_fala:
                        gravando_fala = True
                        chunks_silencio = 0
                        chunks_audio.append(chunk)
                    elif gravando_fala:
                        chunks_audio.append(chunk)
                        chunks_silencio += 1

                        if chunks_silencio >= MAX_SILENCIO_CHUNKS:
                            break  # Silêncio suficiente → para de gravar

        except KeyboardInterrupt:
            return None

        if not chunks_audio:
            return None

        # Converte para float32 para o Whisper
        audio_np = np.concatenate(chunks_audio).astype(np.float32) / 32768.0

        # Transcreve
        return self._transcrever(audio_np)

    def _transcrever(self, audio: np.ndarray) -> str | None:
        """
            Envia o áudio ao Whisper e retorna o texto.
        """
        
        try:
            segmentos, _ = self.model.transcribe(
                audio,
                language=WHISPER_IDIOMA,
                beam_size=5,
                vad_filter=True,  # Filtro adicional de VAD do Whisper
            )

            texto = " ".join(s.text.strip() for s in segmentos)
            return texto.strip() if texto.strip() else None

        except Exception as e:
            print(f"[Erro na transcrição] {e}")
            return None