import os
import time
import base64
from io import StringIO
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import requests

SPORTMONKS_TOKEN = os.getenv("SPORTMONKS_TOKEN", "").strip()
APIFOOTBALL_KEY = os.getenv("APIFOOTBALL_KEY", "").strip()
APIFOOTBALL_ATIVA = os.getenv(
    "APIFOOTBALL_ATIVA", "0"
).strip().lower() in {"1", "true", "sim", "yes", "on"}
FOOTBALL_DATA_TOKEN = os.getenv("FOOTBALL_DATA_TOKEN", "").strip()
APIFOOTBALL_INTERVALO_SEGUNDOS = int(
    os.getenv("APIFOOTBALL_INTERVALO_SEGUNDOS", "300")
)
APIFOOTBALL_CONFIRMACAO_SEGUNDOS = int(
    os.getenv("APIFOOTBALL_CONFIRMACAO_SEGUNDOS", "300")
)
APIFOOTBALL_RESERVA_DIA = int(
    os.getenv("APIFOOTBALL_RESERVA_DIA", "500")
)
APIFOOTBALL_ESCUDO_ECONOMIA = int(
    os.getenv("APIFOOTBALL_ESCUDO_ECONOMIA", "2000")
)
APIFOOTBALL_ESCUDO_CRITICO = int(
    os.getenv("APIFOOTBALL_ESCUDO_CRITICO", "1000")
)
APIFOOTBALL_INTERVALO_ECONOMIA = int(
    os.getenv("APIFOOTBALL_INTERVALO_ECONOMIA", "600")
)
APIFOOTBALL_INTERVALO_CRITICO = int(
    os.getenv("APIFOOTBALL_INTERVALO_CRITICO", "900")
)
APIFOOTBALL_INTERVALO_RESERVA = int(
    os.getenv("APIFOOTBALL_INTERVALO_RESERVA", "1800")
)
APIFOOTBALL_MAX_JOGOS = int(
    os.getenv("APIFOOTBALL_MAX_JOGOS", "20")
)
APIFOOTBALL_PAUSA_BLOQUEIO_SEGUNDOS = int(
    os.getenv("APIFOOTBALL_PAUSA_BLOQUEIO_SEGUNDOS", "21600")
)
APIFOOTBALL_PAUSADA_ATE = 0.0
APIFOOTBALL_LIGAS = {
    item.strip()
    for item in os.getenv("APIFOOTBALL_LIGAS", "").split(",")
    if item.strip()
}
APIFOOTBALL_PATH = os.getenv(
    "APIFOOTBALL_PATH",
    "data/monitoramento_apifootball.csv"
).strip()
APIFOOTBALL_VALIDACAO_PATH = os.getenv(
    "APIFOOTBALL_VALIDACAO_PATH",
    "data/validacao_apifootball.csv"
).strip()
# Identificação imutável das regras usadas nesta etapa da validação e das odds V4.
# Ao alterar qualquer critério no futuro, crie novos nomes de versão.
VERSAO_EXPERIMENTO = "EXP-2026-09-21-01"
VERSAO_FILTRO_V1 = "V1-ESCUDO-DNA60"
VERSAO_FILTRO_V2 = "V2-FINALIZACOES4"
VERSAO_FILTRO_V3 = "V3-MIN60-IND80-OU-ESC2"
VERSAO_FILTRO_V4 = "V4-PROXIMO-GOL-FINALIZACAO-SEGURA-05"
VERSAO_FILTRO_V41 = "V4.1-UM-SINAL-POR-JOGO-LIMITE75-01"
VERSAO_FILTRO_V42 = "V4.2-SILENCIOSO-MIN60-IND70-NAO-PERDENDO-01"
VERSAO_FILTRO_V43 = "V4.3-SILENCIOSO-MIN60-IND70-VENCENDO-01"
VERSAO_FILTRO_V44 = "V4.4-SILENCIOSO-MIN60-IND70-VENCENDO-ODD2-01"
V41_PILOTO_TELEGRAM_ATIVO = os.getenv(
    "V41_PILOTO_TELEGRAM_ATIVO", "0"
).strip().lower() in {"1", "true", "sim", "yes", "on"}
V44_TELEGRAM_EXPERIMENTAL_ATIVO = os.getenv(
    "V44_TELEGRAM_EXPERIMENTAL_ATIVO", "0"
).strip().lower() in {"1", "true", "sim", "yes", "on"}
V44_ODD_MIN_TELEGRAM = 1.31
V44_ODD_MAX_TELEGRAM = 2.00
PRE_GOL_EXPERIMENTAL_ATIVO = os.getenv(
    "PRE_GOL_EXPERIMENTAL_ATIVO", "0"
).strip().lower() in {"1", "true", "sim", "yes", "on"}
PRE_GOL_TELEGRAM_ATIVO = os.getenv(
    "PRE_GOL_TELEGRAM_ATIVO", "0"
).strip().lower() in {"1", "true", "sim", "yes", "on"}
PRE_GOL_VALIDACAO_PATH = os.getenv(
    "PRE_GOL_VALIDACAO_PATH", "data/validacao_pregol.csv"
).strip()
VERSAO_FILTRO_PRE_GOL = "PRE-GOL-01-0X0-MIN15-60-IND70-DNA60"
PRE_GOL_V2_ATIVO = os.getenv(
    "PRE_GOL_V2_ATIVO", "1"
).strip().lower() in {"1", "true", "sim", "yes", "on"}
PRE_GOL_V2_TELEGRAM_ATIVO = os.getenv(
    "PRE_GOL_V2_TELEGRAM_ATIVO", "0"
).strip().lower() in {"1", "true", "sim", "yes", "on"}
PRE_GOL_V2_ODD_MIN = float(os.getenv("PRE_GOL_V2_ODD_MIN", "1.60"))
PRE_GOL_V2_FALHAS_ODDS_LIMITE = int(os.getenv(
    "PRE_GOL_V2_FALHAS_ODDS_LIMITE", "5"
))
PRE_GOL_V2_VALIDACAO_PATH = os.getenv(
    "PRE_GOL_V2_VALIDACAO_PATH", "data/validacao_pregol_v2.csv"
).strip()
PRE_GOL_V2_FUNIL_PATH = os.getenv(
    "PRE_GOL_V2_FUNIL_PATH", "data/funil_pregol_v2.csv"
).strip()
VERSAO_FILTRO_PRE_GOL_V2 = "PRE-GOL-V2-PRIMEIRO-TIME-ODD160-PERSISTENTE-01"
RELATORIO_DIARIO_ATIVO = os.getenv("RELATORIO_DIARIO_ATIVO", "1").strip() == "1"
RELATORIO_DIARIO_HORA = int(os.getenv("RELATORIO_DIARIO_HORA", "20"))
RELATORIO_DIARIO_MINUTO = int(os.getenv("RELATORIO_DIARIO_MINUTO", "0"))
RELATORIO_DIARIO_FUSO = os.getenv(
    "RELATORIO_DIARIO_FUSO", "America/Manaus"
).strip()
RELATORIO_DIARIO_PATH = os.getenv(
    "RELATORIO_DIARIO_PATH", "data/status_relatorio_diario.csv"
).strip()
SENTINELA_ATIVA = os.getenv("SENTINELA_ATIVA", "1").strip() == "1"
SENTINELA_FALHAS_LIMITE = int(os.getenv("SENTINELA_FALHAS_LIMITE", "3"))
SENTINELA_COTA_AVISO = int(os.getenv("SENTINELA_COTA_AVISO", "20"))
SENTINELA_INATIVIDADE_SEGUNDOS = int(
    os.getenv("SENTINELA_INATIVIDADE_SEGUNDOS", "10800")
)

ESTADO_SENTINELA = {
    "api_football_falhas": 0,
    "api_football_alertado": False,
    "sportmonks_falhas": 0,
    "sportmonks_alertado": False,
    "github_falhas": 0,
    "github_alertado": False,
    "ultima_api_sucesso": time.time(),
    "inatividade_alertada": False,
    "cota_alertada_data": "",
    "escudo_cota_data": "",
    "escudo_cota_nivel": "NORMAL",
    "pre_gol_v2_falhas_odds": 0,
    "pre_gol_v2_odds_alertado": False,
    "pre_gol_v2_pendencias_alertado": False,
}

# Posição da fila rotativa usada para concluir registros do mercado de
# próximo gol. Sem essa rotação, um fixture que não devolve dados pode ficar
# permanentemente entre os cinco primeiros e impedir a revisão dos demais.
V4_FINALIZACAO_CURSOR = 0
PRE_GOL_V2_FINALIZACAO_CURSOR = 0
CACHE_FUNIL_PRE_GOL_V2 = None
# Registra se cada leitura do GitHub foi realmente concluída. Um DataFrame vazio
# pode significar "arquivo sem registros" ou "falha de autenticação/rede"; o
# relatório diário precisa distinguir essas situações para não publicar zeros
# falsos.
GITHUB_LEITURA_STATUS = {}
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GITHUB_REPO = os.getenv("GITHUB_REPO", "ehvvlc-stack/smart-sport-analyzer").strip()
GITHUB_BRANCH = os.getenv("GITHUB_BRANCH", "main").strip()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
GITHUB_MONITORAMENTO_PATH = os.getenv(
    "GITHUB_MONITORAMENTO_PATH",
    "data/monitoramento_oportunidades.csv"
).strip()
ARQUIVO_VALIDACAO = "data/validacao_alertas.csv"

COLUNAS_VALIDACAO = [
    "id_alerta",
    "data_hora_alerta",
    "fixture_id",
    "jogo",
    "minuto_alerta",
    "placar_alerta",
    "time_destaque",
    "indice_alerta",
    "momento_10_min",
    "qualidade_score",
    "qualidade_nivel",
    "gol_ate_5_min",
    "gol_ate_10_min",
    "time_gol",
    "minuto_gol",
    "minutos_apos_alerta",
    "resultado_gol",
    "gol_time_destaque_5_min",
    "gol_time_destaque_10_min",
    "escanteio_ate_5_min",
    "escanteio_ate_10_min",
    "escanteio_time_destaque_5_min",
    "escanteio_time_destaque_10_min",
    "primeiro_escanteio_time",
    "primeiro_escanteio_minuto",
    "minutos_ate_escanteio",
    "mercado_simulado",
    "odd_simulada",
    "stake_simulada",
    "resultado_financeiro",
    "lucro_prejuizo",
    "status",
]
INTERVALO_SEGUNDOS = int(os.getenv("INTERVALO_SEGUNDOS", "300"))
BASE_URL = "https://api.sportmonks.com/v3/football"

LIGAS = {
    271: "Superliga",
    501: "Premiership",
    513: "Premiership Play-Offs",
    1659: "Superliga Play-offs",
}

COLUNAS_MONITORAMENTO = [
    "id_snapshot", "data_hora", "fixture_id", "jogo", "minuto",
    "bucket_5min", "placar", "nivel", "time_destaque",
    "indice_destaque", "diferenca", "momento_destaque",
    "posse_destaque", "vantagem_corners", "status_monitoramento",
    "data_hora_finalizacao", "placar_final", "placar_final_origem",
    "qualidade_dados", "cobertura_dados", "campos_faltantes",
    "eventos_disponiveis",
]

def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def enviar_alerta_telegram(mensagem):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log("Telegram não configurado; alerta não enviado")
        return False

    try:
        resposta = requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            data={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": mensagem,
            },
            timeout=20,
        )
        if resposta.status_code != 200:
            log(f"Falha Telegram: {resposta.status_code}")
            return False
        log("Alerta Telegram enviado")
        return True
    except requests.RequestException as exc:
        log(f"Erro Telegram: {exc}")
        return False


def sentinela_registrar(componente, sucesso, detalhe=""):
    if not SENTINELA_ATIVA:
        return
    chave = componente.lower().replace("-", "_").replace(" ", "_")
    chave_falhas = f"{chave}_falhas"
    chave_alertado = f"{chave}_alertado"
    if chave_falhas not in ESTADO_SENTINELA:
        return

    if sucesso:
        estava_alertado = ESTADO_SENTINELA[chave_alertado]
        ESTADO_SENTINELA[chave_falhas] = 0
        ESTADO_SENTINELA[chave_alertado] = False
        if componente == "api_football":
            ESTADO_SENTINELA["ultima_api_sucesso"] = time.time()
            if ESTADO_SENTINELA["inatividade_alertada"]:
                estava_alertado = True
                ESTADO_SENTINELA["inatividade_alertada"] = False
        if estava_alertado:
            enviar_alerta_telegram(
                "✅ SENTINELA — SERVIÇO RECUPERADO\n\n"
                f"🔧 Componente: {componente}\n"
                f"📡 Situação: voltou a funcionar normalmente.\n"
                f"📝 {detalhe or 'Nova operação concluída com sucesso.'}"
            )
        return

    ESTADO_SENTINELA[chave_falhas] += 1
    falhas = ESTADO_SENTINELA[chave_falhas]
    log(f"Sentinela: {componente} com {falhas} falha(s) consecutiva(s)")
    if falhas < max(1, SENTINELA_FALHAS_LIMITE):
        return
    if ESTADO_SENTINELA[chave_alertado]:
        return
    enviado = enviar_alerta_telegram(
        "🚨 SENTINELA — ATENÇÃO NECESSÁRIA\n\n"
        f"🔧 Componente: {componente}\n"
        f"❌ Falhas consecutivas: {falhas}\n"
        f"📝 {detalhe or 'A operação não foi concluída.'}\n\n"
        "O worker continua ativo e tentará novamente automaticamente."
    )
    if enviado:
        ESTADO_SENTINELA[chave_alertado] = True


def sentinela_verificar_cota(restante):
    if not SENTINELA_ATIVA or restante is None:
        return
    try:
        restante = int(restante)
    except (TypeError, ValueError):
        return
    if restante < 0:
        return
    hoje = datetime.now(timezone.utc).date().isoformat()
    if restante > SENTINELA_COTA_AVISO:
        return
    if ESTADO_SENTINELA["cota_alertada_data"] == hoje:
        return
    if enviar_alerta_telegram(
        "⚠️ SENTINELA — COTA API-FOOTBALL\n\n"
        f"🔋 Restam {restante} requisições hoje.\n"
        f"🛡 Reserva protegida: {APIFOOTBALL_RESERVA_DIA}.\n"
        "O sistema reduzirá a coleta antes de consumir a reserva."
    ):
        ESTADO_SENTINELA["cota_alertada_data"] = hoje


def perfil_escudo_cota(restante):
    """Define ritmo e volume sem alterar os critérios esportivos do V4.1."""
    try:
        restante = int(restante)
    except (TypeError, ValueError):
        return "NORMAL", APIFOOTBALL_MAX_JOGOS, APIFOOTBALL_INTERVALO_SEGUNDOS

    if restante < 0:
        return "NORMAL", APIFOOTBALL_MAX_JOGOS, APIFOOTBALL_INTERVALO_SEGUNDOS
    if restante <= APIFOOTBALL_RESERVA_DIA:
        return "RESERVA", 0, APIFOOTBALL_INTERVALO_RESERVA
    if restante <= APIFOOTBALL_ESCUDO_CRITICO:
        return (
            "CRÍTICO",
            min(APIFOOTBALL_MAX_JOGOS, 5),
            APIFOOTBALL_INTERVALO_CRITICO,
        )
    if restante <= APIFOOTBALL_ESCUDO_ECONOMIA:
        return (
            "ECONOMIA",
            min(APIFOOTBALL_MAX_JOGOS, 10),
            APIFOOTBALL_INTERVALO_ECONOMIA,
        )
    return "NORMAL", APIFOOTBALL_MAX_JOGOS, APIFOOTBALL_INTERVALO_SEGUNDOS


def avisar_escudo_cota(nivel, restante, limite_jogos, intervalo):
    """Envia no máximo um aviso por mudança de nível em cada dia UTC."""
    if nivel == "NORMAL":
        return
    hoje = datetime.now(timezone.utc).date().isoformat()
    if ESTADO_SENTINELA["escudo_cota_data"] != hoje:
        ESTADO_SENTINELA["escudo_cota_data"] = hoje
        ESTADO_SENTINELA["escudo_cota_nivel"] = "NORMAL"
    if ESTADO_SENTINELA["escudo_cota_nivel"] == nivel:
        return
    if enviar_alerta_telegram(
        "🛡 ESCUDO DE CONSUMO — API-FOOTBALL\n\n"
        f"Nível: {nivel}\n"
        f"Cota restante: {restante}\n"
        f"Máximo de jogos por rodada: {limite_jogos}\n"
        f"Próximo intervalo mínimo: {intervalo // 60} minuto(s)\n\n"
        "A estratégia V4.1 não foi alterada; apenas o ritmo da coleta foi protegido."
    ):
        ESTADO_SENTINELA["escudo_cota_nivel"] = nivel


def sentinela_verificar_inatividade():
    if not SENTINELA_ATIVA or ESTADO_SENTINELA["inatividade_alertada"]:
        return
    segundos = time.time() - ESTADO_SENTINELA["ultima_api_sucesso"]
    if segundos < SENTINELA_INATIVIDADE_SEGUNDOS:
        return
    if enviar_alerta_telegram(
        "🚨 SENTINELA — COLETA SEM RESPOSTA\n\n"
        f"⏱ A API-Football está há aproximadamente {segundos / 3600:.1f} hora(s) "
        "sem uma resposta bem-sucedida.\n"
        "O worker continuará tentando automaticamente."
    ):
        ESTADO_SENTINELA["inatividade_alertada"] = True

def requisicao(url, params):
    try:
        r = requests.get(url, params=params, timeout=25)
        if r.status_code != 200:
            return None, r.status_code
        return r.json(), 200
    except requests.RequestException:
        return None, -1

def buscar_fixture(fixture_id):
    dados, status = requisicao(
        f"{BASE_URL}/fixtures/{fixture_id}",
        {
            "api_token": SPORTMONKS_TOKEN,
            "include": "participants;scores;statistics.type;state;events.type",
        },
    )
    if status != 200:
        return None
    return dados.get("data", {})
def buscar_jogos_football_data():
    if not FOOTBALL_DATA_TOKEN:
        log("football-data.org: token ausente")
        return [], 0

    hoje = datetime.now(timezone.utc).date()
    fim = (pd.Timestamp(hoje) + pd.Timedelta(days=14)).date()

    url = "https://api.football-data.org/v4/competitions/BSA/matches"

    headers = {
        "X-Auth-Token": FOOTBALL_DATA_TOKEN
    }

    params = {
        "dateFrom": hoje.isoformat(),
        "dateTo": fim.isoformat(),
    }

    try:
        r = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=25,
        )

        if r.status_code != 200:
            log(
                f"football-data.org: status {r.status_code} "
                f"{r.text[:300]}"
            )
            return [], r.status_code

        dados = r.json()
        jogos = dados.get("matches", []) or []

        log(
            f"football-data.org: {len(jogos)} jogos "
            f"nos próximos 14 dias"
        )

        return jogos, 200

    except requests.RequestException as exc:
        log(f"football-data.org erro de rede: {exc}")
        return [], -1
def buscar_jogos_live():
    dados, status = requisicao(
        f"{BASE_URL}/livescores/inplay",
        {
            "api_token": SPORTMONKS_TOKEN,
            "include": "participants;scores;statistics.type;state;events.type",
        },
    )

    if status != 200:
        return [], status

    todos_live = dados.get("data", []) or []

    lives = [
        jogo for jogo in todos_live
        if jogo.get("league_id") in LIGAS
    ]

    log(
        f"SportMonks inplay: {len(todos_live)} recebidos • "
        f"{len(lives)} nas ligas monitoradas"
    )

    return lives, 200


def apifootball_headers():
    return {
        "x-apisports-key": APIFOOTBALL_KEY
    }


def apifootball_get(endpoint, params=None):
    global APIFOOTBALL_PAUSADA_ATE

    if not APIFOOTBALL_ATIVA or not APIFOOTBALL_KEY:
        return None, 0

    if time.time() < APIFOOTBALL_PAUSADA_ATE:
        return None, -1

    url = (
        "https://v3.football.api-sports.io/"
        + endpoint.lstrip("/")
    )

    try:
        r = requests.get(
            url,
            headers=apifootball_headers(),
            params=params or {},
            timeout=25
        )

        restante = r.headers.get(
            "x-ratelimit-requests-remaining"
        )

        try:
            restante = int(restante)
        except Exception:
            restante = -1

        if r.status_code != 200:
            log(
                f"API-Football status {r.status_code}: {r.text[:500]}"
            )
            if r.status_code in {401, 403}:
                APIFOOTBALL_PAUSADA_ATE = (
                    time.time() + APIFOOTBALL_PAUSA_BLOQUEIO_SEGUNDOS
                )
                enviar_alerta_telegram(
                    "🛑 API-Football pausada automaticamente\n\n"
                    f"A API respondeu com status {r.status_code}. "
                    "O worker continuará usando as outras fontes e não fará "
                    "novas chamadas à API-Football durante a pausa de segurança."
                )
            elif r.status_code == 429:
                APIFOOTBALL_PAUSADA_ATE = time.time() + 3600
            return None, restante

        return r.json(), restante

    except requests.RequestException as exc:
        log(
            f"API-Football erro de rede: {exc}"
        )
        return None, -1


def diagnosticar_mercados_odds_ao_vivo():
    """Localiza uma vez os IDs de mercados ao vivo relacionados a gols."""
    if not APIFOOTBALL_ATIVA or not APIFOOTBALL_KEY:
        return

    dados, restante = apifootball_get("odds/live/bets")
    if not isinstance(dados, dict):
        log("Odds ao vivo: diagnóstico indisponível nesta inicialização")
        return

    resposta = dados.get("response", []) or []
    mercados = []
    for item in resposta:
        if not isinstance(item, dict):
            continue
        mercado_id = item.get("id", "")
        nome = str(item.get("name", "") or "").strip()
        if nome:
            mercados.append((mercado_id, nome))

    palavras = (
        "which team will score the",
        "next goal",
        "next team to score",
        "last team to score",
        "no goal",
    )
    candidatos = [
        (mercado_id, nome)
        for mercado_id, nome in mercados
        if any(palavra in nome.lower() for palavra in palavras)
    ]

    log(
        f"Odds ao vivo: {len(mercados)} mercados recebidos; "
        f"{len(candidatos)} candidato(s) de gol; quota {restante}"
    )
    if candidatos:
        linhas = [
            f"• ID {mercado_id}: {nome}"
            for mercado_id, nome in candidatos
        ]
        for linha in linhas:
            log("Odds ao vivo candidato " + linha)
        for numero_parte, inicio in enumerate(range(0, len(linhas), 25), 1):
            parte = linhas[inicio:inicio + 25]
            enviar_alerta_telegram(
                "🔎 DIAGNÓSTICO REFINADO DE ODDS AO VIVO "
                f"— PARTE {numero_parte}\n\n"
                "Mercados de ordem do próximo gol:\n"
                + "\n".join(parte)
                + "\n\nNenhuma aposta foi realizada. Envie todas as "
                "partes ao Chat."
            )
    else:
        amostra = [
            f"• ID {mercado_id}: {nome}"
            for mercado_id, nome in mercados[:20]
        ]
        enviar_alerta_telegram(
            "🔎 DIAGNÓSTICO DE ODDS AO VIVO\n\n"
            "Nenhum mercado de próximo gol foi localizado pelo nome. "
            "Primeiros mercados recebidos:\n"
            + ("\n".join(amostra) if amostra else "Nenhum mercado retornado.")
            + "\n\nEnvie esta mensagem ao Chat."
        )


