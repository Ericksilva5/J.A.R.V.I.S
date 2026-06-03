# main.py
# Ponto de entrada do J.A.R.V.I.S.
# Execute: python main.py

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config.settings import (
    OLLAMA_MODEL, OLLAMA_BASE_URL, NOME_ASSISTENTE,
    COMANDO_SAIR, COMANDO_ATIVAR_VOZ, COMANDO_DESATIVAR_VOZ
)
from src.ollama_client.client import OllamaClient
from src.agent.jarvis import Jarvis
from src.agent.intent_detector import IntentDetector, Intencao
from src.voice.voice_session import VoiceSession
from src.interface.cli import (
    exibir_boas_vindas, exibir_mensagem_usuario,
    exibir_resposta_inicio, exibir_resposta_chunk, exibir_resposta_fim,
    exibir_aviso, exibir_erro, exibir_status,
    exibir_modo_voz_ativado, exibir_modo_voz_desativado,
    obter_input_usuario
)


def inicializar_voz(voice_session: VoiceSession):
    """
        Inicializa os módulos de voz de forma lazy (só quando necessário).
    """
    
    from src.voice.text_to_speech import TextToSpeech
    from src.voice.speech_to_text import SpeechToText
    return SpeechToText(), TextToSpeech()


def main():
    # ── Inicialização ──────────────────────────────────────────────────────
    exibir_boas_vindas(NOME_ASSISTENTE)

    try:
        cliente_ollama = OllamaClient(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)
    except ConnectionError as e:
        exibir_erro(str(e))
        sys.exit(1)

    jarvis = Jarvis(ollama_client=cliente_ollama)
    voice_session = VoiceSession()
    intent_detector = IntentDetector()

    # Módulos de voz (carregados apenas quando o modo voz for ativado)
    stt = None  # Speech-to-text
    tts = None  # Text-to-speech

    # ── Verificar lembretes ao iniciar ────────────────────────────────────
    lembretes = jarvis.verificar_lembretes_iniciais()
    if lembretes:
        for lembrete in lembretes:
            exibir_aviso(f"Lembrete de hoje: {lembrete}")
        print()

    # ── Loop principal ─────────────────────────────────────────────────────
    while True:
        via_voz = False

        # ── Obter input (texto ou voz) ─────────────────────────────────────
        if voice_session.esta_ativo() and stt is not None:
            # Para qualquer fala em andamento antes de ouvir
            if tts and tts.esta_falando():
                tts.parar()

            exibir_status("Ouvindo...")
            texto_transcrito = stt.ouvir()

            if texto_transcrito is None:
                exibir_status("Não entendi. Tente novamente.")
                continue

            entrada = texto_transcrito
            via_voz = True
            exibir_mensagem_usuario(entrada, via_voz=True)
        else:
            entrada = obter_input_usuario()

        if not entrada:
            continue

        # ── Verificar comandos especiais ──────────────────────────────────
        intencao = intent_detector.detectar(entrada)
        é_cmd_voz, deve_ativar = intent_detector.é_comando_voz(intencao)

        if é_cmd_voz:
            if deve_ativar:
                if stt is None or tts is None:
                    exibir_status("Carregando módulos de voz...")
                    stt, tts = inicializar_voz(voice_session)
                voice_session.ativar()
                exibir_modo_voz_ativado()
            else:
                voice_session.desativar()
                if tts:
                    tts.parar()
                exibir_modo_voz_desativado()
            continue

        if entrada.lower() == COMANDO_SAIR:
            if tts:
                tts.parar()
            jarvis.encerrar_sessao()   # salva links [[]] do dia no vault
            print(f"\nEncerrando {NOME_ASSISTENTE}. Até logo.")
            break

        # ── Processar mensagem com o agente ───────────────────────────────
        exibir_resposta_inicio(NOME_ASSISTENTE)
        resposta_completa = ""

        try:
            for chunk in jarvis.processar(entrada, via_voz=via_voz):
                exibir_resposta_chunk(chunk)
                resposta_completa += chunk
        except Exception as e:
            exibir_erro(f"Erro ao processar: {e}")
            continue

        exibir_resposta_fim()

        # ── Falar a resposta se modo voz ativo ───────────────────────────
        if voice_session.esta_ativo() and tts is not None:
            tts.falar(resposta_completa)


if __name__ == "__main__":
    main()