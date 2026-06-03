# src/tools/weather.py
#
# Busca clima atual usando a API Open-Meteo (gratuita, sem cadastro, sem API key).
# Geocoding também gratuito via Open-Meteo.

import requests
from config.settings import CIDADE_CLIMA, PAIS_CLIMA


DESCRICOES_CLIMA = {
    0: "céu limpo", 1: "principalmente limpo", 2: "parcialmente nublado",
    3: "nublado", 45: "nevoeiro", 48: "nevoeiro com geada",
    51: "garoa leve", 53: "garoa moderada", 55: "garoa densa",
    61: "chuva leve", 63: "chuva moderada", 65: "chuva forte",
    71: "neve leve", 73: "neve moderada", 75: "neve forte",
    80: "pancadas de chuva leves", 81: "pancadas de chuva moderadas",
    82: "pancadas de chuva fortes", 95: "trovoada",
    96: "trovoada com granizo leve", 99: "trovoada com granizo forte",
}

def buscar_clima() -> str:
    """
        Busca o clima atual para a cidade configurada em settings.py.
        
        Returns:
            String formatada com as informações do clima, ou mensagem de erro.
    """
    try:
        # Etapa 1: Geocoding — descobre as coordenadas da cidade
        geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        geo_params = {"name": CIDADE_CLIMA, "count": 1, "language": "pt", "format": "json"}
        geo_resp = requests.get(geo_url, params=geo_params, timeout=5)
        geo_data = geo_resp.json()

        if not geo_data.get("results"):
            return f"Não consegui encontrar a cidade '{CIDADE_CLIMA}' para buscar o clima."

        local = geo_data["results"][0]
        lat, lon = local["latitude"], local["longitude"]
        nome_cidade = local.get("name", CIDADE_CLIMA)

        # Etapa 2: Clima atual
        clima_url = "https://api.open-meteo.com/v1/forecast"
        clima_params = {
            "latitude": lat,
            "longitude": lon,
            "current": [
                "temperature_2m", "apparent_temperature",
                "weathercode", "windspeed_10m", "relative_humidity_2m"
            ],
            "timezone": "auto",
        }
        clima_resp = requests.get(clima_url, params=clima_params, timeout=5)
        clima_data = clima_resp.json()

        current = clima_data["current"]
        temp = current["temperature_2m"]
        sensacao = current["apparent_temperature"]
        codigo = current["weathercode"]
        vento = current["windspeed_10m"]
        umidade = current["relative_humidity_2m"]
        descricao = DESCRICOES_CLIMA.get(codigo, "condição desconhecida")

        return (
            f"Clima em {nome_cidade}: {descricao}, {temp}°C "
            f"(sensação de {sensacao}°C). "
            f"Umidade: {umidade}%. Vento: {vento} km/h."
        )

    except requests.Timeout:
        return "Não consegui buscar o clima — timeout na requisição."
    except Exception as e:
        return f"Erro ao buscar clima: {str(e)}"