def diagnosticar_amostra_odds_reais():
    """Obtém uma amostra real dos mercados de ordem do gol em jogos ao vivo."""
    if not APIFOOTBALL_ATIVA or not APIFOOTBALL_KEY:
        return

    dados, restante = apifootball_get("odds/live")
    if not isinstance(dados, dict):
        log("Amostra de odds reais: consulta indisponível")
        return

    ids_alvo = {73, 84, 85, 92, 109, 112, 127, 132, 139}
    encontrados = []

    def caminhar(objeto, contexto=None):
        contexto = dict(contexto or {})
        if isinstance(objeto, dict):
            fixture = objeto.get("fixture")
            if isinstance(fixture, dict) and fixture.get("id") is not None:
                contexto["fixture_id"] = fixture.get("id")
            elif objeto.get("fixture_id") is not None:
                contexto["fixture_id"] = objeto.get("fixture_id")

            teams = objeto.get("teams")
            if isinstance(teams, dict):
                home = teams.get("home", {}) or {}
                away = teams.get("away", {}) or {}
                if isinstance(home, dict):
                    contexto["home"] = home.get("name", "")
                if isinstance(away, dict):
                    contexto["away"] = away.get("name", "")

            try:
                mercado_id = int(objeto.get("id"))
            except Exception:
                mercado_id = None
            nome = str(objeto.get("name", "") or "")
            valores = objeto.get("values")
            if (
                mercado_id in ids_alvo
                and "which team will score" in nome.lower()
                and isinstance(valores, list)
            ):
                encontrados.append({
                    "fixture_id": contexto.get("fixture_id", ""),
                    "home": contexto.get("home", ""),
                    "away": contexto.get("away", ""),
                    "id": mercado_id,
                    "name": nome,
                    "values": valores,
                })
            for valor in objeto.values():
                caminhar(valor, contexto)
        elif isinstance(objeto, list):
            for item in objeto:
                caminhar(item, contexto)

    caminhar(dados.get("response", []) or [])
    log(
        f"Amostra de odds reais: {len(encontrados)} mercado(s) encontrado(s); "
        f"quota {restante}"
    )

    if not encontrados:
        enviar_alerta_telegram(
            "📡 AMOSTRA REAL DE ODDS AO VIVO\n\n"
            "A API não encontrou agora uma partida ao vivo oferecendo os "
            "mercados testados. A coleta normal continua funcionando. "
            "Repetiremos o teste durante uma janela com mais jogos."
        )
        return

    linhas = []
    for mercado in encontrados[:20]:
        jogo = " x ".join(
            parte for parte in [mercado["home"], mercado["away"]] if parte
        ) or f"fixture {mercado['fixture_id']}"
        opcoes = []
        for valor in mercado["values"]:
            if not isinstance(valor, dict):
                continue
            nome_opcao = valor.get("value", valor.get("name", "?"))
            odd = valor.get("odd", valor.get("price", "?"))
            suspensa = valor.get("suspended", "")
            opcoes.append(f"{nome_opcao}={odd} suspensa={suspensa}")
        linhas.append(
            f"• {jogo} | ID {mercado['id']} | {mercado['name']} | "
            + "; ".join(opcoes)
        )

    for numero_parte, inicio in enumerate(range(0, len(linhas), 8), 1):
        enviar_alerta_telegram(
            "📡 AMOSTRA REAL DE ODDS AO VIVO "
            f"— PARTE {numero_parte}\n\n"
            + "\n".join(linhas[inicio:inicio + 8])
            + "\n\nNenhuma aposta foi realizada. Envie todas as partes ao Chat."
        )


def ler_csv_github_generico(caminho, colunas):
    url = (
        f"https://api.github.com/repos/"
        f"{GITHUB_REPO}/contents/{caminho}"
    )

    try:
        r = requests.get(
            url,
            headers=gh_headers(),
            params={"ref": GITHUB_BRANCH},
            timeout=20
        )

        if r.status_code == 404:
            GITHUB_LEITURA_STATUS[caminho] = {
                "ok": False,
                "detalhe": "arquivo não encontrado (404)",
            }
            return pd.DataFrame(
                columns=colunas
            )

        if r.status_code != 200:
            GITHUB_LEITURA_STATUS[caminho] = {
                "ok": False,
                "detalhe": f"HTTP {r.status_code}",
            }
            log(
                f"Falha ao ler {caminho}: "
                f"{r.status_code}"
            )
            return pd.DataFrame(
                columns=colunas
            )

        texto = base64.b64decode(
            r.json().get("content", "")
        ).decode(
            "utf-8-sig"
        )

        df = pd.read_csv(
    StringIO(texto),
    dtype=object
)
        GITHUB_LEITURA_STATUS[caminho] = {
            "ok": True,
            "detalhe": "leitura concluída",
        }

    except Exception as exc:
        GITHUB_LEITURA_STATUS[caminho] = {
            "ok": False,
            "detalhe": str(exc),
        }
        log(
            f"Erro ao ler {caminho}: {exc}"
        )
        return pd.DataFrame(
            columns=colunas
        )

    for coluna in colunas:
        if coluna not in df.columns:
            df[coluna] = ""

    return df[colunas].astype("object")


def salvar_csv_github_generico(
    caminho,
    df,
    mensagem
):
    url = (
        f"https://api.github.com/repos/"
        f"{GITHUB_REPO}/contents/{caminho}"
    )

    sha = None
    conteudo_novo = df.to_csv(
        index=False
    ).encode("utf-8")

    try:
        atual = requests.get(
            url,
            headers=gh_headers(),
            params={"ref": GITHUB_BRANCH},
            timeout=20
        )

        if atual.status_code == 200:
            dados_atuais = atual.json()
            sha = dados_atuais.get("sha")

            conteudo_atual = base64.b64decode(
                dados_atuais.get("content", "")
            )

            if conteudo_atual == conteudo_novo:
                log(
                    f"Sem alterações em {caminho}; "
                    "commit ignorado"
                )
                return True

        payload = {
            "message": mensagem,
            "content": base64.b64encode(
                conteudo_novo
            ).decode("ascii"),
            "branch": GITHUB_BRANCH,
        }

        if sha:
            payload["sha"] = sha

        r = requests.put(
            url,
            headers=gh_headers(),
            json=payload,
            timeout=25
        )

        if r.status_code not in (
            200,
            201
        ):
            log(
                f"Falha ao salvar {caminho}: "
                f"{r.status_code}"
            )
            return False

        return True

    except Exception as exc:
        log(
            f"Erro ao salvar {caminho}: {exc}"
        )
        return False
def salvar_agenda_football_data(jogos):
    linhas = []

    for partida in jogos:
        linhas.append({
            "fixture_id": partida.get("id"),
            "data_hora": partida.get("utcDate"),
            "status": partida.get("status"),
            "casa_id": (partida.get("homeTeam") or {}).get("id"),
            "casa": (partida.get("homeTeam") or {}).get("name"),
            "fora_id": (partida.get("awayTeam") or {}).get("id"),
            "fora": (partida.get("awayTeam") or {}).get("name"),
            "competicao": (partida.get("competition") or {}).get("name"),
            "rodada": partida.get("matchday"),
        })

    df_agenda = pd.DataFrame(linhas)

    return salvar_csv_github_generico(
        "data/agenda_football_data.csv",
        df_agenda,
        "Atualiza agenda football-data.org"
    )

COLUNAS_APIFOOTBALL = [
    "data_hora",
    "fixture_id",
    "liga",
    "pais",
    "jogo",
    "minuto",
    "placar",
    "status",
    "posse_casa",
    "posse_fora",
    "corners_casa",
    "corners_fora",
    "chutes_gol_casa",
    "chutes_gol_fora",
    "chutes_total_casa",
    "chutes_total_fora",
    "amarelos_casa",
    "amarelos_fora",
    "vermelhos_casa",
    "vermelhos_fora",
    "qualidade_coleta",
    "quota_restante",
    "indice_casa",
    "indice_fora",
    "momento_casa",
    "momento_fora",
    "nivel_pressao",
    "time_destaque",
    "indice_destaque",
    "diferenca",
    "dna_pressao",
    "dna_score",
    "dna_motivos",
    "acoes_recentes_destaque",
    "novos_chutes_gol",
    "novos_escanteios",
    "novas_finalizacoes",
    "situacao_placar",
    "elegivel_telegram",
    "motivo_bloqueio",
    "elegivel_v2_sombra",
    "motivo_v2_sombra",
    "elegivel_v3_sombra",
    "motivo_v3_sombra",
    "prioridade_coleta",
    "motivo_prioridade",
    "rastreamento_id",
    "rastreamento_origem_minuto",
    "rastreamento_etapa",
    "curva_pressao",
    "variacao_indice",
    "confirmacao_telegram_enviada",
]

COLUNAS_VALIDACAO_APIFOOTBALL = [
    "id_alerta", "data_hora_alerta", "fixture_id", "jogo",
    "minuto_alerta", "placar_alerta", "time_destaque",
    "indice_alerta", "momento_10_min", "corners_alerta",
    "liga", "nivel_pressao", "qualidade_coleta",
    "dna_pressao", "dna_score", "dna_motivos", "situacao_placar",
    "novos_chutes_gol", "novos_escanteios", "novas_finalizacoes",
    "elegivel_v2_sombra", "motivo_v2_sombra",
    "elegivel_v3_sombra", "motivo_v3_sombra",
    "versao_experimento", "versao_filtro_v1",
    "versao_filtro_v2", "versao_filtro_v3", "versao_filtro_v4",
    "previsao_v4_proximo_gol", "motivo_v4_proximo_gol",
    "status_proximo_gol", "time_proximo_gol", "minuto_proximo_gol",
    "resultado_proximo_gol_v4", "odd_time_destaque", "odd_adversario",
    "odd_nenhum_gol",
    "status_captura_odds_v4", "mercado_odds_v4",
    "data_hora_odds_v4", "odd_previsao_v4",
    "versao_filtro_v41", "elegivel_v41_sombra",
    "previsao_v41_proximo_gol", "motivo_v41_proximo_gol",
    "resultado_proximo_gol_v41", "odd_previsao_v41",
    "versao_filtro_v42", "elegivel_v42_sombra",
    "previsao_v42_proximo_gol", "motivo_v42_proximo_gol",
    "resultado_proximo_gol_v42", "odd_previsao_v42",
    "versao_filtro_v43", "elegivel_v43_sombra",
    "previsao_v43_proximo_gol", "motivo_v43_proximo_gol",
    "resultado_proximo_gol_v43", "odd_previsao_v43",
    "versao_filtro_v44", "elegivel_v44_sombra",
    "previsao_v44_proximo_gol", "motivo_v44_proximo_gol",
    "resultado_proximo_gol_v44", "odd_previsao_v44",
    "snapshot_alerta_original",
    "gol_ate_5_min", "gol_ate_10_min", "escanteio_ate_5_min",
    "escanteio_ate_10_min", "time_gol", "resultado_gol",
    "gol_time_destaque_5_min", "gol_time_destaque_10_min", "status",
]

COLUNAS_VALIDACAO_PRE_GOL = [
    "id_sinal", "data_hora_alerta", "fixture_id", "jogo", "liga",
    "minuto_alerta", "placar_alerta", "time_destaque", "indice_alerta",
    "momento_10_min", "dna_pressao", "dna_score", "dna_motivos",
    "novos_chutes_gol", "novos_escanteios", "novas_finalizacoes",
    "qualidade_coleta", "versao_filtro", "previsao", "janela_minutos",
    "minuto_avaliacao", "placar_avaliacao", "gol_na_janela",
    "minuto_gol_detectado", "resultado", "status", "motivo",
]

COLUNAS_VALIDACAO_PRE_GOL_V2 = [
    "id_sinal", "data_hora_alerta", "fixture_id", "jogo", "liga",
    "minuto_alerta", "placar_alerta", "time_indicado", "lado_indicado",
    "indice_alerta", "diferenca_indice", "momento_10_min", "dna_pressao",
    "dna_score", "dna_motivos", "novos_chutes_gol", "novos_escanteios",
    "novas_finalizacoes", "qualidade_coleta", "curva_pressao",
    "variacao_indice", "minuto_confirmacao_inicial", "leituras_confirmadas",
    "odd_time_indicado", "odd_adversario", "odd_nenhum_gol",
    "probabilidade_implicita", "status_captura_odds", "mercado_odds",
    "data_hora_odds", "faixa_odd", "versao_filtro", "previsao",
    "time_primeiro_gol", "minuto_primeiro_gol", "resultado",
    "stake_simulada", "lucro_prejuizo", "roi_sinal", "status", "motivo",
]

COLUNAS_FUNIL_PRE_GOL_V2 = [
    "fixture_id", "jogo", "liga", "data_hora_primeira_analise",
    "data_hora_ultima_etapa", "minuto_primeira_analise", "minuto_etapa",
    "faixa_minuto", "etapa", "motivo", "time_destaque",
    "leituras_confirmadas", "status_captura_odds", "odd_time_indicado",
    "odd_minima", "versao_filtro",
]


def normalizar_numero_apifootball(valor):
    if valor is None:
        return None

    if isinstance(valor, str):
        valor = valor.replace(
            "%",
            ""
        ).strip()

    try:
        return float(valor)
    except Exception:
        return None


def extrair_stats_apifootball(resposta):
    saida = {
        "home": {},
        "away": {},
    }

    times = (
        resposta.get(
            "response",
            []
        )
        if resposta
        else []
    )

    for idx, bloco in enumerate(times[:2]):
        lado = (
            "home"
            if idx == 0
            else "away"
        )

        for item in bloco.get(
            "statistics",
            []
        ) or []:
            tipo = str(
                item.get(
                    "type",
                    ""
                )
            ).strip().lower()

            valor = normalizar_numero_apifootball(
                item.get(
                    "value"
                )
            )

            saida[lado][tipo] = valor

    return saida


def stat_af(stats, lado, nomes):
    mapa = stats.get(
        lado,
        {}
    )

    for nome in nomes:
        chave = nome.lower()
        if chave in mapa:
            return mapa.get(chave)

    return None


def ciclo_apifootball_legado():
    """
    Coleta experimental e separada da API-Football.

    Conservador por causa do plano gratuito de 100 req/dia:
    - roda, por padrão, a cada 40 min;
    - 1 chamada para descobrir jogos ao vivo;
    - no máximo 1 chamada adicional de estatísticas por ciclo;
    - para quando a quota restante chega à reserva configurada.

    Não mistura estes dados com os sinais SportMonks.
    Salva em data/monitoramento_apifootball.csv.
    """
    if not APIFOOTBALL_KEY:
        log(
            "API-Football: chave ausente, "
            "coleta complementar desativada"
        )
        return

    dados, restante = apifootball_get(
        "fixtures",
        {"live": "all"}
    )
    log(
    "API-Football resposta: "
    f"results={dados.get('results') if isinstance(dados, dict) else 'n/a'} • "
    f"errors={dados.get('errors') if isinstance(dados, dict) else 'n/a'}"
)
    if dados is None:
        return

    if (
        restante >= 0
        and restante <= APIFOOTBALL_RESERVA_DIA
    ):
        log(
            "API-Football: reserva diária atingida "
            f"({restante} restantes)"
        )
        return

    jogos = dados.get(
        "response",
        []
    ) or []

    if not jogos:
        log(
            "API-Football: 0 jogos ao vivo • "
            f"quota restante {restante}"
        )
        return

    # Por segurança de quota, detalhamos apenas 1 jogo por ciclo.
    jogo = jogos[0]

    fixture = jogo.get(
        "fixture",
        {}
    ) or {}

    fixture_id = fixture.get(
        "id"
    )

    if fixture_id is None:
        return

    stats_resp, restante_stats = apifootball_get(
        "fixtures/statistics",
        {"fixture": fixture_id}
    )

    if stats_resp is None:
        return

    restante_final = (
        restante_stats
        if restante_stats >= 0
        else restante
    )

    times = jogo.get(
        "teams",
        {}
    ) or {}

    home_name = (
        times.get(
            "home",
            {}
        ) or {}
    ).get(
        "name",
        "Casa"
    )

    away_name = (
        times.get(
            "away",
            {}
        ) or {}
    ).get(
        "name",
        "Visitante"
    )

    goals = jogo.get(
        "goals",
        {}
    ) or {}

    status = fixture.get(
        "status",
        {}
    ) or {}

    minuto = status.get(
        "elapsed"
    )

    stats = extrair_stats_apifootball(
        stats_resp
    )

    posse_h = stat_af(
        stats,
        "home",
        ["Ball Possession"]
    )
    posse_a = stat_af(
        stats,
        "away",
        ["Ball Possession"]
    )

    corners_h = stat_af(
        stats,
        "home",
        ["Corner Kicks"]
    )
    corners_a = stat_af(
        stats,
        "away",
        ["Corner Kicks"]
    )

    sog_h = stat_af(
        stats,
        "home",
        ["Shots on Goal"]
    )
    sog_a = stat_af(
        stats,
        "away",
        ["Shots on Goal"]
    )

    shots_h = stat_af(
        stats,
        "home",
        ["Total Shots"]
    )
    shots_a = stat_af(
        stats,
        "away",
        ["Total Shots"]
    )

    yellow_h = stat_af(
        stats,
        "home",
        ["Yellow Cards"]
    )
    yellow_a = stat_af(
        stats,
        "away",
        ["Yellow Cards"]
    )

    red_h = stat_af(
        stats,
        "home",
        ["Red Cards"]
    )
    red_a = stat_af(
        stats,
        "away",
        ["Red Cards"]
    )

    essenciais = [
        posse_h,
        posse_a,
        corners_h,
        corners_a,
        sog_h,
        sog_a,
    ]

    presentes = sum(
        1
        for valor in essenciais
        if valor is not None
    )

    cobertura = (
        presentes
        / len(essenciais)
        * 100
    )

    if cobertura >= 83:
        qualidade = "ALTA"
    elif cobertura >= 50:
        qualidade = "MEDIA"
    else:
        qualidade = "INSUFICIENTE"

    league = jogo.get(
        "league",
        {}
    ) or {}

    linha = {
        "data_hora": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "fixture_id": fixture_id,
        "liga": league.get(
            "name",
            ""
        ),
        "pais": league.get(
            "country",
            ""
        ),
        "jogo": (
            f"{home_name} x {away_name}"
        ),
        "minuto": minuto,
        "placar": (
            f"{goals.get('home', 0)} x "
            f"{goals.get('away', 0)}"
        ),
        "status": status.get(
            "short",
            ""
        ),
        "posse_casa": posse_h,
        "posse_fora": posse_a,
        "corners_casa": corners_h,
        "corners_fora": corners_a,
        "chutes_gol_casa": sog_h,
        "chutes_gol_fora": sog_a,
        "chutes_total_casa": shots_h,
        "chutes_total_fora": shots_a,
        "amarelos_casa": yellow_h,
        "amarelos_fora": yellow_a,
        "vermelhos_casa": red_h,
        "vermelhos_fora": red_a,
        "qualidade_coleta": qualidade,
        "quota_restante": restante_final,
    }

    df = ler_csv_github_generico(
        APIFOOTBALL_PATH,
        COLUNAS_APIFOOTBALL
    )

    # Evita duplicar exatamente o mesmo jogo/minuto.
    if not df.empty:
        mascara = (
            df["fixture_id"]
            .astype(str)
            .eq(str(fixture_id))
            &
            df["minuto"]
            .astype(str)
            .eq(str(minuto))
        )
    else:
        mascara = pd.Series(
            dtype=bool
        )

    if (
        not df.empty
        and mascara.any()
    ):
        idx = df.index[
            mascara
        ][-1]

        for chave, valor in linha.items():
            df.at[
                idx,
                chave
            ] = valor
    else:
        df = pd.concat(
            [
                df,
                pd.DataFrame(
                    [linha]
                )
            ],
            ignore_index=True
        )

    ok = salvar_csv_github_generico(
        APIFOOTBALL_PATH,
        df,
        "Atualiza coleta experimental API-Football"
    )

    log(
        "API-Football: "
        f"{len(jogos)} ao vivo • "
        f"capturado {home_name} x {away_name} "
        f"min {minuto} • dados {qualidade} • "
        f"quota {restante_final} • "
        f"GitHub {'OK' if ok else 'FALHOU'}"
    )


def numero_af(valor, padrao=0.0):
    try:
        if pd.isna(valor):
            return float(padrao)
        return float(valor)
    except (TypeError, ValueError):
        return float(padrao)


def indices_apifootball(valores):
    ph = participacao(valores["posse_casa"], valores["posse_fora"])
    ch = participacao(valores["corners_casa"], valores["corners_fora"])
    gh = participacao(valores["chutes_gol_casa"], valores["chutes_gol_fora"])
    th = participacao(valores["chutes_total_casa"], valores["chutes_total_fora"])
    bruto_h = ph * 0.25 + ch * 0.25 + gh * 0.30 + th * 0.20
    bruto_a = (100 - ph) * 0.25 + (100 - ch) * 0.25 + (100 - gh) * 0.30 + (100 - th) * 0.20
    total = bruto_h + bruto_a
    if total <= 0:
        return 50.0, 50.0
    casa = bruto_h / total * 100
    return round(casa, 1), round(100 - casa, 1)


def momento_apifootball(atual, anterior):
    if anterior is None:
        return 50.0, 50.0, False
    minuto_atual = int(numero_af(atual.get("minuto"), -1))
    minuto_anterior = int(numero_af(anterior.get("minuto"), -1))
    intervalo = minuto_atual - minuto_anterior
    if intervalo < 2 or intervalo > 15:
        return 50.0, 50.0, False

    def delta(campo):
        return max(0.0, numero_af(atual.get(campo)) - numero_af(anterior.get(campo)))

    pontos_h = (
        delta("corners_casa") * 3
        + delta("chutes_gol_casa") * 4
        + delta("chutes_total_casa")
    )
    pontos_a = (
        delta("corners_fora") * 3
        + delta("chutes_gol_fora") * 4
        + delta("chutes_total_fora")
    )
    total = pontos_h + pontos_a
    if total <= 0:
        return 50.0, 50.0, True
    casa = pontos_h / total * 100
    return round(casa, 1), round(100 - casa, 1), True


def ultimo_snapshot_af(df, fixture_id, minuto):
    if df.empty:
        return None
    candidatos = df[df["fixture_id"].astype(str).eq(str(fixture_id))].copy()
    candidatos["_minuto"] = pd.to_numeric(candidatos["minuto"], errors="coerce")
    candidatos = candidatos[candidatos["_minuto"] < int(minuto)]
    if candidatos.empty:
        return None
    return candidatos.sort_values("_minuto").iloc[-1].to_dict()


def diagnosticar_dna_pressao(atual, anterior, lado, minuto, gols_casa, gols_fora):
    if anterior is None:
        return (
            "EM_FORMAÇÃO", 0.0, "Aguardando o segundo snapshot", 0.0,
            "INDEFINIDA", 0.0, 0.0, 0.0,
        )

    minuto_anterior = int(numero_af(anterior.get("minuto"), -1))
    intervalo = int(minuto) - minuto_anterior
    if intervalo < 2 or intervalo > 15:
        return (
            "EM_FORMAÇÃO", 0.0,
            f"Janela inválida: {intervalo} minutos entre snapshots",
            0.0, "INDEFINIDA", 0.0, 0.0, 0.0,
        )

    sufixo = "casa" if lado == "casa" else "fora"

    def delta(campo):
        return max(
            0.0,
            numero_af(atual.get(f"{campo}_{sufixo}"))
            - numero_af(anterior.get(f"{campo}_{sufixo}")),
        )

    novos_corners = delta("corners")
    novos_sog = delta("chutes_gol")
    novos_chutes = delta("chutes_total")
    acoes = novos_corners * 3 + novos_sog * 4 + novos_chutes

    gols_time = gols_casa if lado == "casa" else gols_fora
    gols_rival = gols_fora if lado == "casa" else gols_casa
    if gols_time < gols_rival:
        situacao = "PERDENDO"
    elif gols_time > gols_rival:
        situacao = "VENCENDO"
    else:
        situacao = "EMPATANDO"

    motivos = []
    if novos_sog >= 2:
        motivos.append(f"{int(novos_sog)} novos chutes no gol")
    elif novos_sog >= 1:
        motivos.append("novo chute no gol")
    if novos_corners >= 2:
        motivos.append(f"{int(novos_corners)} novos escanteios")
    elif novos_corners >= 1:
        motivos.append("novo escanteio")
    if novos_chutes >= 4:
        motivos.append(f"{int(novos_chutes)} novas finalizações")

    score = min(
        100.0,
        novos_sog * 25 + novos_corners * 15 + novos_chutes * 5,
    )
    if minuto >= 70 and situacao == "PERDENDO" and acoes >= 8:
        tipo = "DESESPERADA"
        motivos.append("time perdendo após os 70 minutos")
    elif novos_sog >= 1 and (novos_corners >= 1 or novos_chutes >= 3):
        tipo = "PERIGOSA"
    elif acoes >= 5 and novos_sog == 0:
        tipo = "ESTÉRIL"
        motivos.append("pressão sem chute no gol")
        score = min(score, 45.0)
    else:
        tipo = "EM_CONSTRUÇÃO"
        motivos.append("volume ofensivo ainda limitado")

    return (
        tipo,
        round(score, 1),
        "; ".join(motivos),
        round(acoes, 1),
        situacao,
        round(novos_sog, 1),
        round(novos_corners, 1),
        round(novos_chutes, 1),
    )


def placar_partes_af(valor):
    try:
        partes = str(valor).lower().replace("×", "x").split("x")
        if len(partes) != 2:
            return 0, 0
        return int(numero_af(partes[0])), int(numero_af(partes[1]))
    except Exception:
        return 0, 0


def resultado_gol_af(linha, placar_alerta):
    casa_alerta, fora_alerta = placar_partes_af(placar_alerta)
    casa_atual, fora_atual = placar_partes_af(linha.get("placar", "0 x 0"))
    partes_jogo = str(linha.get("jogo", "")).split(" x ", 1)
    casa = partes_jogo[0].strip() if partes_jogo else "Casa"
    fora = partes_jogo[1].strip() if len(partes_jogo) > 1 else "Visitante"
    destaque = str(linha.get("time_destaque", "")).strip()
    gol_casa = casa_atual > casa_alerta
    gol_fora = fora_atual > fora_alerta
    if not gol_casa and not gol_fora:
        return "SEM_GOL", "", False
    if gol_casa and gol_fora:
        return "AMBOS", f"{casa} / {fora}", True
    time_gol = casa if gol_casa else fora
    return (
        "TIME_DESTAQUE" if time_gol == destaque else "ADVERSARIO",
        time_gol,
        time_gol == destaque,
    )


def buscar_primeiro_gol_apos_alerta_af(
    fixture_id, minuto_alerta, placar_alerta=""
):
    dados, _ = apifootball_get(
        "fixtures/events", {"fixture": fixture_id, "type": "Goal"}
    )
    if not isinstance(dados, dict):
        return "", ""
    candidatos = []
    for evento in dados.get("response", []) or []:
        if str(evento.get("type", "")).strip().lower() != "goal":
            continue
        detalhe = str(evento.get("detail", "")).strip().lower()
        if "missed" in detalhe:
            continue
        tempo = evento.get("time", {}) or {}
        minuto = int(numero_af(tempo.get("elapsed", 0)))
        extra = int(numero_af(tempo.get("extra", 0)))
        time_nome = str((evento.get("team", {}) or {}).get("name", "")).strip()
        if time_nome:
            candidatos.append((minuto, extra, time_nome))
    if not candidatos:
        return "", ""
    candidatos = sorted(candidatos)

    # O placar no instante do alerta informa quantos gols já aconteceram.
    # Assim, se o alerta e o gol seguinte caírem no mesmo minuto oficial,
    # selecionamos o evento correto pela ordem, sem confundi-lo com gol antigo.
    casa_alerta, fora_alerta = placar_partes_af(placar_alerta)
    gols_antes_alerta = casa_alerta + fora_alerta
    if str(placar_alerta).strip():
        if len(candidatos) <= gols_antes_alerta:
            return "", ""
        minuto, extra, time_nome = candidatos[gols_antes_alerta]
    else:
        candidatos_depois = [
            item for item in candidatos
            if item[0] > int(numero_af(minuto_alerta))
        ]
        if not candidatos_depois:
            return "", ""
        minuto, extra, time_nome = candidatos_depois[0]
    minuto_texto = f"{minuto}+{extra}" if extra else str(minuto)
    return time_nome, minuto_texto


def resultado_previsao_v4(previsao, time_proximo, time_destaque):
    previsao = str(previsao).strip().upper()
    time_proximo = str(time_proximo).strip()
    time_destaque = str(time_destaque).strip()
    if previsao == "NENHUM_GOL":
        return "ACERTO" if not time_proximo else "ERRO"
    if previsao == "TIME_DESTAQUE":
        return "ACERTO" if time_proximo == time_destaque else "ERRO"
    return "NÃO AVALIADO"


def classificar_v41_proximo_gol(linha, ja_existe_sinal_v41=False):
    """Regra experimental posterior aos primeiros 20 resultados do V4.

    Mantém no máximo uma simulação V4.1 por partida. Até o minuto 75,
    acompanha o time destacado. Depois disso, testa NENHUM_GOL. O V4
    original continua intacto para permitir comparação paralela.
    """
    if ja_existe_sinal_v41:
        return (
            "NÃO_ELEGÍVEL",
            "partida já possui uma simulação V4.1; repetição bloqueada",
            "NÃO",
        )
    minuto = int(numero_af(linha.get("minuto", 0)))
    if minuto > 75:
        return (
            "NENHUM_GOL",
            "sinal após o minuto 75; teste silencioso de encerramento sem gol",
            "SIM",
        )
    return (
        "TIME_DESTAQUE",
        "primeiro sinal da partida até o minuto 75; equipe destacada",
        "SIM",
    )


def classificar_v42_proximo_gol(linha, ja_existe_sinal_v42=False):
    """Filtro silencioso criado após a auditoria dos primeiros 80 preços.

    O V4.2 não envia orientação de entrada. Ele mede, em paralelo, somente
    sinais do time destacado até o minuto 60, com índice mínimo de 70 e sem
    aceitar equipes que estejam perdendo no instante do alerta.
    """
    if ja_existe_sinal_v42:
        return (
            "NÃO_ELEGÍVEL",
            "partida já possui uma simulação V4.2; repetição bloqueada",
            "NÃO",
        )
    minuto = int(numero_af(linha.get("minuto", 0)))
    indice = numero_af(linha.get("indice_destaque", 0))
    situacao = str(linha.get("situacao_placar", "")).strip().upper()
    bloqueios = []
    if minuto > 60:
        bloqueios.append("minuto acima de 60")
    if indice < 70:
        bloqueios.append("índice abaixo de 70")
    if situacao == "PERDENDO":
        bloqueios.append("time destacado estava perdendo")
    if bloqueios:
        return "NÃO_ELEGÍVEL", "; ".join(bloqueios), "NÃO"
    return (
        "TIME_DESTAQUE",
        "até minuto 60; índice 70+; time destacado não estava perdendo",
        "SIM",
    )


def classificar_v43_proximo_gol(linha, ja_existe_sinal_v43=False):
    """Teste silencioso criado após a primeira auditoria da V4.2.

    Altera somente o critério do placar: em vez de aceitar empate ou
    vantagem, exige que o time destacado esteja vencendo no alerta.
    Mantém minuto 60, índice 70 e uma simulação por partida.
    """
    if ja_existe_sinal_v43:
        return (
            "NÃO_ELEGÍVEL",
            "partida já possui uma simulação V4.3; repetição bloqueada",
            "NÃO",
        )
    minuto = int(numero_af(linha.get("minuto", 0)))
    indice = numero_af(linha.get("indice_destaque", 0))
    situacao = str(linha.get("situacao_placar", "")).strip().upper()
    bloqueios = []
    if minuto > 60:
        bloqueios.append("minuto acima de 60")
    if indice < 70:
        bloqueios.append("índice abaixo de 70")
    if situacao != "VENCENDO":
        bloqueios.append("time destacado não estava vencendo")
    if bloqueios:
        return "NÃO_ELEGÍVEL", "; ".join(bloqueios), "NÃO"
    return (
        "TIME_DESTAQUE",
        "até minuto 60; índice 70+; time destacado estava vencendo",
        "SIM",
    )


def classificar_v44_proximo_gol(
    linha, odd_destaque, ja_existe_sinal_v44=False
):
    """Teste silencioso criado após a auditoria de 30 sinais da V4.3.

    Mantém integralmente os critérios da V4.3 e acrescenta somente uma
    exigência: odd válida do time destacado abaixo de 2.00.
    """
    if ja_existe_sinal_v44:
        return (
            "NÃO_ELEGÍVEL",
            "partida já possui uma simulação V4.4; repetição bloqueada",
            "NÃO",
        )
    minuto = int(numero_af(linha.get("minuto", 0)))
    indice = numero_af(linha.get("indice_destaque", 0))
    situacao = str(linha.get("situacao_placar", "")).strip().upper()
    odd = numero_af(odd_destaque)
    bloqueios = []
    if minuto > 60:
        bloqueios.append("minuto acima de 60")
    if indice < 70:
        bloqueios.append("índice abaixo de 70")
    if situacao != "VENCENDO":
        bloqueios.append("time destacado não estava vencendo")
    if odd <= 1:
        bloqueios.append("odd do time destacado indisponível")
    elif odd >= 2:
        bloqueios.append("odd do time destacado igual ou acima de 2.00")
    if bloqueios:
        return "NÃO_ELEGÍVEL", "; ".join(bloqueios), "NÃO"
    return (
        "TIME_DESTAQUE",
        "até minuto 60; índice 70+; time destacado vencendo; odd abaixo de 2.00",
        "SIM",
    )


def classificar_pre_gol(linha):
    """Seleciona pressão ofensiva antes do primeiro gol, sem alterar o V4.4."""
    minuto = int(numero_af(linha.get("minuto", 0)))
    indice = numero_af(linha.get("indice_destaque", 0))
    dna_score = numero_af(linha.get("dna_score", 0))
    placar = str(linha.get("placar", "")).strip()
    qualidade = str(linha.get("qualidade_coleta", "")).strip().upper()
    nivel = str(linha.get("nivel_pressao", "")).strip().upper()
    dna = str(linha.get("dna_pressao", "")).strip().upper()
    bloqueios = []
    if placar != "0 x 0":
        bloqueios.append("placar diferente de 0 x 0")
    if minuto < 15 or minuto > 60:
        bloqueios.append("minuto fora da faixa 15–60")
    if qualidade != "ALTA":
        bloqueios.append("qualidade de coleta abaixo de ALTA")
    if nivel != "ALTA":
        bloqueios.append("pressão geral diferente de ALTA")
    if dna != "PERIGOSA":
        bloqueios.append("DNA diferente de PERIGOSA")
    if dna_score < 60:
        bloqueios.append("DNA score abaixo de 60")
    if indice < 70:
        bloqueios.append("índice abaixo de 70")
    if bloqueios:
        return False, "; ".join(bloqueios)
    return True, (
        "0 x 0; minuto 15–60; dados ALTA; pressão ALTA; "
        "índice 70+; DNA PERIGOSA 60+"
    )


def atualizar_validacao_pre_gol(linha):
    """Conclui a simulação quando sai gol ou após a janela de 10 minutos."""
    if not PRE_GOL_EXPERIMENTAL_ATIVO:
        return False
    df = ler_csv_github_generico(
        PRE_GOL_VALIDACAO_PATH, COLUNAS_VALIDACAO_PRE_GOL
    )
    if df.empty:
        return False
    mascara = (
        df["fixture_id"].astype(str).eq(str(linha.get("fixture_id")))
        & df["status"].astype(str).str.upper().eq("ACOMPANHANDO")
    )
    if not mascara.any():
        return False
    minuto_atual = int(numero_af(linha.get("minuto", 0)))
    gols_atuais = total_gols_af(linha.get("placar", "0 x 0"))
    mudou = False
    for idx in df.index[mascara]:
        minuto_alerta = int(numero_af(df.at[idx, "minuto_alerta"], 0))
        delta_min = minuto_atual - minuto_alerta
        if gols_atuais is not None and gols_atuais > 0 and delta_min <= 10:
            df.at[idx, "minuto_avaliacao"] = minuto_atual
            df.at[idx, "placar_avaliacao"] = linha.get("placar", "")
            df.at[idx, "gol_na_janela"] = "SIM"
            df.at[idx, "minuto_gol_detectado"] = minuto_atual
            df.at[idx, "resultado"] = "ACERTO"
            df.at[idx, "status"] = "CONCLUÍDO"
            df.at[idx, "motivo"] = "gol detectado em até 10 minutos"
            mudou = True
        elif delta_min >= 10:
            df.at[idx, "minuto_avaliacao"] = minuto_atual
            df.at[idx, "placar_avaliacao"] = linha.get("placar", "")
            df.at[idx, "gol_na_janela"] = "NÃO"
            df.at[idx, "resultado"] = "ERRO"
            df.at[idx, "status"] = "CONCLUÍDO"
            df.at[idx, "motivo"] = "nenhum gol detectado na janela de 10 minutos"
            mudou = True
    if mudou:
        ok = salvar_csv_github_generico(
            PRE_GOL_VALIDACAO_PATH, df, "Atualiza validação Pré-gol"
        )
        if ok:
            log("Pré-gol: resultado(s) atualizado(s) no GitHub")
        return ok
    return False


def registrar_pre_gol(linha):
    """Registra no máximo uma simulação pré-gol por partida."""
    if not PRE_GOL_EXPERIMENTAL_ATIVO:
        return False
    elegivel, motivo = classificar_pre_gol(linha)
    if not elegivel:
        return False
    df = ler_csv_github_generico(
        PRE_GOL_VALIDACAO_PATH, COLUNAS_VALIDACAO_PRE_GOL
    )
    fixture_id = linha.get("fixture_id")
    if not df.empty and df["fixture_id"].astype(str).eq(str(fixture_id)).any():
        return False
    agora = datetime.now()
    registro = {coluna: "" for coluna in COLUNAS_VALIDACAO_PRE_GOL}
    registro.update({
        "id_sinal": f"PREGOL-{fixture_id}-{agora.strftime('%Y%m%d%H%M%S')}",
        "data_hora_alerta": agora.strftime("%Y-%m-%d %H:%M:%S"),
        "fixture_id": fixture_id,
        "jogo": linha.get("jogo", ""),
        "liga": linha.get("liga", ""),
        "minuto_alerta": int(numero_af(linha.get("minuto", 0))),
        "placar_alerta": linha.get("placar", ""),
        "time_destaque": linha.get("time_destaque", ""),
        "indice_alerta": linha.get("indice_destaque", ""),
        "momento_10_min": max(
            numero_af(linha.get("momento_casa", 0)),
            numero_af(linha.get("momento_fora", 0)),
        ),
        "dna_pressao": linha.get("dna_pressao", ""),
        "dna_score": linha.get("dna_score", ""),
        "dna_motivos": linha.get("dna_motivos", ""),
        "novos_chutes_gol": linha.get("novos_chutes_gol", ""),
        "novos_escanteios": linha.get("novos_escanteios", ""),
        "novas_finalizacoes": linha.get("novas_finalizacoes", ""),
        "qualidade_coleta": linha.get("qualidade_coleta", ""),
        "versao_filtro": VERSAO_FILTRO_PRE_GOL,
        "previsao": "GOL_EM_ATE_10_MIN",
        "janela_minutos": 10,
        "gol_na_janela": "PENDENTE",
        "resultado": "PENDENTE",
        "status": "ACOMPANHANDO",
        "motivo": motivo,
    })
    df = pd.concat([df, pd.DataFrame([registro])], ignore_index=True)
    ok = salvar_csv_github_generico(
        PRE_GOL_VALIDACAO_PATH, df, "Registra simulação Pré-gol"
    )
    if not ok:
        log(f"Pré-gol: falha ao salvar fixture {fixture_id}")
        return False
    log(
        f"Pré-gol: simulação registrada • {linha.get('jogo', '')} • "
        f"min {int(numero_af(linha.get('minuto', 0)))} • 0 x 0"
    )
    if PRE_GOL_TELEGRAM_ATIVO:
        enviar_alerta_telegram(
            "🧪 PRÉ-GOL EXPERIMENTAL — SIMULAÇÃO\n\n"
            f"⚽ Jogo: {linha.get('jogo', '')}\n"
            f"⏱ Minuto observado: {int(numero_af(linha.get('minuto', 0)))}'\n"
            "📍 Placar: 0 x 0\n"
            f"🔥 Destaque: {linha.get('time_destaque', '')}\n"
            f"📊 Índice: {numero_af(linha.get('indice_destaque', 0)):.1f}%\n"
            f"🧬 DNA: {linha.get('dna_pressao', '')} "
            f"({numero_af(linha.get('dna_score', 0)):.0f}/100)\n\n"
            "🎯 Hipótese observada: primeiro gol nos próximos 10 minutos.\n"
            "🚫 Coleta experimental; nenhuma aposta é automática."
        )
    return True


def faixa_odd_pre_gol_v2(odd):
    odd = numero_af(odd)
    if odd < 1.60:
        return "ABAIXO_1.60"
    if odd < 1.80:
        return "1.60-1.79"
    if odd < 2.00:
        return "1.80-1.99"
    if odd < 2.50:
        return "2.00-2.49"
    return "2.50+"


def faixa_minuto_pre_gol_v2(minuto):
    minuto = int(numero_af(minuto))
    if minuto <= 29:
        return "0-29"
    if minuto <= 59:
        return "30-59"
    if minuto <= 74:
        return "60-74"
    return "75+"


def registrar_etapa_funil_pre_gol_v2(
    linha, etapa, motivo="", status_odds="", odd="", leituras=0,
):
    """Mantém uma linha por jogo com a etapa mais avançada do funil."""
    global CACHE_FUNIL_PRE_GOL_V2
    if not PRE_GOL_V2_ATIVO:
        return False

    fixture_id = linha.get("fixture_id")
    if fixture_id in (None, ""):
        return False
    if CACHE_FUNIL_PRE_GOL_V2 is None:
        CACHE_FUNIL_PRE_GOL_V2 = ler_csv_github_generico(
            PRE_GOL_V2_FUNIL_PATH, COLUNAS_FUNIL_PRE_GOL_V2
        )

    df = CACHE_FUNIL_PRE_GOL_V2.copy()
    for coluna in COLUNAS_FUNIL_PRE_GOL_V2:
        if coluna not in df.columns:
            df[coluna] = ""

    ordem = {
        "ANALISADO_0X0": 1,
        "CANDIDATO": 2,
        "CONFIRMADO": 3,
        "ODD_NAO_CAPTURADA": 4,
        "ODD_ABAIXO_MINIMO": 5,
        "ACEITO": 6,
    }
    mascara = df["fixture_id"].astype(str).eq(str(fixture_id))
    if mascara.any():
        indice = df.index[mascara][0]
        etapa_atual = str(df.at[indice, "etapa"]).strip().upper()
        if ordem.get(etapa, 0) <= ordem.get(etapa_atual, 0):
            return False
    else:
        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        novo = {coluna: "" for coluna in COLUNAS_FUNIL_PRE_GOL_V2}
        novo.update({
            "fixture_id": fixture_id,
            "jogo": linha.get("jogo", ""),
            "liga": linha.get("liga", ""),
            "data_hora_primeira_analise": agora,
            "minuto_primeira_analise": int(numero_af(linha.get("minuto", 0))),
            "odd_minima": PRE_GOL_V2_ODD_MIN,
            "versao_filtro": VERSAO_FILTRO_PRE_GOL_V2,
        })
        df = pd.concat([df, pd.DataFrame([novo])], ignore_index=True)
        indice = df.index[-1]

    minuto = int(numero_af(linha.get("minuto", 0)))
    df.at[indice, "data_hora_ultima_etapa"] = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    df.at[indice, "minuto_etapa"] = minuto
    df.at[indice, "faixa_minuto"] = faixa_minuto_pre_gol_v2(minuto)
    df.at[indice, "etapa"] = etapa
    df.at[indice, "motivo"] = motivo
    df.at[indice, "time_destaque"] = linha.get("time_destaque", "")
    df.at[indice, "leituras_confirmadas"] = leituras
    df.at[indice, "status_captura_odds"] = status_odds
    df.at[indice, "odd_time_indicado"] = odd

    ok = salvar_csv_github_generico(
        PRE_GOL_V2_FUNIL_PATH, df[COLUNAS_FUNIL_PRE_GOL_V2],
        f"Atualiza funil Pré-gol V2: {etapa}",
    )
    if ok:
        CACHE_FUNIL_PRE_GOL_V2 = df
    return ok


def criterios_pre_gol_v2(linha):
    """Avalia pressão para o primeiro gol sem impor limite de minuto."""
    bloqueios = []
    if str(linha.get("placar", "")).strip() != "0 x 0":
        bloqueios.append("placar diferente de 0 x 0")
    if str(linha.get("qualidade_coleta", "")).strip().upper() != "ALTA":
        bloqueios.append("qualidade de coleta abaixo de ALTA")
    if str(linha.get("nivel_pressao", "")).strip().upper() != "ALTA":
        bloqueios.append("pressão geral diferente de ALTA")
    if str(linha.get("dna_pressao", "")).strip().upper() != "PERIGOSA":
        bloqueios.append("DNA diferente de PERIGOSA")
    if numero_af(linha.get("dna_score", 0)) < 60:
        bloqueios.append("DNA score abaixo de 60")
    if numero_af(linha.get("indice_destaque", 0)) < 70:
        bloqueios.append("índice abaixo de 70")
    if numero_af(linha.get("diferenca", 0)) < 8:
        bloqueios.append("vantagem de pressão abaixo de 8 pontos")
    if numero_af(linha.get("novas_finalizacoes", 0)) < 2:
        bloqueios.append("menos de 2 novas finalizações")
    if (
        numero_af(linha.get("novos_chutes_gol", 0)) < 1
        and numero_af(linha.get("novos_escanteios", 0)) < 1
    ):
        bloqueios.append("sem chute no gol ou escanteio recente")

    partes = str(linha.get("jogo", "")).split(" x ", 1)
    casa = partes[0].strip() if partes else ""
    destaque = str(linha.get("time_destaque", "")).strip()
    destaque_casa = destaque.casefold() == casa.casefold()
    vermelhos_destaque = numero_af(
        linha.get("vermelhos_casa" if destaque_casa else "vermelhos_fora", 0)
    )
    vermelhos_adversario = numero_af(
        linha.get("vermelhos_fora" if destaque_casa else "vermelhos_casa", 0)
    )
    if vermelhos_destaque > vermelhos_adversario:
        bloqueios.append("time indicado em desvantagem numérica")
    return not bloqueios, "; ".join(bloqueios)


def registrar_pre_gol_v2(linha, anterior):
    """Registra primeiro time a marcar após duas leituras dominantes."""
    if not PRE_GOL_V2_ATIVO:
        return False
    atual_ok, motivo_atual = criterios_pre_gol_v2(linha)
    if anterior is None:
        if str(linha.get("placar", "")).strip() == "0 x 0":
            registrar_etapa_funil_pre_gol_v2(
                linha,
                "CANDIDATO" if atual_ok else "ANALISADO_0X0",
                (
                    "critérios de uma leitura atendidos; aguardando confirmação"
                    if atual_ok else motivo_atual or "partida 0 x 0 analisada"
                ),
                leituras=1 if atual_ok else 0,
            )
        return False
    anterior_ok, motivo_anterior = criterios_pre_gol_v2(anterior)
    mesmo_time = (
        str(linha.get("time_destaque", "")).strip().casefold()
        == str(anterior.get("time_destaque", "")).strip().casefold()
    )
    if not atual_ok or not anterior_ok or not mesmo_time:
        if str(linha.get("placar", "")).strip() == "0 x 0":
            motivo_confirmacao = (
                "time dominante mudou entre as duas leituras"
                if atual_ok and anterior_ok and not mesmo_time
                else f"leitura anterior não confirmou: {motivo_anterior}"
                if atual_ok and not anterior_ok
                else motivo_atual or motivo_anterior
            )
            registrar_etapa_funil_pre_gol_v2(
                linha,
                "CANDIDATO" if atual_ok else "ANALISADO_0X0",
                motivo_confirmacao,
                leituras=1 if atual_ok else 0,
            )
        return False

    registrar_etapa_funil_pre_gol_v2(
        linha,
        "CONFIRMADO",
        "duas leituras consecutivas do mesmo time dominante",
        leituras=2,
    )

    df = ler_csv_github_generico(
        PRE_GOL_V2_VALIDACAO_PATH, COLUNAS_VALIDACAO_PRE_GOL_V2
    )
    fixture_id = linha.get("fixture_id")
    if not df.empty and df["fixture_id"].astype(str).eq(str(fixture_id)).any():
        return False

    (
        odd_destaque, odd_adversario, odd_sem_gol, status_odds,
        mercado_odds, data_hora_odds,
    ) = capturar_odds_proximo_gol(linha)
    odd = numero_af(odd_destaque)
    if status_odds != "CAPTURADA" or odd <= 1:
        registrar_etapa_funil_pre_gol_v2(
            linha,
            "ODD_NAO_CAPTURADA",
            f"candidato confirmado sem odd ao vivo: {status_odds}",
            status_odds=status_odds,
            leituras=2,
        )
        ESTADO_SENTINELA["pre_gol_v2_falhas_odds"] += 1
        falhas_odds = ESTADO_SENTINELA["pre_gol_v2_falhas_odds"]
        log(
            f"Pré-gol V2: {linha.get('jogo', '')} confirmado, mas sem odd "
            f"capturada ({status_odds}); falha {falhas_odds}/"
            f"{PRE_GOL_V2_FALHAS_ODDS_LIMITE}"
        )
        if (
            SENTINELA_ATIVA
            and falhas_odds >= PRE_GOL_V2_FALHAS_ODDS_LIMITE
            and not ESTADO_SENTINELA["pre_gol_v2_odds_alertado"]
        ):
            if enviar_alerta_telegram(
                "🚨 SENTINELA — PRÉ-GOL V2 SEM ODDS\n\n"
                f"Foram {falhas_odds} candidatos confirmados consecutivos "
                "sem captura de odd ao vivo.\n"
                f"Último status: {status_odds}.\n\n"
                "A coleta continua, mas o mercado de próximo time a marcar "
                "precisa ser verificado."
            ):
                ESTADO_SENTINELA["pre_gol_v2_odds_alertado"] = True
        return False

    if ESTADO_SENTINELA["pre_gol_v2_odds_alertado"]:
        enviar_alerta_telegram(
            "✅ SENTINELA — ODDS PRÉ-GOL V2 RECUPERADAS\n\n"
            f"Odd ao vivo capturada novamente: {odd:.2f}."
        )
    ESTADO_SENTINELA["pre_gol_v2_falhas_odds"] = 0
    ESTADO_SENTINELA["pre_gol_v2_odds_alertado"] = False
    if odd < PRE_GOL_V2_ODD_MIN:
        registrar_etapa_funil_pre_gol_v2(
            linha,
            "ODD_ABAIXO_MINIMO",
            f"odd {odd:.2f} abaixo do mínimo {PRE_GOL_V2_ODD_MIN:.2f}",
            status_odds=status_odds,
            odd=odd,
            leituras=2,
        )
        log(
            f"Pré-gol V2: {linha.get('jogo', '')} confirmado, mas odd "
            f"{odd:.2f} abaixo do mínimo {PRE_GOL_V2_ODD_MIN:.2f}"
        )
        return False

    partes = str(linha.get("jogo", "")).split(" x ", 1)
    casa = partes[0].strip() if partes else ""
    lado = (
        "CASA" if str(linha.get("time_destaque", "")).strip().casefold()
        == casa.casefold() else "FORA"
    )
    agora = datetime.now()
    registro = {coluna: "" for coluna in COLUNAS_VALIDACAO_PRE_GOL_V2}
    registro.update({
        "id_sinal": f"PREGOLV2-{fixture_id}-{agora.strftime('%Y%m%d%H%M%S')}",
        "data_hora_alerta": agora.strftime("%Y-%m-%d %H:%M:%S"),
        "fixture_id": fixture_id,
        "jogo": linha.get("jogo", ""),
        "liga": linha.get("liga", ""),
        "minuto_alerta": int(numero_af(linha.get("minuto", 0))),
        "placar_alerta": "0 x 0",
        "time_indicado": linha.get("time_destaque", ""),
        "lado_indicado": lado,
        "indice_alerta": linha.get("indice_destaque", ""),
        "diferenca_indice": linha.get("diferenca", ""),
        "momento_10_min": max(
            numero_af(linha.get("momento_casa", 0)),
            numero_af(linha.get("momento_fora", 0)),
        ),
        "dna_pressao": linha.get("dna_pressao", ""),
        "dna_score": linha.get("dna_score", ""),
        "dna_motivos": linha.get("dna_motivos", ""),
        "novos_chutes_gol": linha.get("novos_chutes_gol", ""),
        "novos_escanteios": linha.get("novos_escanteios", ""),
        "novas_finalizacoes": linha.get("novas_finalizacoes", ""),
        "qualidade_coleta": linha.get("qualidade_coleta", ""),
        "curva_pressao": linha.get("curva_pressao", ""),
        "variacao_indice": linha.get("variacao_indice", ""),
        "minuto_confirmacao_inicial": int(numero_af(anterior.get("minuto", 0))),
        "leituras_confirmadas": 2,
        "odd_time_indicado": odd,
        "odd_adversario": odd_adversario,
        "odd_nenhum_gol": odd_sem_gol,
        "probabilidade_implicita": round(100 / odd, 2),
        "status_captura_odds": status_odds,
        "mercado_odds": mercado_odds,
        "data_hora_odds": data_hora_odds,
        "faixa_odd": faixa_odd_pre_gol_v2(odd),
        "versao_filtro": VERSAO_FILTRO_PRE_GOL_V2,
        "previsao": "TIME_INDICADO_MARCA_PRIMEIRO",
        "resultado": "PENDENTE",
        "stake_simulada": 1.0,
        "status": "ACOMPANHANDO",
        "motivo": (
            "0 x 0; duas leituras consecutivas do mesmo dominante; "
            f"odd {odd:.2f}; sem limite fixo de minuto"
        ),
    })
    df = pd.concat([df, pd.DataFrame([registro])], ignore_index=True)
    ok = salvar_csv_github_generico(
        PRE_GOL_V2_VALIDACAO_PATH, df, "Registra validação Pré-gol V2"
    )
    if ok:
        registrar_etapa_funil_pre_gol_v2(
            linha,
            "ACEITO",
            f"sinal aceito com odd {odd:.2f}",
            status_odds=status_odds,
            odd=odd,
            leituras=2,
        )
        log(
            f"Pré-gol V2 registrado: {linha.get('jogo', '')} • "
            f"{linha.get('time_destaque', '')} • odd {odd:.2f}"
        )
    return ok


def atualizar_validacao_pre_gol_v2(linha):
    if not PRE_GOL_V2_ATIVO:
        return False
    df = ler_csv_github_generico(
        PRE_GOL_V2_VALIDACAO_PATH, COLUNAS_VALIDACAO_PRE_GOL_V2
    )
    if df.empty:
        return False
    mascara = (
        df["fixture_id"].astype(str).eq(str(linha.get("fixture_id")))
        & df["status"].astype(str).str.upper().eq("ACOMPANHANDO")
    )
    if not mascara.any() or total_gols_af(linha.get("placar")) <= 0:
        return False
    mudou = False
    for idx in df.index[mascara]:
        time_gol, minuto_gol = buscar_primeiro_gol_apos_alerta_af(
            linha.get("fixture_id"), df.at[idx, "minuto_alerta"], "0 x 0"
        )
        if not time_gol:
            continue
        acerto = (
            str(time_gol).strip().casefold()
            == str(df.at[idx, "time_indicado"]).strip().casefold()
        )
        odd = numero_af(df.at[idx, "odd_time_indicado"])
        lucro = odd - 1 if acerto else -1.0
        df.at[idx, "time_primeiro_gol"] = time_gol
        df.at[idx, "minuto_primeiro_gol"] = minuto_gol
        df.at[idx, "resultado"] = "ACERTO" if acerto else "ERRO"
        df.at[idx, "lucro_prejuizo"] = round(lucro, 3)
        df.at[idx, "roi_sinal"] = round(lucro * 100, 1)
        df.at[idx, "status"] = "CONCLUÍDO_GOL"
        mudou = True
    if mudou:
        return salvar_csv_github_generico(
            PRE_GOL_V2_VALIDACAO_PATH, df, "Atualiza validação Pré-gol V2"
        )
    return False


def finalizar_pre_gol_v2_partidas_encerradas(fixture_ids_ativos):
    global PRE_GOL_V2_FINALIZACAO_CURSOR
    if not PRE_GOL_V2_ATIVO:
        return 0
    df = ler_csv_github_generico(
        PRE_GOL_V2_VALIDACAO_PATH, COLUNAS_VALIDACAO_PRE_GOL_V2
    )
    if df.empty:
        return 0
    datas_alerta = pd.to_datetime(df["data_hora_alerta"], errors="coerce")
    pendencias_antigas = (
        df["status"].astype(str).str.upper().eq("ACOMPANHANDO")
        & datas_alerta.lt(pd.Timestamp.now() - pd.Timedelta(hours=4))
    )
    total_pendencias_antigas = int(pendencias_antigas.sum())
    if (
        SENTINELA_ATIVA
        and total_pendencias_antigas
        and not ESTADO_SENTINELA["pre_gol_v2_pendencias_alertado"]
    ):
        if enviar_alerta_telegram(
            "🚨 SENTINELA — PRÉ-GOL V2 PENDENTE\n\n"
            f"Existem {total_pendencias_antigas} sinal(is) aguardando "
            "conclusão há mais de 4 horas.\n"
            "O worker continuará tentando finalizar essas partidas."
        ):
            ESTADO_SENTINELA["pre_gol_v2_pendencias_alertado"] = True
    elif not total_pendencias_antigas:
        ESTADO_SENTINELA["pre_gol_v2_pendencias_alertado"] = False
    pendentes = df[
        df["status"].astype(str).str.upper().eq("ACOMPANHANDO")
        & ~df["fixture_id"].astype(str).isin(
            {str(item) for item in fixture_ids_ativos if item is not None}
        )
    ]
    ids = pendentes["fixture_id"].astype(str).drop_duplicates().tolist()
    if not ids:
        return 0
    inicio = PRE_GOL_V2_FINALIZACAO_CURSOR % len(ids)
    limite = min(5, len(ids))
    revisar = [ids[(inicio + i) % len(ids)] for i in range(limite)]
    PRE_GOL_V2_FINALIZACAO_CURSOR = (inicio + limite) % len(ids)
    mudou = False
    concluidos = 0
    for fixture_texto in revisar:
        try:
            fixture_id = int(float(fixture_texto))
        except (TypeError, ValueError):
            continue
        dados, _ = apifootball_get("fixtures", {"id": fixture_id})
        respostas = dados.get("response", []) if isinstance(dados, dict) else []
        if not respostas:
            continue
        jogo = respostas[0]
        status = str(
            ((jogo.get("fixture", {}) or {}).get("status", {}) or {}).get(
                "short", ""
            )
        ).upper()
        indices = pendentes.index[
            pendentes["fixture_id"].astype(str).eq(fixture_texto)
        ]
        if status in {"CANC", "ABD", "PST", "SUSP", "INT"}:
            for idx in indices:
                df.at[idx, "resultado"] = "NÃO_AVALIADO"
                df.at[idx, "status"] = "ANULADO"
                df.at[idx, "motivo"] = f"partida encerrada com status {status}"
                mudou = True
                concluidos += 1
            continue
        if status not in {"FT", "AET", "PEN"}:
            continue
        for idx in indices:
            time_gol, minuto_gol = buscar_primeiro_gol_apos_alerta_af(
                fixture_id, df.at[idx, "minuto_alerta"], "0 x 0"
            )
            odd = numero_af(df.at[idx, "odd_time_indicado"])
            acerto = (
                bool(time_gol)
                and str(time_gol).strip().casefold()
                == str(df.at[idx, "time_indicado"]).strip().casefold()
            )
            df.at[idx, "time_primeiro_gol"] = time_gol or "NENHUM_GOL"
            df.at[idx, "minuto_primeiro_gol"] = minuto_gol
            df.at[idx, "resultado"] = "ACERTO" if acerto else "ERRO"
            df.at[idx, "lucro_prejuizo"] = round(odd - 1 if acerto else -1.0, 3)
            df.at[idx, "roi_sinal"] = round((odd - 1 if acerto else -1.0) * 100, 1)
            df.at[idx, "status"] = (
                "CONCLUÍDO_GOL" if time_gol else "CONCLUÍDO_SEM_GOL"
            )
            mudou = True
            concluidos += 1
    if mudou:
        salvar_csv_github_generico(
            PRE_GOL_V2_VALIDACAO_PATH, df, "Finaliza validação Pré-gol V2"
        )
    return concluidos


def atualizar_validacao_af(linha):
    df = ler_csv_github_generico(
        APIFOOTBALL_VALIDACAO_PATH, COLUNAS_VALIDACAO_APIFOOTBALL
    )
    if df.empty:
        return
    mascara = (
        df["fixture_id"].astype(str).eq(str(linha["fixture_id"]))
        & df["status"].astype(str).eq("ACOMPANHANDO")
    )
    mudou = False
    gols_atuais = sum(int(numero_af(x)) for x in str(linha["placar"]).split(" x "))
    corners_atuais = numero_af(linha["corners_casa"]) + numero_af(linha["corners_fora"])
    for idx in df.index[mascara]:
        minuto_alerta = int(numero_af(df.at[idx, "minuto_alerta"]))
        delta_min = int(numero_af(linha["minuto"])) - minuto_alerta
        gols_alerta = sum(int(numero_af(x)) for x in str(df.at[idx, "placar_alerta"]).split(" x "))
        corners_alerta = numero_af(df.at[idx, "corners_alerta"])
        houve_gol = gols_atuais > gols_alerta
        houve_corner = corners_atuais > corners_alerta
        resultado_gol, time_gol, marcou_destaque = resultado_gol_af(
            linha, df.at[idx, "placar_alerta"]
        )
        if (
            str(df.at[idx, "status_proximo_gol"]).strip().upper()
            == "ACOMPANHANDO"
            and houve_gol
        ):
            time_proximo, minuto_proximo = buscar_primeiro_gol_apos_alerta_af(
                linha["fixture_id"], minuto_alerta,
                df.at[idx, "placar_alerta"],
            )
            if not time_proximo and resultado_gol not in {"AMBOS", "SEM_GOL"}:
                time_proximo = time_gol
                minuto_proximo = str(linha.get("minuto", ""))
            if time_proximo:
                df.at[idx, "time_proximo_gol"] = time_proximo
                df.at[idx, "minuto_proximo_gol"] = minuto_proximo
                df.at[idx, "status_proximo_gol"] = "CONCLUÍDO_GOL"
                df.at[idx, "resultado_proximo_gol_v4"] = resultado_previsao_v4(
                    df.at[idx, "previsao_v4_proximo_gol"],
                    time_proximo,
                    df.at[idx, "time_destaque"],
                )
                if str(df.at[idx, "elegivel_v41_sombra"]).upper() == "SIM":
                    df.at[idx, "resultado_proximo_gol_v41"] = resultado_previsao_v4(
                        df.at[idx, "previsao_v41_proximo_gol"],
                        time_proximo,
                        df.at[idx, "time_destaque"],
                    )
                if str(df.at[idx, "elegivel_v42_sombra"]).upper() == "SIM":
                    df.at[idx, "resultado_proximo_gol_v42"] = resultado_previsao_v4(
                        df.at[idx, "previsao_v42_proximo_gol"],
                        time_proximo,
                        df.at[idx, "time_destaque"],
                    )
                if str(df.at[idx, "elegivel_v43_sombra"]).upper() == "SIM":
                    df.at[idx, "resultado_proximo_gol_v43"] = resultado_previsao_v4(
                        df.at[idx, "previsao_v43_proximo_gol"],
                        time_proximo,
                        df.at[idx, "time_destaque"],
                    )
                if str(df.at[idx, "elegivel_v44_sombra"]).upper() == "SIM":
                    df.at[idx, "resultado_proximo_gol_v44"] = resultado_previsao_v4(
                        df.at[idx, "previsao_v44_proximo_gol"],
                        time_proximo,
                        df.at[idx, "time_destaque"],
                    )
                mudou = True
        if 5 <= delta_min <= 10:
            df.at[idx, "gol_ate_5_min"] = "SIM" if houve_gol else "NÃO"
            df.at[idx, "gol_time_destaque_5_min"] = (
                "SIM" if houve_gol and marcou_destaque else "NÃO"
            )
            df.at[idx, "escanteio_ate_5_min"] = "SIM" if houve_corner else "NÃO"
            mudou = True
        if delta_min >= 10:
            df.at[idx, "gol_ate_10_min"] = "SIM" if houve_gol else "NÃO"
            df.at[idx, "gol_time_destaque_10_min"] = (
                "SIM" if houve_gol and marcou_destaque else "NÃO"
            )
            df.at[idx, "escanteio_ate_10_min"] = "SIM" if houve_corner else "NÃO"
            df.at[idx, "resultado_gol"] = resultado_gol
            df.at[idx, "time_gol"] = time_gol
            df.at[idx, "status"] = "CONCLUÍDO"
            mudou = True
    if mudou:
        salvar_csv_github_generico(
            APIFOOTBALL_VALIDACAO_PATH, df,
            "Atualiza validação API-Football"
        )


def finalizar_v4_partidas_encerradas_af(fixture_ids_ativos):
    global V4_FINALIZACAO_CURSOR

    df = ler_csv_github_generico(
        APIFOOTBALL_VALIDACAO_PATH, COLUNAS_VALIDACAO_APIFOOTBALL
    )
    if df.empty:
        return 0
    pendentes = df[
        df["status_proximo_gol"].astype(str).str.upper().eq("ACOMPANHANDO")
        & ~df["fixture_id"].astype(str).isin(
            {str(item) for item in fixture_ids_ativos if item is not None}
        )
    ]
    if pendentes.empty:
        return 0

    alterou = False
    concluidos = 0
    fixture_ids_todos = (
        pendentes["fixture_id"].astype(str).drop_duplicates().tolist()
    )
    total_fixtures = len(fixture_ids_todos)
    limite_consultas = min(5, total_fixtures)
    inicio = V4_FINALIZACAO_CURSOR % total_fixtures
    fixture_ids = [
        fixture_ids_todos[(inicio + deslocamento) % total_fixtures]
        for deslocamento in range(limite_consultas)
    ]
    V4_FINALIZACAO_CURSOR = (
        inicio + limite_consultas
    ) % total_fixtures

    log(
        "V4 próximo gol: revisando "
        f"{limite_consultas} de {total_fixtures} fixture(s) pendente(s); "
        f"próxima posição da fila {V4_FINALIZACAO_CURSOR}"
    )
    for fixture_id_texto in fixture_ids:
        indices = pendentes.index[
            pendentes["fixture_id"].astype(str).eq(fixture_id_texto)
        ]
        try:
            fixture_id = int(float(fixture_id_texto))
        except (TypeError, ValueError):
            log(
                "V4 próximo gol: fixture inválido mantido para auditoria: "
                f"{fixture_id_texto}"
            )
            continue
        dados, _ = apifootball_get("fixtures", {"id": fixture_id})
        respostas = dados.get("response", []) if isinstance(dados, dict) else []
        if not respostas:
            log(
                "V4 próximo gol: fixture ainda sem resposta na API: "
                f"{fixture_id}"
            )
            continue
        jogo = respostas[0]
        status_curto = str(
            ((jogo.get("fixture", {}) or {}).get("status", {}) or {}).get(
                "short", ""
            )
        ).upper()
        if status_curto in {"CANC", "ABD", "PST", "SUSP", "INT"}:
            for idx in indices:
                df.at[idx, "status_proximo_gol"] = "ANULADO"
                df.at[idx, "resultado_proximo_gol_v4"] = "NÃO AVALIADO"
                if str(df.at[idx, "elegivel_v41_sombra"]).upper() == "SIM":
                    df.at[idx, "resultado_proximo_gol_v41"] = "NÃO AVALIADO"
                if str(df.at[idx, "elegivel_v42_sombra"]).upper() == "SIM":
                    df.at[idx, "resultado_proximo_gol_v42"] = "NÃO AVALIADO"
                if str(df.at[idx, "elegivel_v43_sombra"]).upper() == "SIM":
                    df.at[idx, "resultado_proximo_gol_v43"] = "NÃO AVALIADO"
                if str(df.at[idx, "elegivel_v44_sombra"]).upper() == "SIM":
                    df.at[idx, "resultado_proximo_gol_v44"] = "NÃO AVALIADO"
                alterou = True
                concluidos += 1
            continue
        if status_curto not in {"FT", "AET", "PEN"}:
            continue
        for idx in indices:
            minuto_alerta = df.at[idx, "minuto_alerta"]
            time_proximo, minuto_proximo = buscar_primeiro_gol_apos_alerta_af(
                fixture_id, minuto_alerta, df.at[idx, "placar_alerta"]
            )
            if time_proximo:
                df.at[idx, "time_proximo_gol"] = time_proximo
                df.at[idx, "minuto_proximo_gol"] = minuto_proximo
                df.at[idx, "status_proximo_gol"] = "CONCLUÍDO_GOL"
            else:
                df.at[idx, "time_proximo_gol"] = "NENHUM_GOL"
                df.at[idx, "minuto_proximo_gol"] = ""
                df.at[idx, "status_proximo_gol"] = "CONCLUÍDO_SEM_GOL"
            df.at[idx, "resultado_proximo_gol_v4"] = resultado_previsao_v4(
                df.at[idx, "previsao_v4_proximo_gol"],
                "" if not time_proximo else time_proximo,
                df.at[idx, "time_destaque"],
            )
            if str(df.at[idx, "elegivel_v41_sombra"]).upper() == "SIM":
                df.at[idx, "resultado_proximo_gol_v41"] = resultado_previsao_v4(
                    df.at[idx, "previsao_v41_proximo_gol"],
                    "" if not time_proximo else time_proximo,
                    df.at[idx, "time_destaque"],
                )
            if str(df.at[idx, "elegivel_v42_sombra"]).upper() == "SIM":
                df.at[idx, "resultado_proximo_gol_v42"] = resultado_previsao_v4(
                    df.at[idx, "previsao_v42_proximo_gol"],
                    "" if not time_proximo else time_proximo,
                    df.at[idx, "time_destaque"],
                )
            if str(df.at[idx, "elegivel_v43_sombra"]).upper() == "SIM":
                df.at[idx, "resultado_proximo_gol_v43"] = resultado_previsao_v4(
                    df.at[idx, "previsao_v43_proximo_gol"],
                    "" if not time_proximo else time_proximo,
                    df.at[idx, "time_destaque"],
                )
            if str(df.at[idx, "elegivel_v44_sombra"]).upper() == "SIM":
                df.at[idx, "resultado_proximo_gol_v44"] = resultado_previsao_v4(
                    df.at[idx, "previsao_v44_proximo_gol"],
                    "" if not time_proximo else time_proximo,
                    df.at[idx, "time_destaque"],
                )
            alterou = True
            concluidos += 1
    if alterou:
        salvar_csv_github_generico(
            APIFOOTBALL_VALIDACAO_PATH,
            df,
            "Conclui mercado próximo gol V4",
        )
    return concluidos


def verificar_integridade_experimento(registro):
    campos_obrigatorios = {
        "elegivel_v2_sombra": registro.get("elegivel_v2_sombra", ""),
        "elegivel_v3_sombra": registro.get("elegivel_v3_sombra", ""),
        "versao_experimento": registro.get("versao_experimento", ""),
        "versao_filtro_v1": registro.get("versao_filtro_v1", ""),
        "versao_filtro_v2": registro.get("versao_filtro_v2", ""),
        "versao_filtro_v3": registro.get("versao_filtro_v3", ""),
        "versao_filtro_v4": registro.get("versao_filtro_v4", ""),
        "previsao_v4_proximo_gol": registro.get(
            "previsao_v4_proximo_gol", ""
        ),
        "versao_filtro_v41": registro.get("versao_filtro_v41", ""),
        "elegivel_v41_sombra": registro.get("elegivel_v41_sombra", ""),
        "previsao_v41_proximo_gol": registro.get(
            "previsao_v41_proximo_gol", ""
        ),
        "versao_filtro_v42": registro.get("versao_filtro_v42", ""),
        "elegivel_v42_sombra": registro.get("elegivel_v42_sombra", ""),
        "previsao_v42_proximo_gol": registro.get(
            "previsao_v42_proximo_gol", ""
        ),
        "versao_filtro_v43": registro.get("versao_filtro_v43", ""),
        "elegivel_v43_sombra": registro.get("elegivel_v43_sombra", ""),
        "previsao_v43_proximo_gol": registro.get(
            "previsao_v43_proximo_gol", ""
        ),
        "versao_filtro_v44": registro.get("versao_filtro_v44", ""),
        "elegivel_v44_sombra": registro.get("elegivel_v44_sombra", ""),
        "previsao_v44_proximo_gol": registro.get(
            "previsao_v44_proximo_gol", ""
        ),
        "snapshot_alerta_original": registro.get(
            "snapshot_alerta_original", ""
        ),
    }
    faltantes = [
        nome for nome, valor in campos_obrigatorios.items()
        if str(valor).strip().lower() in {"", "nan", "none"}
    ]
    if not faltantes:
        return True
    detalhe = ", ".join(faltantes)
    log(f"Integridade V2/V3 incompleta: {detalhe}")
    enviar_alerta_telegram(
        "🚨 INTEGRIDADE V2/V3 — REGISTRO INCOMPLETO\n\n"
        f"⚽ Jogo: {registro.get('jogo', 'não identificado')}\n"
        f"🆔 Fixture: {registro.get('fixture_id', '')}\n"
        f"❌ Campos ausentes: {detalhe}\n\n"
        "O worker continuará ativo, mas este alerta deve ser conferido."
    )
    return False


def classificar_v4_proximo_gol(linha):
    minuto = int(numero_af(linha.get("minuto", 0)))
    indice = numero_af(linha.get("indice_destaque", 0))
    chutes_gol = numero_af(linha.get("novos_chutes_gol", 0))
    finalizacoes = numero_af(linha.get("novas_finalizacoes", 0))

    # O V4 é apenas observacional. Em sinais tardios, pouca produção de
    # finalizações pesa a favor de a partida terminar sem outro gol.
    if minuto >= 70 and indice < 80 and chutes_gol < 2 and finalizacoes < 4:
        return (
            "NENHUM_GOL",
            "sinal tardio; índice abaixo de 80; baixa conversão ofensiva recente",
        )
    return (
        "TIME_DESTAQUE",
        "pressão aprovada pelo V1; equipe destacada mantida como candidata",
    )


MERCADOS_PROXIMO_GOL = {
    0: [73],
    1: [84, 85],
    2: [92],
    3: [109],
    4: [112],
    5: [127],
    6: [132],
    7: [139],
    8: [140],
    9: [141],
    10: [142],
    11: [143],
    12: [163],
}


def capturar_odds_proximo_gol(linha):
    """Captura odds abertas do time destacado e de nenhum novo gol."""
    consultado_em = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fixture_id = linha.get("fixture_id")
    gols_casa, gols_fora = placar_partes_af(linha.get("placar", "0 x 0"))
    ids_mercado = MERCADOS_PROXIMO_GOL.get(gols_casa + gols_fora, [])
    if not fixture_id or not ids_mercado:
        return "", "", "", "SEM_MERCADO_MAPEADO", "", consultado_em

    partes_jogo = str(linha.get("jogo", "")).split(" x ", 1)
    casa = partes_jogo[0].strip() if partes_jogo else ""
    fora = partes_jogo[1].strip() if len(partes_jogo) > 1 else ""
    destaque = str(linha.get("time_destaque", "")).strip().casefold()
    if destaque == casa.casefold():
        opcao_destaque = "1"
        opcao_adversario = "2"
    elif destaque == fora.casefold():
        opcao_destaque = "2"
        opcao_adversario = "1"
    else:
        log(f"Odds V4: time destacado não identificado em {linha.get('jogo', '')}")
        return "", "", "", "TIME_NAO_IDENTIFICADO", "", consultado_em

    def suspenso(valor):
        return str(valor).strip().lower() in {"1", "true", "yes", "sim", "on"}

    for mercado_id in ids_mercado:
        dados, restante = apifootball_get(
            "odds/live", {"fixture": fixture_id, "bet": mercado_id}
        )
        if not isinstance(dados, dict):
            continue

        mercados = []

        def caminhar(objeto, bloqueado=False):
            if isinstance(objeto, dict):
                bloqueado_atual = bloqueado or any(
                    suspenso(objeto.get(chave, False))
                    for chave in ("suspended", "blocked", "stopped")
                )
                try:
                    id_atual = int(objeto.get("id"))
                except Exception:
                    id_atual = None
                nome = str(objeto.get("name", "") or "")
                valores = objeto.get("values")
                if (
                    id_atual == mercado_id
                    and "which team will score" in nome.lower()
                    and isinstance(valores, list)
                ):
                    mercados.append((valores, bloqueado_atual))
                for valor in objeto.values():
                    caminhar(valor, bloqueado_atual)
            elif isinstance(objeto, list):
                for item in objeto:
                    caminhar(item, bloqueado)

        caminhar(dados.get("response", []) or [])
        for valores, mercado_bloqueado in mercados:
            if mercado_bloqueado:
                continue
            opcoes = {}
            for valor in valores:
                if not isinstance(valor, dict) or suspenso(valor.get("suspended", False)):
                    continue
                nome_opcao = str(
                    valor.get("value", valor.get("name", "")) or ""
                ).strip()
                odd = numero_af(valor.get("odd", valor.get("price", 0)))
                if odd > 1:
                    opcoes[nome_opcao.casefold()] = round(odd, 3)

            odd_destaque = opcoes.get(opcao_destaque.casefold(), "")
            odd_adversario = opcoes.get(opcao_adversario.casefold(), "")
            odd_sem_gol = opcoes.get("no goal", "")
            if odd_destaque != "" or odd_adversario != "" or odd_sem_gol != "":
                log(
                    f"Odds V4: fixture {fixture_id} mercado {mercado_id} "
                    f"destaque={odd_destaque or '-'} "
                    f"adversario={odd_adversario or '-'} "
                    f"sem_gol={odd_sem_gol or '-'} "
                    f"quota {restante}"
                )
                return (
                    odd_destaque, odd_adversario, odd_sem_gol, "CAPTURADA",
                    mercado_id, consultado_em,
                )

    log(f"Odds V4: fixture {fixture_id} sem mercado aberto neste instante")
    mercados_testados = "/".join(str(item) for item in ids_mercado)
    return (
        "", "", "", "SUSPENSO_OU_INDISPONIVEL",
        mercados_testados, consultado_em,
    )


def registrar_alerta_af(linha):
    df = ler_csv_github_generico(
        APIFOOTBALL_VALIDACAO_PATH, COLUNAS_VALIDACAO_APIFOOTBALL
    )
    fixture_id = linha["fixture_id"]
    if not df.empty and (
        df["fixture_id"].astype(str).eq(str(fixture_id))
        & df["status"].astype(str).eq("ACOMPANHANDO")
    ).any():
        return False
    agora = datetime.now()
    previsao_v4, motivo_v4 = classificar_v4_proximo_gol(linha)
    ja_existe_sinal_v41 = False
    if not df.empty:
        ja_existe_sinal_v41 = (
            df["fixture_id"].astype(str).eq(str(fixture_id))
            & df["elegivel_v41_sombra"].astype(str).str.upper().eq("SIM")
        ).any()
    previsao_v41, motivo_v41, elegivel_v41 = classificar_v41_proximo_gol(
        linha, ja_existe_sinal_v41
    )
    ja_existe_sinal_v42 = False
    if not df.empty and "elegivel_v42_sombra" in df.columns:
        ja_existe_sinal_v42 = (
            df["fixture_id"].astype(str).eq(str(fixture_id))
            & df["elegivel_v42_sombra"].astype(str).str.upper().eq("SIM")
        ).any()
    previsao_v42, motivo_v42, elegivel_v42 = classificar_v42_proximo_gol(
        linha, ja_existe_sinal_v42
    )
    ja_existe_sinal_v43 = False
    if not df.empty and "elegivel_v43_sombra" in df.columns:
        ja_existe_sinal_v43 = (
            df["fixture_id"].astype(str).eq(str(fixture_id))
            & df["elegivel_v43_sombra"].astype(str).str.upper().eq("SIM")
        ).any()
    previsao_v43, motivo_v43, elegivel_v43 = classificar_v43_proximo_gol(
        linha, ja_existe_sinal_v43
    )
    ja_existe_sinal_v44 = False
    if not df.empty and "elegivel_v44_sombra" in df.columns:
        ja_existe_sinal_v44 = (
            df["fixture_id"].astype(str).eq(str(fixture_id))
            & df["elegivel_v44_sombra"].astype(str).str.upper().eq("SIM")
        ).any()
    (
        odd_destaque, odd_adversario, odd_sem_gol, status_odds,
        mercado_odds, data_hora_odds,
    ) = capturar_odds_proximo_gol(linha)
    previsao_v44, motivo_v44, elegivel_v44 = classificar_v44_proximo_gol(
        linha, odd_destaque, ja_existe_sinal_v44
    )
    odd_previsao = (
        odd_destaque if previsao_v4 == "TIME_DESTAQUE" else odd_sem_gol
    )
    odd_previsao_v41 = ""
    if elegivel_v41 == "SIM":
        odd_previsao_v41 = (
            odd_destaque
            if previsao_v41 == "TIME_DESTAQUE"
            else odd_sem_gol
        )
    odd_previsao_v42 = odd_destaque if elegivel_v42 == "SIM" else ""
    odd_previsao_v43 = odd_destaque if elegivel_v43 == "SIM" else ""
    odd_previsao_v44 = odd_destaque if elegivel_v44 == "SIM" else ""
    snapshot_alerta_original = (
        f"{agora.strftime('%Y-%m-%d %H:%M:%S')}|{fixture_id}|"
        f"{linha['minuto']}|{linha['placar']}|{linha['time_destaque']}|"
        f"{numero_af(linha['indice_destaque']):.1f}"
    )
    registro = {coluna: "" for coluna in COLUNAS_VALIDACAO_APIFOOTBALL}
    registro.update({
        "id_alerta": f"AF-{fixture_id}-{agora.strftime('%Y%m%d%H%M%S')}",
        "data_hora_alerta": agora.strftime("%Y-%m-%d %H:%M:%S"),
        "fixture_id": fixture_id,
        "jogo": linha["jogo"],
        "minuto_alerta": linha["minuto"],
        "placar_alerta": linha["placar"],
        "time_destaque": linha["time_destaque"],
        "indice_alerta": linha["indice_destaque"],
        "momento_10_min": max(linha["momento_casa"], linha["momento_fora"]),
        "corners_alerta": numero_af(linha["corners_casa"]) + numero_af(linha["corners_fora"]),
        "liga": linha.get("liga", ""),
        "nivel_pressao": linha.get("nivel_pressao", ""),
        "qualidade_coleta": linha.get("qualidade_coleta", ""),
        "dna_pressao": linha["dna_pressao"],
        "dna_score": linha["dna_score"],
        "dna_motivos": linha["dna_motivos"],
        "situacao_placar": linha["situacao_placar"],
        "novos_chutes_gol": linha.get("novos_chutes_gol", ""),
        "novos_escanteios": linha.get("novos_escanteios", ""),
        "novas_finalizacoes": linha.get("novas_finalizacoes", ""),
        "elegivel_v2_sombra": linha.get("elegivel_v2_sombra", ""),
        "motivo_v2_sombra": linha.get("motivo_v2_sombra", ""),
        "elegivel_v3_sombra": linha.get("elegivel_v3_sombra", ""),
        "motivo_v3_sombra": linha.get("motivo_v3_sombra", ""),
        "versao_experimento": VERSAO_EXPERIMENTO,
        "versao_filtro_v1": VERSAO_FILTRO_V1,
        "versao_filtro_v2": VERSAO_FILTRO_V2,
        "versao_filtro_v3": VERSAO_FILTRO_V3,
        "versao_filtro_v4": VERSAO_FILTRO_V4,
        "previsao_v4_proximo_gol": previsao_v4,
        "motivo_v4_proximo_gol": motivo_v4,
        "status_proximo_gol": "ACOMPANHANDO",
        "time_proximo_gol": "",
        "minuto_proximo_gol": "",
        "resultado_proximo_gol_v4": "PENDENTE",
        "odd_time_destaque": odd_destaque,
        "odd_adversario": odd_adversario,
        "odd_nenhum_gol": odd_sem_gol,
        "status_captura_odds_v4": status_odds,
        "mercado_odds_v4": mercado_odds,
        "data_hora_odds_v4": data_hora_odds,
        "odd_previsao_v4": odd_previsao,
        "versao_filtro_v41": VERSAO_FILTRO_V41,
        "elegivel_v41_sombra": elegivel_v41,
        "previsao_v41_proximo_gol": previsao_v41,
        "motivo_v41_proximo_gol": motivo_v41,
        "resultado_proximo_gol_v41": (
            "PENDENTE" if elegivel_v41 == "SIM" else "NÃO AVALIADO"
        ),
        "odd_previsao_v41": odd_previsao_v41,
        "versao_filtro_v42": VERSAO_FILTRO_V42,
        "elegivel_v42_sombra": elegivel_v42,
        "previsao_v42_proximo_gol": previsao_v42,
        "motivo_v42_proximo_gol": motivo_v42,
        "resultado_proximo_gol_v42": (
            "PENDENTE" if elegivel_v42 == "SIM" else "NÃO AVALIADO"
        ),
        "odd_previsao_v42": odd_previsao_v42,
        "versao_filtro_v43": VERSAO_FILTRO_V43,
        "elegivel_v43_sombra": elegivel_v43,
        "previsao_v43_proximo_gol": previsao_v43,
        "motivo_v43_proximo_gol": motivo_v43,
        "resultado_proximo_gol_v43": (
            "PENDENTE" if elegivel_v43 == "SIM" else "NÃO AVALIADO"
        ),
        "odd_previsao_v43": odd_previsao_v43,
        "versao_filtro_v44": VERSAO_FILTRO_V44,
        "elegivel_v44_sombra": elegivel_v44,
        "previsao_v44_proximo_gol": previsao_v44,
        "motivo_v44_proximo_gol": motivo_v44,
        "resultado_proximo_gol_v44": (
            "PENDENTE" if elegivel_v44 == "SIM" else "NÃO AVALIADO"
        ),
        "odd_previsao_v44": odd_previsao_v44,
        "snapshot_alerta_original": snapshot_alerta_original,
        "gol_ate_5_min": "PENDENTE", "gol_ate_10_min": "PENDENTE",
        "escanteio_ate_5_min": "PENDENTE", "escanteio_ate_10_min": "PENDENTE",
        "time_gol": "", "resultado_gol": "PENDENTE",
        "gol_time_destaque_5_min": "PENDENTE",
        "gol_time_destaque_10_min": "PENDENTE",
        "status": "ACOMPANHANDO",
    })
    verificar_integridade_experimento(registro)
    df = pd.concat([df, pd.DataFrame([registro])], ignore_index=True)
    if not salvar_csv_github_generico(
        APIFOOTBALL_VALIDACAO_PATH, df, "Registra alerta API-Football"
    ):
        enviar_alerta_telegram(
            "🚨 INTEGRIDADE V2/V3 — FALHA AO SALVAR\n\n"
            f"⚽ Jogo: {registro.get('jogo', 'não identificado')}\n"
            f"🆔 Fixture: {registro.get('fixture_id', '')}\n"
            "❌ O registro definitivo do alerta não foi salvo no GitHub.\n\n"
            "O worker continuará ativo, mas este registro precisa ser "
            "conferido no painel."
        )
        return False
    bloco_odds = ""
    if odd_destaque != "" or odd_adversario != "" or odd_sem_gol != "":
        bloco_odds = (
            "\n\n💰 ODDS OBSERVADAS NO ALERTA\n"
            f"• Time destacado: {odd_destaque or 'indisponível'}\n"
            f"• Adversário: {odd_adversario or 'indisponível'}\n"
            f"• Nenhum novo gol: {odd_sem_gol or 'indisponível'}"
        )
    else:
        log(f"Odds V4 não gravadas: {status_odds}")
    enviar_alerta_telegram(
        "🚨 PRESSÃO ALTA — API-FOOTBALL\n\n"
        f"⚽ {linha['jogo']}\n"
        f"⏱ Minuto: {int(numero_af(linha['minuto']))}'\n"
        f"📍 Placar: {linha['placar']}\n"
        f"🔥 Destaque: {linha['time_destaque']}\n"
        f"📊 Índice: {numero_af(linha['indice_destaque']):.1f}%\n"
        f"⚡ Momento recente: {max(linha['momento_casa'], linha['momento_fora']):.1f}%\n\n"
        f"🧬 DNA: {linha['dna_pressao']} ({numero_af(linha['dna_score']):.0f}/100)\n"
        f"🔎 {linha['dna_motivos']}\n"
        f"🎯 Situação: {linha['situacao_placar']}"
        f"{bloco_odds}\n\n"
        "🧪 Sinal estatístico em validação; nenhuma aposta é automática."
    )
    odd_v44_telegram = numero_af(odd_previsao_v44)
    if (
        V44_TELEGRAM_EXPERIMENTAL_ATIVO
        and elegivel_v44 == "SIM"
        and previsao_v44 == "TIME_DESTAQUE"
        and V44_ODD_MIN_TELEGRAM <= odd_v44_telegram < V44_ODD_MAX_TELEGRAM
    ):
        enviar_alerta_telegram(
            "🧪 SINAL EXPERIMENTAL V4.4 — SIMULAÇÃO\n\n"
            f"⚽ Jogo: {linha['jogo']}\n"
            f"⏱ Minuto observado: {int(numero_af(linha['minuto']))}'\n"
            f"📍 Placar: {linha['placar']}\n"
            f"🔎 Time em destaque: {linha['time_destaque']}\n"
            f"💰 Odd apenas registrada: {odd_v44_telegram:.2f}\n"
            f"📊 Índice de pressão: {numero_af(linha['indice_destaque']):.1f}%\n\n"
            "📋 Critérios: até 60 minutos, índice 70+, time vencendo "
            "e odd entre 1,31 e 1,99.\n"
            "🚫 Não realizar aposta. Uso exclusivo para validação estatística.\n"
            "Nenhuma aposta é executada automaticamente."
        )
    if (
        V41_PILOTO_TELEGRAM_ATIVO
        and elegivel_v41 == "SIM"
        and previsao_v41 == "TIME_DESTAQUE"
        and numero_af(odd_previsao_v41) > 1
    ):
        enviar_alerta_telegram(
            "🧪 PILOTO REAL V4.1 — TESTE OPERACIONAL\n\n"
            f"⚽ Jogo: {linha['jogo']}\n"
            f"⏱ Minuto capturado: {int(numero_af(linha['minuto']))}'\n"
            f"📍 Placar: {linha['placar']}\n"
            f"🔥 Mercado observado: próximo gol — {linha['time_destaque']}\n"
            f"💰 Odd capturada: {numero_af(odd_previsao_v41):.2f}\n"
            f"📊 Índice de pressão: {numero_af(linha['indice_destaque']):.1f}%\n\n"
            "💵 Stake máxima desta fase: R$ 1,00\n"
            "⚠️ Confirme manualmente se o mercado e a odd continuam abertos.\n"
            "🚫 Sem martingale, sem aposta automática e sem garantia de lucro.\n\n"
            "Este aviso integra um microteste de execução com amostra ainda pequena."
        )
    return True


def rastreamento_ativo_af(df, fixture_id):
    if df.empty or fixture_id is None:
        return None
    historico = df[df["fixture_id"].astype(str).eq(str(fixture_id))].copy()
    if historico.empty:
        return None
    for coluna in [
        "rastreamento_id", "rastreamento_origem_minuto", "rastreamento_etapa",
    ]:
        if coluna not in historico.columns:
            historico[coluna] = ""
    historico["minuto_ordem"] = pd.to_numeric(
        historico["minuto"], errors="coerce"
    )
    historico["data_ordem"] = pd.to_datetime(
        historico["data_hora"], errors="coerce"
    )
    historico = historico.sort_values(["minuto_ordem", "data_ordem"])
    ultimo = historico.iloc[-1]
    etapa = str(ultimo["rastreamento_etapa"]).strip().upper()
    identificador = str(ultimo["rastreamento_id"]).strip()
    if not identificador or identificador.lower() in {"nan", "none"}:
        return None
    if etapa not in {"AGUARDANDO_5", "AGUARDANDO_10"}:
        return None
    return {
        "id": identificador,
        "origem_minuto": int(numero_af(ultimo["rastreamento_origem_minuto"])),
        "etapa": etapa,
    }


def origem_rastreamento_af(df, rastreamento_id):
    if df.empty or not rastreamento_id:
        return None
    historico = df[
        df["rastreamento_id"].astype(str).eq(str(rastreamento_id))
    ].copy()
    if historico.empty:
        return None
    historico["minuto_ordem"] = pd.to_numeric(
        historico["minuto"], errors="coerce"
    )
    historico["data_ordem"] = pd.to_datetime(
        historico["data_hora"], errors="coerce"
    )
    return historico.sort_values(["minuto_ordem", "data_ordem"]).iloc[0]


def total_gols_af(placar):
    try:
        partes = str(placar).lower().replace("×", "x").replace("-", "x").split("x")
        if len(partes) != 2:
            return None
        return int(numero_af(partes[0])) + int(numero_af(partes[1]))
    except Exception:
        return None


def calcular_curva_pressao_af(origem, linha):
    if origem is None:
        return "INICIADA", 0.0
    indice_origem = numero_af(origem.get("indice_destaque"))
    indice_atual = numero_af(linha.get("indice_destaque"))
    variacao = round(indice_atual - indice_origem, 1)
    gols_origem = total_gols_af(origem.get("placar"))
    gols_atual = total_gols_af(linha.get("placar"))
    if gols_origem is not None and gols_atual is not None and gols_atual > gols_origem:
        return "⚽ GOL APÓS O SINAL", variacao
    if str(origem.get("time_destaque", "")) != str(linha.get("time_destaque", "")):
        return "🔄 PRESSÃO INVERTEU", variacao
    if variacao >= 10:
        return "🚀 ACELERANDO", variacao
    if str(linha.get("nivel_pressao", "")).upper() == "ALTA" and variacao >= -5:
        return "🔥 FORTE SUSTENTADA", variacao
    if -5 < variacao < 5:
        return "⚖️ ESTÁVEL", variacao
    if variacao <= -10:
        return "📉 PERDEU FORÇA", variacao
    return "〰️ OSCILANDO", variacao


def confirmacao_telegram_ja_enviada_af(df, rastreamento_id):
    if df.empty or not rastreamento_id or "confirmacao_telegram_enviada" not in df.columns:
        return False
    mascara = df["rastreamento_id"].astype(str).eq(str(rastreamento_id))
    return df.loc[mascara, "confirmacao_telegram_enviada"].astype(str).str.upper().eq("SIM").any()


def candidato_rastreamento_af(linha):
    nivel = str(linha.get("nivel_pressao", "")).strip().upper()
    minuto = int(numero_af(linha.get("minuto"), -1))
    indice = numero_af(linha.get("indice_destaque"))
    dna_score = numero_af(linha.get("dna_score"))
    dna = str(linha.get("dna_pressao", "")).strip().upper()
    if nivel == "ALTA":
        return True
    return (
        nivel in {"MODERADA", "COLETANDO"}
        and 10 <= minuto <= 80
        and (indice >= 60 or dna_score >= 50 or dna in {"PERIGOSA", "DESESPERADA"})
    )


def ha_rastreamento_pendente_af(df, fixture_ids_ativos):
    return any(
        rastreamento_ativo_af(df, fixture_id) is not None
        for fixture_id in fixture_ids_ativos
    )


def priorizar_jogos_apifootball(jogos, df):
    """Ordena candidatos usando apenas dados já disponíveis, sem nova chamada."""
    candidatos = []
    for jogo in jogos:
        fixture = jogo.get("fixture", {}) or {}
        fixture_id = fixture.get("id")
        minuto = int(numero_af((fixture.get("status", {}) or {}).get("elapsed"), -1))
        liga = str((jogo.get("league", {}) or {}).get("name", "")).strip()
        gols = jogo.get("goals", {}) or {}
        total_gols = (
            int(numero_af(gols.get("home", 0)))
            + int(numero_af(gols.get("away", 0)))
        )
        pontos = 0.0
        motivos = []

        rastreamento = rastreamento_ativo_af(df, fixture_id)
        if rastreamento:
            pontos += 300
            etapa = rastreamento["etapa"].replace("_", " ").lower()
            motivos.append(f"confirmação prioritária {etapa}")

        historico_fixture = pd.DataFrame()
        if not df.empty and fixture_id is not None:
            historico_fixture = df[
                df["fixture_id"].astype(str).eq(str(fixture_id))
            ].copy()
        if not historico_fixture.empty:
            minutos_anteriores = pd.to_numeric(
                historico_fixture["minuto"], errors="coerce"
            ).dropna()
            if not minutos_anteriores.empty:
                delta = minuto - int(minutos_anteriores.max())
                if 2 <= delta <= 15:
                    pontos += 100
                    motivos.append(f"continuidade de janela ({delta} min)")
                elif delta <= 1:
                    pontos -= 15
                    motivos.append("snapshot recente demais")
                elif delta > 15:
                    pontos += 5
                    motivos.append("histórico existente, janela reiniciada")

        if 10 <= minuto <= 75:
            pontos += 25
            motivos.append("minuto útil")
        elif 76 <= minuto <= 85:
            pontos += 10
            motivos.append("reta final")
        elif minuto > 85:
            pontos -= 10
            motivos.append("tempo restante reduzido")

        # O Pré-gol V2 acompanha o primeiro time a marcar durante toda a
        # partida. Jogos ainda em 0 x 0 precisam permanecer no radar mesmo na
        # reta final, quando as odds tendem a subir e o seletor antigo reduzia
        # sua prioridade apenas por causa do minuto.
        if total_gols == 0:
            pontos += 80
            motivos.append("Pré-gol V2: placar 0 x 0")
            if minuto >= 76:
                pontos += 25
                motivos.append("Pré-gol V2: oportunidade tardia")

        historico_liga = pd.DataFrame()
        if not df.empty and liga:
            historico_liga = df[df["liga"].astype(str).eq(liga)].copy()
        if historico_liga.empty:
            pontos += 8
            motivos.append("liga em exploração")
        else:
            qualidade = historico_liga["qualidade_coleta"].astype(str).str.upper()
            taxa_alta = qualidade.eq("ALTA").mean()
            bonus_qualidade = taxa_alta * 30
            pontos += bonus_qualidade
            motivos.append(f"dados ALTA históricos {taxa_alta * 100:.0f}%")
            pontos += min(10, len(historico_liga)) * 0.5

        candidatos.append((
            round(pontos, 1),
            "; ".join(motivos) or "sem prioridade específica",
            jogo,
        ))

    candidatos.sort(key=lambda item: item[0], reverse=True)
    return candidatos


def processar_jogo_af(jogo, df, restante, prioridade=0.0, motivo_prioridade=""):
    fixture = jogo.get("fixture", {}) or {}
    fixture_id = fixture.get("id")
    minuto = (fixture.get("status", {}) or {}).get("elapsed")
    if fixture_id is None or minuto is None:
        return df, restante, False
    rastreamento = rastreamento_ativo_af(df, fixture_id)
    stats_resp, restante_stats = apifootball_get(
        "fixtures/statistics", {"fixture": fixture_id}
    )
    if stats_resp is None:
        return df, restante_stats, False
    stats = extrair_stats_apifootball(stats_resp)
    times = jogo.get("teams", {}) or {}
    casa = (times.get("home", {}) or {}).get("name", "Casa")
    fora = (times.get("away", {}) or {}).get("name", "Visitante")
    goals = jogo.get("goals", {}) or {}
    league = jogo.get("league", {}) or {}
    campos = {
        "posse_casa": stat_af(stats, "home", ["Ball Possession"]),
        "posse_fora": stat_af(stats, "away", ["Ball Possession"]),
        "corners_casa": stat_af(stats, "home", ["Corner Kicks"]),
        "corners_fora": stat_af(stats, "away", ["Corner Kicks"]),
        "chutes_gol_casa": stat_af(stats, "home", ["Shots on Goal"]),
        "chutes_gol_fora": stat_af(stats, "away", ["Shots on Goal"]),
        "chutes_total_casa": stat_af(stats, "home", ["Total Shots"]),
        "chutes_total_fora": stat_af(stats, "away", ["Total Shots"]),
        "amarelos_casa": stat_af(stats, "home", ["Yellow Cards"]),
        "amarelos_fora": stat_af(stats, "away", ["Yellow Cards"]),
        "vermelhos_casa": stat_af(stats, "home", ["Red Cards"]),
        "vermelhos_fora": stat_af(stats, "away", ["Red Cards"]),
    }
    essenciais = [campos[x] for x in (
        "posse_casa", "posse_fora", "corners_casa", "corners_fora",
        "chutes_gol_casa", "chutes_gol_fora"
    )]
    cobertura = sum(x is not None for x in essenciais) / len(essenciais) * 100
    qualidade = "ALTA" if cobertura >= 83 else "MEDIA" if cobertura >= 50 else "INSUFICIENTE"
    numericos = {chave: numero_af(valor) for chave, valor in campos.items()}
    indice_h, indice_a = indices_apifootball(numericos)
    base = {**numericos, "minuto": minuto}
    anterior = ultimo_snapshot_af(df, fixture_id, minuto)
    momento_h, momento_a, tem_janela = momento_apifootball(base, anterior)
    combinado_h, combinado_a = combinar_indices(indice_h, indice_a, momento_h, momento_a)
    nivel, dominante = classificar_pressao_live(
        combinado_h, combinado_a, momento_h, momento_a, casa, fora
    )
    if not tem_janela or qualidade == "INSUFICIENTE":
        nivel = "COLETANDO"
    # Um gol é resultado, não evidência de que outro gol virá. Bloqueamos o
    # sinal por três minutos e deixamos a janela ofensiva recomeçar.
    ultimo_gol_af = None
    for evento in jogo.get("events", []) or []:
        tipo_evento = str(evento.get("type", "")).strip().lower()
        if tipo_evento != "goal":
            continue
        try:
            minuto_evento = int((evento.get("time", {}) or {}).get("elapsed"))
            if minuto_evento <= int(minuto):
                ultimo_gol_af = max(ultimo_gol_af or minuto_evento, minuto_evento)
        except (TypeError, ValueError):
            pass
    if ultimo_gol_af is None and anterior is not None:
        try:
            gols_antes = sum(
                int(numero_af(x)) for x in str(anterior.get("placar", "0 x 0")).split(" x ")
            )
            gols_agora = int(numero_af(goals.get("home"))) + int(numero_af(goals.get("away")))
            if gols_agora > gols_antes:
                ultimo_gol_af = int(minuto)
        except Exception:
            pass
    if ultimo_gol_af is not None and 0 <= int(minuto) - ultimo_gol_af <= 3:
        nivel = "PÓS_GOL"
    lado_destaque = "casa" if combinado_h >= combinado_a else "fora"
    (
        dna_tipo,
        dna_score,
        dna_motivos,
        acoes_recentes,
        situacao_placar,
        novos_chutes_gol,
        novos_escanteios,
        novas_finalizacoes,
    ) = (
        diagnosticar_dna_pressao(
            base,
            anterior,
            lado_destaque,
            int(minuto),
            int(numero_af(goals.get("home"))),
            int(numero_af(goals.get("away"))),
        )
    )
    motivos_bloqueio = []
    if not tem_janela:
        motivos_bloqueio.append("sem janela recente válida")
    if qualidade != "ALTA":
        motivos_bloqueio.append("qualidade dos dados abaixo de ALTA")
    if nivel != "ALTA":
        motivos_bloqueio.append(f"pressão geral {nivel}")
    if dna_tipo != "PERIGOSA":
        motivos_bloqueio.append(f"DNA {dna_tipo}")
    if numero_af(dna_score) < 60:
        motivos_bloqueio.append("DNA score abaixo de 60")
    elegivel_telegram = not motivos_bloqueio

    # O V2 é apenas uma experiência silenciosa. Ele reaproveita a mesma
    # leitura do filtro atual e acrescenta continuidade ofensiva: pelo menos
    # quatro novas finalizações na janela. Nunca envia mensagens ao Telegram.
    motivos_v2 = list(motivos_bloqueio)
    if numero_af(novas_finalizacoes) < 4:
        motivos_v2.append("menos de 4 novas finalizações")
    elegivel_v2_sombra = not motivos_v2

    # O V3 Premium também é apenas uma experiência silenciosa. Entre os
    # casos já aprovados pelo V1, aceita o padrão histórico mais promissor:
    # minuto até 60 com índice ao menos 80, ou dois novos escanteios.
    criterio_indice_v3 = (
        int(minuto) <= 60 and max(combinado_h, combinado_a) >= 80
    )
    criterio_escanteios_v3 = numero_af(novos_escanteios) >= 2
    motivos_v3 = list(motivos_bloqueio)
    if not (criterio_indice_v3 or criterio_escanteios_v3):
        motivos_v3.append(
            "não cumpriu minuto até 60 com índice 80+ nem 2 novos escanteios"
        )
    elegivel_v3_sombra = not motivos_v3
    linha = {
        "data_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "fixture_id": fixture_id, "liga": league.get("name", ""),
        "pais": league.get("country", ""), "jogo": f"{casa} x {fora}",
        "minuto": int(minuto),
        "placar": f"{goals.get('home', 0)} x {goals.get('away', 0)}",
        "status": (fixture.get("status", {}) or {}).get("short", ""),
        **campos, "qualidade_coleta": qualidade,
        "quota_restante": restante_stats if restante_stats >= 0 else restante,
        "indice_casa": combinado_h, "indice_fora": combinado_a,
        "momento_casa": momento_h, "momento_fora": momento_a,
        "nivel_pressao": nivel, "time_destaque": dominante,
        "indice_destaque": max(combinado_h, combinado_a),
        "diferenca": round(abs(combinado_h - combinado_a), 1),
        "dna_pressao": dna_tipo,
        "dna_score": dna_score,
        "dna_motivos": dna_motivos,
        "acoes_recentes_destaque": acoes_recentes,
        "novos_chutes_gol": novos_chutes_gol,
        "novos_escanteios": novos_escanteios,
        "novas_finalizacoes": novas_finalizacoes,
        "situacao_placar": situacao_placar,
        "elegivel_telegram": "SIM" if elegivel_telegram else "NÃO",
        "motivo_bloqueio": "; ".join(motivos_bloqueio),
        "elegivel_v2_sombra": "SIM" if elegivel_v2_sombra else "NÃO",
        "motivo_v2_sombra": "; ".join(motivos_v2),
        "elegivel_v3_sombra": "SIM" if elegivel_v3_sombra else "NÃO",
        "motivo_v3_sombra": "; ".join(motivos_v3),
        "prioridade_coleta": prioridade,
        "motivo_prioridade": motivo_prioridade,
        "rastreamento_id": "",
        "rastreamento_origem_minuto": "",
        "rastreamento_etapa": "",
        "curva_pressao": "",
        "variacao_indice": "",
        "confirmacao_telegram_enviada": "NÃO",
    }
    origem_rastreamento = None
    delta_confirmacao = 0
    if rastreamento:
        origem_minuto = rastreamento["origem_minuto"]
        delta_confirmacao = int(minuto) - origem_minuto
        linha["rastreamento_id"] = rastreamento["id"]
        linha["rastreamento_origem_minuto"] = origem_minuto
        origem_rastreamento = origem_rastreamento_af(df, rastreamento["id"])
        if delta_confirmacao >= 10:
            linha["rastreamento_etapa"] = "CONCLUÍDO"
        elif delta_confirmacao >= 5:
            linha["rastreamento_etapa"] = "AGUARDANDO_10"
        else:
            linha["rastreamento_etapa"] = "AGUARDANDO_5"
    elif candidato_rastreamento_af(linha):
        linha["rastreamento_id"] = (
            f"AFQ-{fixture_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        )
        linha["rastreamento_origem_minuto"] = int(minuto)
        linha["rastreamento_etapa"] = "AGUARDANDO_5"
        log(
            f"API-Football confirmação iniciada: {linha['jogo']} "
            f"no minuto {int(minuto)}"
        )
    linha["curva_pressao"], linha["variacao_indice"] = (
        calcular_curva_pressao_af(origem_rastreamento, linha)
    )

    if (
        origem_rastreamento is not None
        and delta_confirmacao >= 5
        and str(origem_rastreamento.get("elegivel_telegram", "")).upper() == "SIM"
        and not confirmacao_telegram_ja_enviada_af(df, linha["rastreamento_id"])
    ):
        mensagem_curva = (
            "📈 ATUALIZAÇÃO DA PRESSÃO — API-FOOTBALL\n\n"
            f"⚽ {linha['jogo']}\n"
            f"⏱ Minuto: {int(minuto)}'\n"
            f"📍 Placar: {linha['placar']}\n"
            f"🔥 Destaque: {linha['time_destaque']}\n"
            f"📊 Curva: {linha['curva_pressao']}\n"
            f"↕️ Variação do índice: {numero_af(linha['variacao_indice']):+.1f}\n\n"
            "🧪 Confirmação estatística; nenhuma aposta é automática."
        )
        if enviar_alerta_telegram(mensagem_curva):
            linha["confirmacao_telegram_enviada"] = "SIM"
    elegivel_anterior = (
        str(anterior.get("elegivel_telegram", "")).strip().upper() == "SIM"
        if anterior else False
    )
    atualizar_validacao_af(linha)
    atualizar_validacao_pre_gol(linha)
    registrar_pre_gol(linha)
    atualizar_validacao_pre_gol_v2(linha)
    registrar_pre_gol_v2(linha, anterior)
    mascara = (
        df["fixture_id"].astype(str).eq(str(fixture_id))
        & pd.to_numeric(df["minuto"], errors="coerce").eq(int(minuto))
    ) if not df.empty else pd.Series(dtype=bool)
    if not df.empty and mascara.any():
        idx = df.index[mascara][-1]
        for chave, valor in linha.items():
            df.at[idx, chave] = valor
    else:
        df = pd.concat([df, pd.DataFrame([linha])], ignore_index=True)
    if elegivel_telegram and not elegivel_anterior:
        registrar_alerta_af(linha)
    elif nivel == "ALTA" and not elegivel_telegram:
        log(
            "API-Football: pressão ALTA registrada para estudo, "
            f"mas Telegram bloqueado ({linha['motivo_bloqueio']})"
        )
    log(
        f"API-Football: {linha['jogo']} min {minuto} • "
        f"pressão {nivel} • DNA {dna_tipo} • dados {qualidade} • "
        f"quota {linha['quota_restante']} • "
        f"V2 sombra {'APROVADO' if elegivel_v2_sombra else 'bloqueado'} • "
        f"V3 Premium {'APROVADO' if elegivel_v3_sombra else 'bloqueado'} • "
        f"confirmação {linha['rastreamento_etapa'] or 'inativa'} • "
        f"curva {linha['curva_pressao'] or 'sem leitura'}"
    )
    return df, linha["quota_restante"], True


def ciclo_apifootball():
    if not APIFOOTBALL_ATIVA or not APIFOOTBALL_KEY:
        return APIFOOTBALL_INTERVALO_SEGUNDOS
    if time.time() < APIFOOTBALL_PAUSADA_ATE:
        restante_pausa = max(1, int(APIFOOTBALL_PAUSADA_ATE - time.time()))
        log(
            "API-Football: pausa automática de segurança ativa por mais "
            f"{restante_pausa // 60} minuto(s)"
        )
        return min(APIFOOTBALL_INTERVALO_SEGUNDOS, restante_pausa)
    dados, restante = apifootball_get("fixtures", {"live": "all"})
    if dados is None:
        sentinela_registrar(
            "api_football", False, "A consulta de jogos ao vivo não respondeu."
        )
        return APIFOOTBALL_INTERVALO_SEGUNDOS
    sentinela_registrar(
        "api_football", True, "Consulta de jogos ao vivo concluída."
    )
    sentinela_verificar_cota(restante)
    nivel_escudo, limite_jogos, intervalo_escudo = perfil_escudo_cota(restante)
    avisar_escudo_cota(
        nivel_escudo, restante, limite_jogos, intervalo_escudo
    )
    if nivel_escudo != "NORMAL":
        log(
            f"API-Football: escudo {nivel_escudo} • quota {restante} • "
            f"máximo {limite_jogos} jogo(s) • intervalo {intervalo_escudo}s"
        )
    jogos = dados.get("response", []) or []
    if APIFOOTBALL_LIGAS:
        jogos = [
            jogo for jogo in jogos
            if str((jogo.get("league", {}) or {}).get("id")) in APIFOOTBALL_LIGAS
        ]
    if restante >= 0 and restante <= APIFOOTBALL_RESERVA_DIA:
        log(f"API-Football: reserva diária atingida ({restante} restantes)")
        return intervalo_escudo
    if not jogos:
        log(f"API-Football: 0 jogos ao vivo • quota restante {restante}")
        v4_concluidos = finalizar_v4_partidas_encerradas_af(set())
        if v4_concluidos:
            log(
                f"V4 próximo gol: {v4_concluidos} registro(s) concluído(s) "
                "mesmo sem outros jogos ao vivo"
            )
        pre_gol_v2_concluidos = finalizar_pre_gol_v2_partidas_encerradas(set())
        if pre_gol_v2_concluidos:
            log(
                f"Pré-gol V2: {pre_gol_v2_concluidos} registro(s) "
                "concluído(s) mesmo sem jogos ao vivo"
            )
        return max(APIFOOTBALL_INTERVALO_SEGUNDOS, intervalo_escudo)
    df = ler_csv_github_generico(APIFOOTBALL_PATH, COLUNAS_APIFOOTBALL)
    processados = 0
    candidatos = priorizar_jogos_apifootball(jogos, df)
    selecionados = candidatos[:max(0, limite_jogos)]
    for prioridade, motivo_prioridade, jogo in selecionados:
        if restante >= 0 and restante <= APIFOOTBALL_RESERVA_DIA:
            break
        try:
            fixture_nome = (
                f"{((jogo.get('teams', {}) or {}).get('home', {}) or {}).get('name', 'Casa')} x "
                f"{((jogo.get('teams', {}) or {}).get('away', {}) or {}).get('name', 'Visitante')}"
            )
            log(
                f"API-Football radar: {fixture_nome} • prioridade {prioridade:.1f} • "
                f"{motivo_prioridade}"
            )
            df, restante, mudou = processar_jogo_af(
                jogo, df, restante, prioridade, motivo_prioridade
            )
            processados += int(mudou)
        except Exception as exc:
            log(f"API-Football erro em fixture: {exc}")
    ok = salvar_csv_github_generico(
        APIFOOTBALL_PATH, df, "Atualiza pressão API-Football"
    )
    sentinela_registrar(
        "github", ok, "Persistência do monitoramento da API-Football."
    )
    log(
        f"API-Football: {len(jogos)} ao vivo • {processados} processados • "
        f"GitHub {'OK' if ok else 'FALHOU'}"
    )
    fixture_ids_ativos = {
        (jogo.get("fixture", {}) or {}).get("id") for jogo in jogos
    }
    v4_concluidos = finalizar_v4_partidas_encerradas_af(fixture_ids_ativos)
    if v4_concluidos:
        log(
            f"V4 próximo gol: {v4_concluidos} registro(s) concluído(s) "
            "após o encerramento da partida"
        )
    pre_gol_v2_concluidos = finalizar_pre_gol_v2_partidas_encerradas(
        fixture_ids_ativos
    )
    if pre_gol_v2_concluidos:
        log(
            f"Pré-gol V2: {pre_gol_v2_concluidos} registro(s) concluído(s) "
            "após o encerramento da partida"
        )
    if ha_rastreamento_pendente_af(df, fixture_ids_ativos):
        log(
            "API-Football: confirmação pendente; próxima leitura em "
            f"{max(APIFOOTBALL_CONFIRMACAO_SEGUNDOS, intervalo_escudo)} segundos"
        )
        return max(APIFOOTBALL_CONFIRMACAO_SEGUNDOS, intervalo_escudo)
    return max(APIFOOTBALL_INTERVALO_SEGUNDOS, intervalo_escudo)


def identificar_times(jogo):
    casa, visitante = "Casa", "Visitante"
    ids = {"home": None, "away": None}
    nomes = {}

    for p in jogo.get("participants", []) or []:
        pid = p.get("id")
        nome = p.get("name", "Time")
        nomes[pid] = nome
        local = (p.get("meta", {}) or {}).get("location")
        if local == "home":
            casa, ids["home"] = nome, pid
        elif local == "away":
            visitante, ids["away"] = nome, pid

    return casa, visitante, ids, nomes

def placar_atual(jogo):
    gh = ga = 0
    for placar in jogo.get("scores", []) or []:
        if placar.get("description") != "CURRENT":
            continue
        score = placar.get("score", {}) or {}
        lado = score.get("participant")
        if lado == "home":
            gh = score.get("goals", 0)
        elif lado == "away":
            ga = score.get("goals", 0)
    return gh, ga

def ler_estatisticas(jogo, ids):
    campos = ["possession", "corners", "dribbles", "yellow", "red"]
    dados = {
        "home": {c: 0 for c in campos},
        "away": {c: 0 for c in campos},
        "_presentes": {
            "home": {c: False for c in campos},
            "away": {c: False for c in campos},
        },
    }

    for item in jogo.get("statistics", []) or []:
        pid = item.get("participant_id")
        if pid == ids["home"]:
            lado = "home"
        elif pid == ids["away"]:
            lado = "away"
        else:
            continue

        tipo = str((item.get("type", {}) or {}).get("name", "")).strip().lower()
        bruto = (item.get("data", {}) or {}).get("value", None)
        if bruto is None:
            continue
        try:
            valor = float(bruto)
        except (TypeError, ValueError):
            continue

        if "corner" in tipo or "escanteio" in tipo:
            dados[lado]["corners"] = valor
            dados["_presentes"][lado]["corners"] = True
        elif "possession" in tipo or "posse" in tipo:
            dados[lado]["possession"] = valor
            dados["_presentes"][lado]["possession"] = True
        elif "successful dribble" in tipo or "drible" in tipo:
            dados[lado]["dribbles"] = valor
            dados["_presentes"][lado]["dribbles"] = True
        elif (
            "yellowred" in tipo or "yellow-red" in tipo
            or "redcard" in tipo or "red card" in tipo
            or "cartÃ£o vermelho" in tipo
        ):
            dados[lado]["red"] += valor
            dados["_presentes"][lado]["red"] = True
        elif (
            "yellowcard" in tipo or "yellow card" in tipo
            or "cartÃ£o amarelo" in tipo
        ):
            dados[lado]["yellow"] = valor
            dados["_presentes"][lado]["yellow"] = True

    return dados

def avaliar_qualidade_dados(jogo, stats, minuto):
    presentes = stats.get("_presentes", {})
    essenciais = ["possession", "corners", "dribbles"]
    total = len(essenciais) * 2
    encontrados = sum(
        1
        for lado in ["home", "away"]
        for campo in essenciais
        if presentes.get(lado, {}).get(campo, False)
    )
    cobertura = encontrados / total * 100 if total else 0.0
    faltantes = [
        f"{lado}.{campo}"
        for lado in ["home", "away"]
        for campo in essenciais
        if not presentes.get(lado, {}).get(campo, False)
    ]
    eventos = jogo.get("events", []) or []

    if minuto is None:
        nivel = "INSUFICIENTE"
    elif cobertura >= 83:
        nivel = "ALTA"
    elif cobertura >= 50:
        nivel = "MÃ‰DIA"
    else:
        nivel = "INSUFICIENTE"

    return {
        "nivel": nivel,
        "cobertura": round(cobertura, 1),
        "faltantes": faltantes,
        "quantidade_eventos": len(eventos),
    }

def participacao(a, b):
    total = a + b
    return 50.0 if total <= 0 else (a / total) * 100

def calcular_indice(home, away):
    posse_h = participacao(home["possession"], away["possession"])
    posse_a = 100 - posse_h
    corners_h = participacao(home["corners"], away["corners"])
    corners_a = 100 - corners_h
    dribles_h = participacao(home["dribbles"], away["dribbles"])
    dribles_a = 100 - dribles_h

    disciplina_h = max(0, 100 - home["yellow"] * 2 - home["red"] * 12)
    disciplina_a = max(0, 100 - away["yellow"] * 2 - away["red"] * 12)

    bruto_h = posse_h * 0.35 + corners_h * 0.35 + dribles_h * 0.20 + disciplina_h * 0.10
    bruto_a = posse_a * 0.35 + corners_a * 0.35 + dribles_a * 0.20 + disciplina_a * 0.10

    total = bruto_h + bruto_a
    if total <= 0:
        return 50.0, 50.0

    ih = (bruto_h / total) * 100
    return round(ih, 1), round(100 - ih, 1)

def preparar_eventos(jogo, nomes_por_id):
    linhas = []
    for evento in jogo.get("events", []) or []:
        minuto = evento.get("minute", 0) or 0
        pid = evento.get("participant_id")
        time_nome = nomes_por_id.get(pid, "Sem time")
        tipo = (
            (evento.get("type", {}) or {}).get("name")
            if isinstance(evento.get("type"), dict)
            else None
        )
        if not tipo:
            tipo = evento.get("addition", "Evento")
        linhas.append({"minuto_num": minuto, "Time": time_nome, "Evento": tipo})
    linhas.sort(key=lambda x: x["minuto_num"])
    return linhas


def fixture_sportmonks_encerrado(jogo):
    estado = jogo.get("state", {}) or {}
    texto = " ".join(
        str(estado.get(campo, ""))
        for campo in ("name", "short_name", "developer_name", "state")
    ).strip().lower()
    termos = (
        "finished", "full time", "fulltime", "after penalties",
        "after extra time", "ended", "finalizado", "ft", "aet", "pen",
    )
    palavras = set(texto.replace("-", " ").split())
    return any(termo in texto for termo in termos[:-3]) or bool(
        palavras.intersection({"ft", "aet", "pen"})
    )


def idade_alerta_horas(valor):
    try:
        horario = pd.to_datetime(valor, errors="coerce")
        if pd.isna(horario):
            return 0.0
        agora = pd.Timestamp.now(tz="UTC")
        if horario.tzinfo is None:
            horario = horario.tz_localize("UTC")
        else:
            horario = horario.tz_convert("UTC")
        return max(0.0, (agora - horario).total_seconds() / 3600)
    except Exception:
        return 0.0


def encerrar_campos_corner_sem_dados(df, idx):
    for coluna in (
        "escanteio_ate_5_min", "escanteio_ate_10_min",
        "escanteio_time_destaque_5_min", "escanteio_time_destaque_10_min",
    ):
        if coluna in df.columns and str(df.at[idx, coluna]).strip() == "PENDENTE":
            df.at[idx, coluna] = "NÃO AVALIADO"


def revisar_validacoes_pendentes_worker():
    df = ler_validacoes_github()

    if df.empty:
        return False

    colunas_texto = [
        "gol_ate_5_min",
        "gol_ate_10_min",
        "time_gol",
        "resultado_gol",
        "gol_time_destaque_5_min",
        "gol_time_destaque_10_min",
        "status",
    ]

    for coluna in colunas_texto:
        if coluna in df.columns:
            df[coluna] = df[coluna].astype("object")

    pendentes = df.index[
        df["status"].astype(str) == "ACOMPANHANDO"
    ].tolist()

    if not pendentes:
        return False

    alterou = False
    cache_jogos = {}

    for idx in pendentes:
        try:
            fixture_id = int(
                float(df.at[idx, "fixture_id"])
            )

            minuto_alerta = int(
                float(df.at[idx, "minuto_alerta"])
            )

            time_destaque = str(
                df.at[idx, "time_destaque"]
            )

            if fixture_id not in cache_jogos:
                cache_jogos[fixture_id] = buscar_fixture(
                    fixture_id
                )

            jogo = cache_jogos[fixture_id]

            if not jogo:
                if idade_alerta_horas(df.at[idx, "data_hora_alerta"]) >= 6:
                    df.at[idx, "status"] = "DADOS_INDISPONIVEIS"
                    df.at[idx, "resultado_gol"] = "NÃO AVALIADO"
                    for coluna in (
                        "gol_ate_5_min", "gol_ate_10_min",
                        "gol_time_destaque_5_min", "gol_time_destaque_10_min",
                    ):
                        df.at[idx, coluna] = "NÃO AVALIADO"
                    encerrar_campos_corner_sem_dados(df, idx)
                    alterou = True
                continue

            casa, visitante, ids, nomes = identificar_times(jogo)

            eventos = preparar_eventos(
                jogo,
                nomes
            )

            minuto_atual = minuto_estimado(jogo)
            encerrado = fixture_sportmonks_encerrado(jogo)
            if encerrado:
                minuto_atual = max(90, minuto_atual or 0)

            gols_depois = []

            for evento in eventos:
                nome = str(
                    evento.get("Evento", "")
                ).lower()

                if "goal" not in nome:
                    continue

                try:
                    minuto_evento = int(
                        evento.get(
                            "minuto_num",
                            0
                        ) or 0
                    )
                except Exception:
                    continue

                if (
                    minuto_alerta
                    < minuto_evento
                    <= minuto_alerta + 10
                ):
                    gols_depois.append(evento)

            gols_depois.sort(
                key=lambda e: int(
                    e.get(
                        "minuto_num",
                        999
                    ) or 999
                )
            )

            if gols_depois:
                primeiro_gol = gols_depois[0]

                minuto_gol = int(
                    primeiro_gol.get(
                        "minuto_num",
                        0
                    )
                )

                time_gol = str(
                    primeiro_gol.get(
                        "Time",
                        ""
                    )
                )

                delta = (
                    minuto_gol
                    - minuto_alerta
                )

                marcou_destaque = (
                    time_gol
                    == time_destaque
                )

                df.at[idx, "time_gol"] = time_gol
                df.at[idx, "minuto_gol"] = minuto_gol
                df.at[idx, "minutos_apos_alerta"] = delta

                df.at[idx, "resultado_gol"] = (
                    "TIME_DESTAQUE"
                    if marcou_destaque
                    else "ADVERSARIO"
                )

                if delta <= 5:
                    df.at[idx, "gol_ate_5_min"] = "SIM"
                    df.at[idx, "gol_time_destaque_5_min"] = (
                        "SIM"
                        if marcou_destaque
                        else "NÃO"
                    )
                else:
                    df.at[idx, "gol_ate_5_min"] = "NÃO"
                    df.at[idx, "gol_time_destaque_5_min"] = "NÃO"

                df.at[idx, "gol_ate_10_min"] = "SIM"

                df.at[idx, "gol_time_destaque_10_min"] = (
                    "SIM"
                    if marcou_destaque
                    else "NÃO"
                )

                df.at[idx, "status"] = "ENCERRADO_COM_GOL"
                encerrar_campos_corner_sem_dados(df, idx)

                alterou = True

            elif (
                minuto_atual is not None
                and minuto_atual >= minuto_alerta + 10
            ):
                df.at[idx, "gol_ate_5_min"] = "NÃO"
                df.at[idx, "gol_ate_10_min"] = "NÃO"
                df.at[idx, "gol_time_destaque_5_min"] = "NÃO"
                df.at[idx, "gol_time_destaque_10_min"] = "NÃO"
                df.at[idx, "resultado_gol"] = "SEM_GOL"
                df.at[idx, "status"] = "ENCERRADO_SEM_GOL"
                encerrar_campos_corner_sem_dados(df, idx)

                alterou = True

        except Exception as erro:
            log(
                f"Erro ao revisar validação pendente "
                f"{idx}: {erro}"
            )

    if alterou:
        ok = salvar_validacoes_github(df)

        log(
            "Validações pendentes: "
            + ("atualizadas" if ok else "falha ao salvar")
        )

        return ok

    return False

def pontuar_evento(evento):
    nome = str(evento["Evento"]).lower()
    if "goal" in nome:
        return 0
    if "red" in nome:
        return -6
    if "yellow" in nome:
        return -2
    if "substitution" in nome:
        return 0
    if "corner" in nome or "escanteio" in nome:
        return 3
    if "shot on target" in nome or "shot on goal" in nome:
        return 4
    if "shot" in nome or "finaliza" in nome:
        return 2
    if "dangerous attack" in nome or "ataque perigoso" in nome:
        return 2
    if "attack" in nome or "ataque" in nome:
        return 1
    return 0

def pressao_eventos(eventos, minuto_atual, casa, visitante, janela=10):
    inicio = max(0, minuto_atual - janela)
    gols_anteriores = [
        e for e in eventos
        if "goal" in str(e.get("Evento", "")).lower()
        and e["minuto_num"] <= minuto_atual
    ]
    if gols_anteriores:
        inicio = max(inicio, max(e["minuto_num"] for e in gols_anteriores))
    recentes = [
        e for e in eventos
        if inicio < e["minuto_num"] <= minuto_atual
        and "goal" not in str(e.get("Evento", "")).lower()
    ]
    pc = pv = 0
    for e in recentes:
        pontos = pontuar_evento(e)
        if e["Time"] == casa:
            pc += pontos
        elif e["Time"] == visitante:
            pv += pontos
    pc2, pv2 = max(0, pc), max(0, pv)
    soma = pc2 + pv2
    if soma == 0:
        ic, iv = 50.0, 50.0
    else:
        ic = (pc2 / soma) * 100
        iv = 100 - ic
    return {"indice_casa": round(ic, 1), "indice_visitante": round(iv, 1)}

def minuto_estimado(jogo):
    estado = jogo.get("state", {}) or {}
    candidatos = []
    clock = estado.get("clock")
    if isinstance(clock, dict):
        candidatos.extend([clock.get("minute"), clock.get("minutes")])
    else:
        candidatos.append(clock)
    candidatos.extend([estado.get("minute"), estado.get("minutes")])

    for valor in candidatos:
        try:
            minuto = int(float(valor))
            if 0 <= minuto <= 130:
                return minuto
        except Exception:
            pass

    minutos_eventos = []
    for e in jogo.get("events", []) or []:
        try:
            m = int(float(e.get("minute", 0) or 0))
            if 0 <= m <= 130:
                minutos_eventos.append(m)
        except Exception:
            pass
    if minutos_eventos:
        return max(minutos_eventos)

    inicio = jogo.get("starting_at")
    if inicio:
        try:
            inicio_dt = pd.to_datetime(inicio, utc=True)
            agora_utc = pd.Timestamp.now(tz="UTC")
            corridos = (agora_utc - inicio_dt).total_seconds() / 60
            estado_txt = " ".join([
                str(estado.get("name", "")),
                str(estado.get("short_name", "")),
            ]).lower()
            if "2nd" in estado_txt or "second" in estado_txt:
                corridos -= 15
            return int(max(0, min(90, corridos)))
        except Exception:
            pass
    return None

def combinar_indices(dh, da, mh, ma):
    ch = dh * 0.70 + mh * 0.30
    ca = da * 0.70 + ma * 0.30
    total = ch + ca
    if total <= 0:
        return 50.0, 50.0
    fh = (ch / total) * 100
    return round(fh, 1), round(100 - fh, 1)

def classificar_pressao_live(ch, ca, mh, ma, casa, visitante):
    if ch >= ca:
        dominante, momento = casa, mh
    else:
        dominante, momento = visitante, ma
    diferenca = abs(ch - ca)
    if diferenca >= 25 and momento >= 60:
        return "ALTA", dominante
    if diferenca >= 12 and momento >= 58:
        return "MODERADA", dominante
    return "BAIXA", dominante

def gh_headers():
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

def ler_monitoramento_github():
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{GITHUB_MONITORAMENTO_PATH}"
    try:
        r = requests.get(url, headers=gh_headers(), params={"ref": GITHUB_BRANCH}, timeout=20)
        if r.status_code == 404:
            return pd.DataFrame(columns=COLUNAS_MONITORAMENTO)
        if r.status_code != 200:
            log(f"Falha ao ler GitHub: {r.status_code}")
            return pd.DataFrame(columns=COLUNAS_MONITORAMENTO)
        texto = base64.b64decode(r.json().get("content", "")).decode("utf-8-sig")
        df = pd.read_csv(
            StringIO(texto),
            dtype=object
        )
    except Exception as exc:
        log(f"Erro ao ler GitHub: {exc}")
        return pd.DataFrame(columns=COLUNAS_MONITORAMENTO)

    for c in COLUNAS_MONITORAMENTO:
        if c not in df.columns:
            df[c] = ""
    return df[COLUNAS_MONITORAMENTO].astype("object")

def ler_validacoes_github():
    return ler_csv_github_generico(
        ARQUIVO_VALIDACAO,
        COLUNAS_VALIDACAO
    )


def atualizar_resultados_financeiros(df):
    if df.empty:
        return df

    for idx in df.index:
        try:
            odd = float(df.at[idx, "odd_simulada"])
            stake = float(df.at[idx, "stake_simulada"])
        except (TypeError, ValueError):
            continue

        if odd <= 1 or stake <= 0:
            continue

        desfecho = str(df.at[idx, "gol_ate_10_min"]).strip().upper()

        if desfecho == "SIM":
            df.at[idx, "resultado_financeiro"] = "GREEN"
            df.at[idx, "lucro_prejuizo"] = round(
                stake * (odd - 1), 2
            )
        elif desfecho in {"NÃO", "NAO"}:
            df.at[idx, "resultado_financeiro"] = "RED"
            df.at[idx, "lucro_prejuizo"] = round(-stake, 2)
        else:
            df.at[idx, "resultado_financeiro"] = "ACOMPANHANDO"
            df.at[idx, "lucro_prejuizo"] = ""

    return df


def salvar_validacoes_github(df):
    df = atualizar_resultados_financeiros(df)
    return salvar_csv_github_generico(
        ARQUIVO_VALIDACAO,
        df,
        "Atualiza validação automática"
    )


def calcular_qualidade_alerta_worker(
    indice,
    momento,
    posse,
    vantagem_escanteios,
):
    pontos_indice = max(0, min(40, (float(indice) - 50) * 2))
    pontos_momento = max(0, min(35, (float(momento) - 50) * 1.75))
    pontos_posse = max(0, min(15, (float(posse) - 50)))
    pontos_corners = max(0, min(10, float(vantagem_escanteios) * 2.5))
    score = round(
        max(0, min(100, pontos_indice + pontos_momento + pontos_posse + pontos_corners)),
        1,
    )

    if score >= 80:
        nivel = "EXCEPCIONAL"
    elif score >= 65:
        nivel = "MUITO FORTE"
    elif score >= 50:
        nivel = "FORTE"
    elif score >= 35:
        nivel = "MODERADO"
    else:
        nivel = "FRACO"

    return score, nivel


def registrar_alerta_alta_worker(
    fixture_id,
    casa,
    visitante,
    minuto,
    gols_casa,
    gols_visitante,
    dominante,
    indice,
    momento,
    posse,
    vantagem_escanteios,
):
    df = ler_validacoes_github()

    if not df.empty:
        fixture_igual = df["fixture_id"].astype(str).eq(str(fixture_id))
        minuto_igual = pd.to_numeric(
            df["minuto_alerta"], errors="coerce"
        ).eq(int(minuto))
        if (fixture_igual & minuto_igual).any():
            return False

    agora = datetime.now()
    score, qualidade_nivel = calcular_qualidade_alerta_worker(
        indice,
        momento,
        posse,
        vantagem_escanteios,
    )
    linha = {coluna: "" for coluna in COLUNAS_VALIDACAO}
    linha.update({
        "id_alerta": f"{fixture_id}-{agora.strftime('%Y%m%d%H%M%S')}",
        "data_hora_alerta": agora.strftime("%Y-%m-%d %H:%M:%S"),
        "fixture_id": fixture_id,
        "jogo": f"{casa} x {visitante}",
        "minuto_alerta": int(minuto),
        "placar_alerta": f"{gols_casa} x {gols_visitante}",
        "time_destaque": dominante,
        "indice_alerta": round(float(indice), 1),
        "momento_10_min": round(float(momento), 1),
        "qualidade_score": score,
        "qualidade_nivel": qualidade_nivel,
        "gol_ate_5_min": "PENDENTE",
        "gol_ate_10_min": "PENDENTE",
        "resultado_gol": "PENDENTE",
        "gol_time_destaque_5_min": "PENDENTE",
        "gol_time_destaque_10_min": "PENDENTE",
        "escanteio_ate_5_min": "PENDENTE",
        "escanteio_ate_10_min": "PENDENTE",
        "escanteio_time_destaque_5_min": "PENDENTE",
        "escanteio_time_destaque_10_min": "PENDENTE",
        "resultado_financeiro": "NÃO REGISTRADA",
        "status": "ACOMPANHANDO",
    })

    df = pd.concat([df, pd.DataFrame([linha])], ignore_index=True)
    if not salvar_validacoes_github(df):
        log("Falha ao registrar validação do alerta ALTA")
        return False

    mensagem = (
        "🚨 PRESSÃO ALTA\n\n"
        f"⚽ {casa} x {visitante}\n"
        f"⏱ Minuto: {int(minuto)}'\n"
        f"📍 Placar: {gols_casa} x {gols_visitante}\n"
        f"🔥 Destaque: {dominante}\n"
        f"📊 Índice: {float(indice):.1f}%\n"
        f"⚡ Momento 10 min: {float(momento):.1f}%\n\n"
        "🧪 Simulação: verificar a odd para gol nos próximos 10 minutos.\n"
        "💵 Stake sugerida para o teste: R$ 1,00."
    )
    enviar_alerta_telegram(mensagem)
    return True

def salvar_monitoramento_github(df):
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{GITHUB_MONITORAMENTO_PATH}"
    sha = None
    conteudo_novo = df.to_csv(index=False).encode("utf-8")
    try:
        atual = requests.get(url, headers=gh_headers(), params={"ref": GITHUB_BRANCH}, timeout=20)
        if atual.status_code == 200:
            dados_atuais = atual.json()
            sha = dados_atuais.get("sha")
            conteudo_atual = base64.b64decode(
                dados_atuais.get("content", "")
            )
            if conteudo_atual == conteudo_novo:
                log(
                    f"Sem alterações em {GITHUB_MONITORAMENTO_PATH}; "
                    "commit ignorado"
                )
                return True

        payload = {
            "message": "Atualiza monitoramento autÃ´nomo",
            "content": base64.b64encode(conteudo_novo).decode("ascii"),
            "branch": GITHUB_BRANCH,
        }
        if sha:
            payload["sha"] = sha

        r = requests.put(url, headers=gh_headers(), json=payload, timeout=25)
        if r.status_code not in (200, 201):
            log(f"Falha ao salvar GitHub: {r.status_code} {r.text[:200]}")
            return False
        return True
    except Exception as exc:
        log(f"Erro ao salvar GitHub: {exc}")
        return False

def atualizar_snapshot(df, jogo):
    casa, visitante, ids, nomes = identificar_times(jogo)
    fixture_id = jogo.get("id")
    gh, ga = placar_atual(jogo)
    stats = ler_estatisticas(jogo, ids)
    minuto = minuto_estimado(jogo)
    if minuto is None:
        return df, False, "sem minuto"

    qualidade = avaliar_qualidade_dados(jogo, stats, minuto)
    if qualidade["nivel"] == "INSUFICIENTE":
        return df, False, "dados insuficientes"

    home, away = stats["home"], stats["away"]
    dh, da = calcular_indice(home, away)
    eventos = preparar_eventos(jogo, nomes)
    momento = pressao_eventos(eventos, minuto, casa, visitante, janela=10)
    ch, ca = combinar_indices(dh, da, momento["indice_casa"], momento["indice_visitante"])
    nivel, dominante = classificar_pressao_live(
        ch, ca, momento["indice_casa"], momento["indice_visitante"], casa, visitante
    )

    minutos_gols = [
        int(e.get("minuto_num", 0) or 0)
        for e in eventos
        if "goal" in str(e.get("Evento", "")).lower()
        and int(e.get("minuto_num", 0) or 0) <= int(minuto)
    ]
    if minutos_gols and 0 <= int(minuto) - max(minutos_gols) <= 3:
        nivel = "PÓS_GOL"

    if ch >= ca:
        indice = ch
        momento_destaque = momento["indice_casa"]
        posse = home["possession"]
        vantagem_corners = home["corners"] - away["corners"]
    else:
        indice = ca
        momento_destaque = momento["indice_visitante"]
        posse = away["possession"]
        vantagem_corners = away["corners"] - home["corners"]

    minuto_int = int(minuto)
    bucket = minuto_int // 5
    id_snapshot = f"{fixture_id}-{bucket}"

    linha = {
        "id_snapshot": id_snapshot,
        "data_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "fixture_id": fixture_id,
        "jogo": f"{casa} x {visitante}",
        "minuto": minuto_int,
        "bucket_5min": bucket,
        "placar": f"{gh} x {ga}",
        "nivel": nivel,
        "time_destaque": dominante,
        "indice_destaque": round(float(indice), 1),
        "diferenca": round(abs(float(ch) - float(ca)), 1),
        "momento_destaque": round(float(momento_destaque), 1),
        "posse_destaque": round(float(posse), 1),
        "vantagem_corners": round(float(vantagem_corners), 1),
        "status_monitoramento": "AO_VIVO",
        "data_hora_finalizacao": "",
        "placar_final": "",
        "placar_final_origem": "",
        "qualidade_dados": qualidade["nivel"],
        "cobertura_dados": qualidade["cobertura"],
        "campos_faltantes": ", ".join(qualidade["faltantes"]),
        "eventos_disponiveis": qualidade["quantidade_eventos"],
    }

    nivel_anterior = ""
    if not df.empty:
        anteriores = df[
            df["fixture_id"].astype(str).eq(str(fixture_id))
        ].copy()
        if not anteriores.empty:
            ordem = pd.to_datetime(
                anteriores["data_hora"], errors="coerce"
            )
            if ordem.notna().any():
                nivel_anterior = str(
                    anteriores.loc[ordem.idxmax(), "nivel"]
                ).strip().upper()

    entrou_em_alta = (
        str(nivel).strip().upper() == "ALTA"
        and nivel_anterior != "ALTA"
    )

    mascara = (
        df["id_snapshot"].astype(str).eq(id_snapshot)
        if not df.empty else pd.Series(dtype=bool)
    )
    if not df.empty and mascara.any():
        idx = df.index[mascara][-1]
        for k, v in linha.items():
            df.at[idx, k] = v
    else:
        df = pd.concat([df, pd.DataFrame([linha])], ignore_index=True)

    if entrou_em_alta:
        try:
            registrar_alerta_alta_worker(
                fixture_id=fixture_id,
                casa=casa,
                visitante=visitante,
                minuto=minuto_int,
                gols_casa=gh,
                gols_visitante=ga,
                dominante=dominante,
                indice=indice,
                momento=momento_destaque,
                posse=posse,
                vantagem_escanteios=vantagem_corners,
            )
        except Exception as exc:
            log(f"Erro ao registrar alerta ALTA: {exc}")

    return df, True, nivel

def finalizar_desaparecidos(df, ativos):
    if df.empty:
        return df, False
    ativos = {str(x) for x in ativos if x is not None}
    alterou = False
    agora = datetime.now()

    for fixture in df["fixture_id"].astype(str).unique().tolist():
        if fixture in ativos:
            continue

        mascara = df["fixture_id"].astype(str).eq(fixture)
        jogo_df = df[mascara].copy()
        tempos = pd.to_datetime(jogo_df["data_hora"], errors="coerce")
        if not tempos.notna().any():
            continue

        idx_ultimo = tempos.idxmax()
        ultimo_horario = tempos.loc[idx_ultimo]

        if str(df.at[idx_ultimo, "status_monitoramento"]) == "FINALIZADO":
            continue

        minuto = pd.to_numeric(
            pd.Series([df.at[idx_ultimo, "minuto"]]),
            errors="coerce"
        ).iloc[0]
        sem_ver = (agora - ultimo_horario.to_pydatetime()).total_seconds() / 60

        deve = (
            (pd.notna(minuto) and float(minuto) >= 85 and sem_ver >= 5)
            or sem_ver >= 25
        )
        if not deve:
            continue

        df.loc[mascara, "status_monitoramento"] = "FINALIZADO"
        df.loc[mascara, "data_hora_finalizacao"] = agora.strftime("%Y-%m-%d %H:%M:%S")

        placar_ultimo = str(df.at[idx_ultimo, "placar"])
        placar_final_atual = str(df.at[idx_ultimo, "placar_final"]).strip()
        if not placar_final_atual or placar_final_atual.lower() in {"nan", "none"}:
            df.loc[mascara, "placar_final"] = placar_ultimo
            df.loc[mascara, "placar_final_origem"] = "ULTIMO_OBSERVADO"

        alterou = True

    return df, alterou

def linhas_do_dia(df, coluna_data, data_local, fuso):
    if df.empty or coluna_data not in df.columns:
        return df.iloc[0:0].copy()
    horarios = pd.to_datetime(df[coluna_data], errors="coerce", utc=True)
    try:
        datas = horarios.dt.tz_convert(fuso).dt.date
    except Exception:
        datas = horarios.dt.date
    return df[datas.eq(data_local)].copy()


def resumo_resultados_diarios(validacoes):
    if validacoes.empty:
        return 0, 0, 0
    total = len(validacoes)
    coluna = "gol_ate_10_min"
    if coluna not in validacoes.columns:
        return total, 0, 0
    resultados = validacoes[coluna].fillna("").astype(str).str.upper()
    gols = resultados.eq("SIM").sum()
    concluidos = resultados.isin(["SIM", "NÃO", "NAO"]).sum()
    return int(total), int(concluidos), int(gols)


def melhor_liga_diaria(df):
    if df.empty or "liga" not in df.columns:
        return "Sem dados suficientes"
    candidatos = []
    for liga, grupo in df.groupby(df["liga"].fillna("").astype(str)):
        liga = str(liga).strip()
        if not liga or liga.lower() in {"nan", "none"}:
            continue
        qualidade = grupo.get(
            "qualidade_coleta", pd.Series(index=grupo.index, dtype=object)
        ).astype(str).str.upper()
        taxa = qualidade.eq("ALTA").mean() * 100
        candidatos.append((taxa, len(grupo), liga))
    if not candidatos:
        return "Sem dados suficientes"
    taxa, quantidade, liga = max(candidatos, key=lambda x: (x[0], x[1]))
    return f"{liga} ({taxa:.0f}% dados ALTA; {quantidade} snapshot(s))"


def relatorio_ja_enviado(data_texto):
    df = ler_csv_github_generico(
        RELATORIO_DIARIO_PATH, ["data_local", "data_hora_envio", "status"]
    )
    if df.empty:
        return False
    return df["data_local"].astype(str).eq(data_texto).any()


def registrar_relatorio_enviado(data_texto, agora_local):
    colunas = ["data_local", "data_hora_envio", "status"]
    df = ler_csv_github_generico(RELATORIO_DIARIO_PATH, colunas)
    linha = {
        "data_local": data_texto,
        "data_hora_envio": agora_local.strftime("%Y-%m-%d %H:%M:%S"),
        "status": "ENVIADO",
    }
    df = pd.concat([df, pd.DataFrame([linha])], ignore_index=True)
    return salvar_csv_github_generico(
        RELATORIO_DIARIO_PATH, df, "Registra envio do relatório diário"
    )


def montar_relatorio_diario(agora_local):
    fuso = ZoneInfo(RELATORIO_DIARIO_FUSO)
    data_local = agora_local.date()
    monitor = ler_csv_github_generico(APIFOOTBALL_PATH, COLUNAS_APIFOOTBALL)
    monitor_dia = linhas_do_dia(monitor, "data_hora", data_local, fuso)
    validacoes_sm = linhas_do_dia(
        ler_validacoes_github(), "data_hora_alerta", data_local, fuso
    )
    validacoes_af = linhas_do_dia(
        ler_csv_github_generico(
            APIFOOTBALL_VALIDACAO_PATH, COLUNAS_VALIDACAO_APIFOOTBALL
        ),
        "data_hora_alerta", data_local, fuso,
    )
    validacoes_af_geral = ler_csv_github_generico(
        APIFOOTBALL_VALIDACAO_PATH, COLUNAS_VALIDACAO_APIFOOTBALL
    )
    validacoes_pre_gol_v2 = ler_csv_github_generico(
        PRE_GOL_V2_VALIDACAO_PATH, COLUNAS_VALIDACAO_PRE_GOL_V2
    )

    # Nunca converte falha de leitura em estatísticas zeradas. Esses dois
    # arquivos sustentam os indicadores da API-Football e da V4.1.
    fontes_obrigatorias = [APIFOOTBALL_PATH, APIFOOTBALL_VALIDACAO_PATH]
    fontes_indisponiveis = [
        caminho for caminho in fontes_obrigatorias
        if not GITHUB_LEITURA_STATUS.get(caminho, {}).get("ok", False)
    ]
    if fontes_indisponiveis:
        detalhes = []
        for caminho in fontes_indisponiveis:
            motivo = GITHUB_LEITURA_STATUS.get(caminho, {}).get(
                "detalhe", "falha não identificada"
            )
            detalhes.append(f"• {caminho}: {motivo}")
        return (
            "⚠️ RESUMO DIÁRIO INDISPONÍVEL — SMART SPORT\n\n"
            f"📅 {agora_local.strftime('%d/%m/%Y')}\n"
            "Não foi possível ler os dados necessários no GitHub. "
            "Para evitar números falsos, o sistema não calculou o resumo.\n\n"
            + "\n".join(detalhes)
            + "\n\n🔄 A coleta continuará e será verificada nas próximas leituras."
        )

    jogos = (
        monitor_dia["fixture_id"].astype(str).nunique()
        if not monitor_dia.empty else 0
    )
    snapshots = len(monitor_dia)
    altas = (
        monitor_dia["nivel_pressao"].astype(str).eq("ALTA").sum()
        if not monitor_dia.empty else 0
    )
    elegiveis = (
        monitor_dia["elegivel_telegram"].astype(str).eq("SIM").sum()
        if not monitor_dia.empty else 0
    )
    bloqueados = (
        (
            monitor_dia["nivel_pressao"].astype(str).eq("ALTA")
            & ~monitor_dia["elegivel_telegram"].astype(str).eq("SIM")
        ).sum()
        if not monitor_dia.empty else 0
    )
    quota = "não informada"
    if not monitor_dia.empty:
        quotas = pd.to_numeric(monitor_dia["quota_restante"], errors="coerce").dropna()
        if not quotas.empty:
            quota = str(int(quotas.iloc[-1]))

    todas_validacoes = pd.concat(
        [validacoes_sm, validacoes_af], ignore_index=True, sort=False
    )
    total_alertas, concluidos, gols = resumo_resultados_diarios(todas_validacoes)
    taxa = f"{gols / concluidos * 100:.1f}%" if concluidos else "aguardando amostra"
    melhor_liga = melhor_liga_diaria(monitor_dia)

    _, concluidos_geral, gols_geral = resumo_resultados_diarios(
        validacoes_af_geral
    )
    meta_validacao = 50
    faltam_validacao = max(0, meta_validacao - concluidos_geral)
    taxa_geral = (
        f"{gols_geral / concluidos_geral * 100:.1f}%"
        if concluidos_geral else "aguardando amostra"
    )

    resultados_autoria = validacoes_af_geral.get(
        "resultado_gol",
        pd.Series(index=validacoes_af_geral.index, dtype=object),
    ).fillna("").astype(str).str.strip().str.upper()
    gols_destaque = int(resultados_autoria.eq("TIME_DESTAQUE").sum())
    gols_adversario = int(resultados_autoria.eq("ADVERSARIO").sum())
    sem_gol_autoria = int(resultados_autoria.eq("SEM_GOL").sum())

    v2_status = monitor_dia.get(
        "elegivel_v2_sombra",
        pd.Series(index=monitor_dia.index, dtype=object),
    ).fillna("").astype(str).str.strip().str.upper()
    monitor_v2 = monitor_dia[
        v2_status.isin(["SIM", "NÃO", "NAO"])
    ].copy()
    if not monitor_v2.empty:
        ids_v2 = monitor_v2.get(
            "rastreamento_id",
            pd.Series(index=monitor_v2.index, dtype=object),
        ).fillna("").astype(str).str.strip()
        chaves_fallback = (
            monitor_v2.get(
                "fixture_id",
                pd.Series(index=monitor_v2.index, dtype=object),
            ).fillna("").astype(str)
            + "|"
            + monitor_v2.get(
                "minuto",
                pd.Series(index=monitor_v2.index, dtype=object),
            ).fillna("").astype(str)
        )
        monitor_v2["chave_resumo_v2"] = ids_v2.where(
            ~ids_v2.str.lower().isin(["", "nan", "none"]),
            chaves_fallback,
        )
        monitor_v2 = monitor_v2.drop_duplicates(
            "chave_resumo_v2", keep="first"
        )
    v2_avaliados = len(monitor_v2)
    v2_aprovados = int(
        monitor_v2.get(
            "elegivel_v2_sombra",
            pd.Series(index=monitor_v2.index, dtype=object),
        ).fillna("").astype(str).str.strip().str.upper().eq("SIM").sum()
    )

    v3_status = monitor_dia.get(
        "elegivel_v3_sombra",
        pd.Series(index=monitor_dia.index, dtype=object),
    ).fillna("").astype(str).str.strip().str.upper()
    monitor_v3 = monitor_dia[
        v3_status.isin(["SIM", "NÃO", "NAO"])
    ].copy()
    if not monitor_v3.empty:
        ids_v3 = monitor_v3.get(
            "rastreamento_id",
            pd.Series(index=monitor_v3.index, dtype=object),
        ).fillna("").astype(str).str.strip()
        chaves_v3 = (
            monitor_v3.get(
                "fixture_id",
                pd.Series(index=monitor_v3.index, dtype=object),
            ).fillna("").astype(str)
            + "|"
            + monitor_v3.get(
                "minuto",
                pd.Series(index=monitor_v3.index, dtype=object),
            ).fillna("").astype(str)
        )
        monitor_v3["chave_resumo_v3"] = ids_v3.where(
            ~ids_v3.str.lower().isin(["", "nan", "none"]),
            chaves_v3,
        )
        monitor_v3 = monitor_v3.drop_duplicates(
            "chave_resumo_v3", keep="first"
        )
    v3_avaliados = len(monitor_v3)
    v3_aprovados = int(
        monitor_v3.get(
            "elegivel_v3_sombra",
            pd.Series(index=monitor_v3.index, dtype=object),
        ).fillna("").astype(str).str.strip().str.upper().eq("SIM").sum()
    )

    # Resumo financeiro e de integridade do V4.1 silencioso.
    versoes_v41 = validacoes_af_geral.get(
        "versao_filtro_v41",
        pd.Series(index=validacoes_af_geral.index, dtype=object),
    ).fillna("").astype(str).str.strip()
    # Não mistura resultados de versões antigas com a regra atual. Isso é
    # essencial porque cada alteração de filtro pode mudar completamente o
    # desempenho observado.
    base_v41 = validacoes_af_geral[
        versoes_v41.eq(VERSAO_FILTRO_V41)
    ].copy()
    elegibilidade_v41 = base_v41.get(
        "elegivel_v41_sombra",
        pd.Series(index=base_v41.index, dtype=object),
    ).fillna("").astype(str).str.strip().str.upper()
    resultados_v41 = base_v41.get(
        "resultado_proximo_gol_v41",
        pd.Series(index=base_v41.index, dtype=object),
    ).fillna("").astype(str).str.strip().str.upper()
    previsoes_v41 = base_v41.get(
        "previsao_v41_proximo_gol",
        pd.Series(index=base_v41.index, dtype=object),
    ).fillna("").astype(str).str.strip().str.upper()
    odds_v41 = pd.to_numeric(
        base_v41.get(
            "odd_previsao_v41",
            pd.Series(index=base_v41.index, dtype=object),
        ),
        errors="coerce",
    )
    elegiveis_v41 = elegibilidade_v41.eq("SIM")
    concluidos_v41 = elegiveis_v41 & resultados_v41.isin(["ACERTO", "ERRO"])
    financeiros_v41 = concluidos_v41 & odds_v41.gt(1)
    retornos_v41 = pd.Series(index=base_v41.index, dtype=float)
    retornos_v41.loc[
        financeiros_v41 & resultados_v41.eq("ACERTO")
    ] = odds_v41.loc[
        financeiros_v41 & resultados_v41.eq("ACERTO")
    ] - 1
    retornos_v41.loc[
        financeiros_v41 & resultados_v41.eq("ERRO")
    ] = -1.0
    retornos_v41 = retornos_v41.dropna()
    lucro_v41 = float(retornos_v41.sum()) if not retornos_v41.empty else 0.0
    roi_v41 = (
        lucro_v41 / len(retornos_v41) * 100
        if len(retornos_v41) else None
    )

    # Exibe os dois mercados separadamente. O ROI geral pode esconder que um
    # deles funciona melhor enquanto o outro reduz o resultado acumulado.
    def resumo_financeiro_v41(nome_previsao):
        mascara = financeiros_v41 & previsoes_v41.eq(nome_previsao)
        retornos = pd.Series(index=base_v41.index, dtype=float)
        retornos.loc[mascara & resultados_v41.eq("ACERTO")] = (
            odds_v41.loc[mascara & resultados_v41.eq("ACERTO")] - 1
        )
        retornos.loc[mascara & resultados_v41.eq("ERRO")] = -1.0
        retornos = retornos.dropna()
        quantidade = len(retornos)
        lucro = float(retornos.sum()) if quantidade else 0.0
        roi = lucro / quantidade * 100 if quantidade else None
        roi_texto = f"{roi:+.1f}%" if roi is not None else "aguardando"
        return quantidade, lucro, roi_texto

    n_time_v41, lucro_time_v41, roi_time_v41_texto = resumo_financeiro_v41(
        "TIME_DESTAQUE"
    )
    n_sem_gol_v41, lucro_sem_gol_v41, roi_sem_gol_v41_texto = (
        resumo_financeiro_v41("NENHUM_GOL")
    )
    acertos_v41 = int((financeiros_v41 & resultados_v41.eq("ACERTO")).sum())
    erros_v41 = int((financeiros_v41 & resultados_v41.eq("ERRO")).sum())
    repeticoes_v41 = int(elegibilidade_v41.eq("NÃO").sum())
    time_v41 = int((elegiveis_v41 & previsoes_v41.eq("TIME_DESTAQUE")).sum())
    sem_gol_v41 = int((elegiveis_v41 & previsoes_v41.eq("NENHUM_GOL")).sum())

    datas_v41 = pd.to_datetime(
        base_v41.get(
            "data_hora_alerta",
            pd.Series(index=base_v41.index, dtype=object),
        ),
        errors="coerce",
    )
    hoje_v41 = datas_v41.dt.date.eq(agora_local.date())
    alertas_hoje_v41 = int(hoje_v41.sum())
    simulacoes_hoje_v41 = int((hoje_v41 & elegiveis_v41).sum())
    concluidos_hoje_v41 = int((hoje_v41 & concluidos_v41).sum())

    tamanho_amostra_v41 = int(financeiros_v41.sum())
    meta_inicial_v41 = 30
    meta_comparavel_v41 = 50
    if tamanho_amostra_v41 < meta_inicial_v41:
        maturidade_v41 = (
            f"COLETANDO: {tamanho_amostra_v41}/{meta_inicial_v41} "
            "resultados com odds"
        )
    elif tamanho_amostra_v41 < meta_comparavel_v41:
        maturidade_v41 = (
            f"PRELIMINAR: {tamanho_amostra_v41}/{meta_comparavel_v41} "
            "resultados com odds"
        )
    else:
        maturidade_v41 = (
            f"AMOSTRA COMPARÁVEL: {tamanho_amostra_v41} resultados com odds"
        )
    limite_pendente = pd.Timestamp.now() - pd.Timedelta(hours=3)
    pendentes_antigos_v41 = int(
        (
            elegiveis_v41
            & resultados_v41.eq("PENDENTE")
            & datas_v41.lt(limite_pendente)
        ).sum()
    )
    saude_v41 = (
        f"ATENÇÃO: {pendentes_antigos_v41} pendente(s) há mais de 3h"
        if pendentes_antigos_v41 else "coleta sem pendências antigas"
    )
    roi_v41_texto = f"{roi_v41:+.1f}%" if roi_v41 is not None else "aguardando"

    versoes_pre_gol_v2 = validacoes_pre_gol_v2.get(
        "versao_filtro",
        pd.Series(index=validacoes_pre_gol_v2.index, dtype=object),
    ).fillna("").astype(str).str.strip()
    base_pre_gol_v2 = validacoes_pre_gol_v2[
        versoes_pre_gol_v2.eq(VERSAO_FILTRO_PRE_GOL_V2)
    ].copy()
    resultados_pre_gol_v2 = base_pre_gol_v2.get(
        "resultado", pd.Series(index=base_pre_gol_v2.index, dtype=object)
    ).fillna("").astype(str).str.strip().str.upper()
    concluidos_pre_gol_v2 = resultados_pre_gol_v2.isin(["ACERTO", "ERRO"])
    acertos_pre_gol_v2 = int(resultados_pre_gol_v2.eq("ACERTO").sum())
    erros_pre_gol_v2 = int(resultados_pre_gol_v2.eq("ERRO").sum())
    n_pre_gol_v2 = int(concluidos_pre_gol_v2.sum())
    pendentes_pre_gol_v2 = int(
        base_pre_gol_v2.get(
            "status", pd.Series(index=base_pre_gol_v2.index, dtype=object)
        ).fillna("").astype(str).str.upper().eq("ACOMPANHANDO").sum()
    )
    lucro_pre_gol_v2 = pd.to_numeric(
        base_pre_gol_v2.get(
            "lucro_prejuizo",
            pd.Series(index=base_pre_gol_v2.index, dtype=object),
        ), errors="coerce"
    ).dropna().sum()
    taxa_pre_gol_v2 = (
        f"{acertos_pre_gol_v2 / n_pre_gol_v2 * 100:.1f}%"
        if n_pre_gol_v2 else "aguardando"
    )
    roi_pre_gol_v2 = (
        f"{lucro_pre_gol_v2 / n_pre_gol_v2 * 100:+.1f}%"
        if n_pre_gol_v2 else "aguardando"
    )
    maturidade_pre_gol_v2 = (
        "COLETA INICIAL" if n_pre_gol_v2 < 50
        else "PRELIMINAR" if n_pre_gol_v2 < 100
        else "AMOSTRA EM VALIDAÇÃO"
    )
    linhas_faixas_pre_gol_v2 = []
    faixas_pre_gol_v2 = base_pre_gol_v2.get(
        "faixa_odd", pd.Series(index=base_pre_gol_v2.index, dtype=object)
    ).fillna("").astype(str).str.strip()
    lucros_linha_pre_gol_v2 = pd.to_numeric(
        base_pre_gol_v2.get(
            "lucro_prejuizo",
            pd.Series(index=base_pre_gol_v2.index, dtype=object),
        ), errors="coerce"
    )
    for faixa in ["1.60-1.79", "1.80-1.99", "2.00-2.49", "2.50+"]:
        mascara_faixa = concluidos_pre_gol_v2 & faixas_pre_gol_v2.eq(faixa)
        quantidade_faixa = int(mascara_faixa.sum())
        if not quantidade_faixa:
            linhas_faixas_pre_gol_v2.append(f"• {faixa}: aguardando")
            continue
        acertos_faixa = int(
            (mascara_faixa & resultados_pre_gol_v2.eq("ACERTO")).sum()
        )
        lucro_faixa = float(lucros_linha_pre_gol_v2[mascara_faixa].sum())
        roi_faixa = lucro_faixa / quantidade_faixa * 100
        linhas_faixas_pre_gol_v2.append(
            f"• {faixa}: {quantidade_faixa} sinal(is) | "
            f"{acertos_faixa / quantidade_faixa * 100:.1f}% acerto | "
            f"ROI {roi_faixa:+.1f}%"
        )
    resumo_faixas_pre_gol_v2 = "\n".join(linhas_faixas_pre_gol_v2)

    return (
        "📊 RESUMO DIÁRIO — SMART SPORT\n\n"
        f"📅 {agora_local.strftime('%d/%m/%Y')}\n"
        f"⚽ Jogos observados pela API-Football: {jogos}\n"
        f"📸 Snapshots: {snapshots}\n"
        f"🔥 Pressões ALTA para estudo: {int(altas)}\n"
        f"✅ Elegíveis Telegram: {int(elegiveis)}\n"
        f"🛡 Bloqueados pelo Escudo: {int(bloqueados)}\n"
        f"🚨 Alertas registrados (duas fontes): {total_alertas}\n"
        f"🎯 Validações concluídas: {concluidos}\n"
        f"🥅 Gol em até 10 min: {gols}/{concluidos} ({taxa})\n"
        f"🧪 V2 sombra hoje: {v2_aprovados}/{v2_avaliados} aprovado(s)\n"
        f"🧭 V3 Premium hoje: {v3_aprovados}/{v3_avaliados} aprovado(s)\n"
        f"🏆 Melhor cobertura do dia: {melhor_liga}\n"
        f"🔋 Cota API-Football: {quota}\n\n"
        f"📈 VALIDAÇÃO GERAL — API-FOOTBALL\n"
        f"✅ Progresso: {concluidos_geral}/{meta_validacao} "
        f"(faltam {faltam_validacao})\n"
        f"⚽ Gol em 10 min: {gols_geral}/{concluidos_geral} "
        f"({taxa_geral})\n"
        f"🟢 Gol do time destacado: {gols_destaque}\n"
        f"🔴 Gol do adversário: {gols_adversario}\n"
        f"⚪ Nenhum gol com autoria concluída: {sem_gol_autoria}\n\n"
        "🧪 V4.1 SILENCIOSO — CALIBRAÇÃO\n"
        f"📅 Hoje: {alertas_hoje_v41} alerta(s), "
        f"{simulacoes_hoje_v41} simulação(ões), "
        f"{concluidos_hoje_v41} concluída(s)\n"
        f"📥 Alertas acumulados: {len(base_v41)}\n"
        f"🎟 Simulações únicas acumuladas: {int(elegiveis_v41.sum())}\n"
        f"🛡 Repetições bloqueadas: {repeticoes_v41}\n"
        f"🔥 Time destacado: {time_v41}\n"
        f"⚪ Nenhum gol: {sem_gol_v41}\n"
        f"✅ Acertos: {acertos_v41} | ❌ Erros: {erros_v41}\n"
        f"💰 Lucro simulado: {lucro_v41:+.2f} un.\n"
        f"📊 ROI V4.1: {roi_v41_texto}\n"
        f"🔥 Time destacado: {n_time_v41} com odds | "
        f"{lucro_time_v41:+.2f} un. | ROI {roi_time_v41_texto}\n"
        f"⚪ Nenhum gol: {n_sem_gol_v41} com odds | "
        f"{lucro_sem_gol_v41:+.2f} un. | ROI {roi_sem_gol_v41_texto}\n"
        f"📏 Maturidade: {maturidade_v41}\n"
        f"🩺 Integridade: {saude_v41}\n\n"
        "🎯 PRÉ-GOL V2 — PRIMEIRO TIME A MARCAR\n"
        f"📥 Sinais acumulados: {len(base_pre_gol_v2)}\n"
        f"⏳ Pendentes: {pendentes_pre_gol_v2}\n"
        f"✅ Acertos: {acertos_pre_gol_v2} | ❌ Erros: {erros_pre_gol_v2}\n"
        f"🎯 Taxa de acerto: {taxa_pre_gol_v2}\n"
        f"💰 Lucro simulado: {lucro_pre_gol_v2:+.2f} un.\n"
        f"📊 ROI Pré-gol V2: {roi_pre_gol_v2}\n"
        f"📌 Resultado por faixa de odd:\n{resumo_faixas_pre_gol_v2}\n"
        f"📏 Maturidade: {maturidade_pre_gol_v2} ({n_pre_gol_v2}/100)\n\n"
        "🤖 Worker funcionando normalmente.\n"
        "🧪 Resultados experimentais; nenhuma aposta é automática."
    )


def talvez_enviar_relatorio_diario():
    if not RELATORIO_DIARIO_ATIVO:
        return False
    try:
        fuso = ZoneInfo(RELATORIO_DIARIO_FUSO)
    except Exception:
        fuso = timezone.utc
    agora_local = datetime.now(timezone.utc).astimezone(fuso)
    horario_alvo = (RELATORIO_DIARIO_HORA, RELATORIO_DIARIO_MINUTO)
    if (agora_local.hour, agora_local.minute) < horario_alvo:
        return False
    data_texto = agora_local.date().isoformat()
    if relatorio_ja_enviado(data_texto):
        return False
    mensagem = montar_relatorio_diario(agora_local)
    if not enviar_alerta_telegram(mensagem):
        return False
    registrar_relatorio_enviado(data_texto, agora_local)
    log(f"Relatório diário enviado ({RELATORIO_DIARIO_FUSO})")
    return True


def validar_ambiente():
    faltantes = []
    if not SPORTMONKS_TOKEN:
        faltantes.append("SPORTMONKS_TOKEN")
    if not GITHUB_TOKEN:
        faltantes.append("GITHUB_TOKEN")
    if not GITHUB_REPO:
        faltantes.append("GITHUB_REPO")
    if faltantes:
        raise RuntimeError("VariÃ¡veis ausentes: " + ", ".join(faltantes))

def ciclo():
    df = ler_monitoramento_github()
    jogos, status = buscar_jogos_live()

    if status != 200:
        log(f"SportMonks status {status}")
        return False

    if not jogos:
        jogos_fd, status_fd = buscar_jogos_football_data()

        if status_fd == 200:
            log(
                f"football-data.org fallback: "
                f"{len(jogos_fd)} jogos encontrados"
            )

            salvar_agenda_football_data(jogos_fd)

            for partida in jogos_fd[:5]:
                casa = partida.get("homeTeam", {}).get("name", "?")
                fora = partida.get("awayTeam", {}).get("name", "?")
                data = partida.get("utcDate", "?")
                estado = partida.get("status", "?")

                log(
                    f"football-data.org: {casa} x {fora} "
                    f"• {data} • {estado}"
                )
        else:
            log(
                f"football-data.org fallback status {status_fd}"
            )

    ativos = [jogo.get("id") for jogo in jogos]
    alterou = False
    processados = 0
    bloqueados = 0

    for jogo in jogos:
        try:
            df, mudou, detalhe = atualizar_snapshot(df, jogo)
            if mudou:
                alterou = True
                processados += 1
            else:
                bloqueados += 1
                log(f"Fixture {jogo.get('id')}: {detalhe}")
        except Exception as exc:
            log(f"Erro fixture {jogo.get('id')}: {exc}")

    df, finalizou = finalizar_desaparecidos(df, ativos)
    alterou = alterou or finalizou

    if alterou:
        ok = salvar_monitoramento_github(df)
        log("PersistÃªncia GitHub: " + ("OK" if ok else "FALHOU"))
    revisar_validacoes_pendentes_worker()
    log(
        f"Varredura: {len(jogos)} ao vivo â€¢ "
        f"{processados} processados â€¢ {bloqueados} bloqueados"
    )
    return True

def main():
    validar_ambiente()

    log(
        "Coletor híbrido iniciado: "
        "SportMonks + API-Football Pro controlada "
        f"({'ATIVA' if APIFOOTBALL_ATIVA and APIFOOTBALL_KEY else 'DESATIVADA'})"
    )
    log(
        f"V4.2 silencioso ativo: {VERSAO_FILTRO_V42}; "
        f"V4.3 silencioso ativo: {VERSAO_FILTRO_V43}; "
        f"V4.4 silencioso ativo: {VERSAO_FILTRO_V44}; "
        f"Pré-gol experimental "
        f"{'ATIVO' if PRE_GOL_EXPERIMENTAL_ATIVO else 'PAUSADO'}; "
        f"Telegram Pré-gol "
        f"{'ATIVO' if PRE_GOL_TELEGRAM_ATIVO else 'PAUSADO'}; "
        f"Pré-gol V2 próximo time a marcar "
        f"{'ATIVO' if PRE_GOL_V2_ATIVO else 'PAUSADO'}; "
        f"Telegram Pré-gol V2 "
        f"{'ATIVO' if PRE_GOL_V2_TELEGRAM_ATIVO else 'PAUSADO'}; "
        f"piloto real V4.1 "
        f"{'ATIVO' if V41_PILOTO_TELEGRAM_ATIVO else 'PAUSADO'}"
    )

    proxima_api_football = 0.0

    while True:
        inicio = time.time()

        try:
            sportmonks_ok = ciclo()
            sentinela_registrar(
                "sportmonks",
                sportmonks_ok is not False,
                "Consulta da fonte SportMonks.",
            )
        except Exception as exc:
            log(
                f"Erro geral SportMonks: {exc}"
            )
            sentinela_registrar(
                "sportmonks", False, f"Erro geral: {exc}"
            )

        agora = time.time()

        if (
            APIFOOTBALL_ATIVA
            and
            APIFOOTBALL_KEY
            and agora >= proxima_api_football
        ):
            intervalo_api_football = APIFOOTBALL_INTERVALO_SEGUNDOS
            try:
                intervalo_api_football = ciclo_apifootball()
            except Exception as exc:
                log(
                    f"Erro geral API-Football: {exc}"
                )
                sentinela_registrar(
                    "api_football", False, f"Erro geral: {exc}"
                )

            proxima_api_football = (
                time.time()
                + max(60, int(intervalo_api_football or APIFOOTBALL_INTERVALO_SEGUNDOS))
            )

        try:
            talvez_enviar_relatorio_diario()
        except Exception as exc:
            log(f"Erro no relatório diário: {exc}")

        sentinela_verificar_inatividade()

        gasto = (
            time.time()
            - inicio
        )

        time.sleep(
            max(
                10,
                INTERVALO_SEGUNDOS - gasto
            )
        )

if __name__ == "__main__":
    main()
