import streamlit as st
import requests
import pandas as pd

from datetime import date, timedelta, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="Smart Sports Analyzer",
    page_icon="⚽",
    layout="wide"
)


st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, #0b1020 0%, #111827 100%);
        color: #f3f4f6;
    }

    .block-container {
        max-width: 1450px;
        padding-top: 1.5rem;
        padding-bottom: 4rem;
    }

    h1, h2, h3 {
        color: #f8fafc !important;
        letter-spacing: -0.02em;
    }

    h1 {
        font-size: 3rem !important;
        font-weight: 800 !important;
    }

    p, label, span {
        color: #d1d5db;
    }

    [data-testid="stMetric"] {
        background: rgba(31, 41, 55, 0.86);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 18px;
        padding: 18px 20px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.16);
    }

    [data-testid="stMetricLabel"] {
        color: #9ca3af;
    }

    [data-testid="stMetricValue"] {
        color: #ffffff;
        font-weight: 800;
    }

    button[data-baseweb="tab"] {
        border-radius: 12px 12px 0 0;
        padding: 12px 16px;
    }

    button[data-baseweb="tab"] p {
        font-weight: 650;
    }

    [data-testid="stAlert"] {
        border-radius: 16px;
    }

    [data-testid="stDataFrame"] {
        border-radius: 16px;
        overflow: hidden;
    }

    .stButton > button {
        border-radius: 12px;
        font-weight: 700;
        min-height: 44px;
    }

    hr {
        border-color: rgba(148, 163, 184, 0.15);
    }
    </style>
    """,
    unsafe_allow_html=True
)


TOKEN = st.secrets["SPORTMONKS_TOKEN"]

try:
    APIFOOTBALL_KEY = st.secrets["APIFOOTBALL_KEY"]
except Exception:
    APIFOOTBALL_KEY = ""
BASE_URL = "https://api.sportmonks.com/v3/football"
ARQUIVO_HISTORICO = Path("historico_partidas.csv")
ARQUIVO_ALERTAS = Path("historico_alertas.csv")
ARQUIVO_VALIDACAO = Path("validacao_alertas.csv")
ARQUIVO_MONITORAMENTO = Path("monitoramento_oportunidades.csv")
try:
    GITHUB_MONITORAMENTO_PATH = st.secrets.get(
        "GITHUB_MONITORAMENTO_PATH",
        "data/monitoramento_oportunidades.csv"
    )
except Exception:
    GITHUB_MONITORAMENTO_PATH = "data/monitoramento_oportunidades.csv"

# Persistência remota opcional via GitHub.
# Configure no .streamlit/secrets.toml ou no Streamlit Cloud:
# GITHUB_TOKEN = "..."
# GITHUB_REPO = "usuario/repositorio"
# GITHUB_BRANCH = "main"
# GITHUB_VALIDACAO_PATH = "data/validacao_alertas.csv"
try:
    GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")
except Exception:
    GITHUB_TOKEN = ""

try:
    GITHUB_REPO = st.secrets.get(
        "GITHUB_REPO", "ehvvlc-stack/smart-sport-analyzer"
    )
except Exception:
    GITHUB_REPO = "ehvvlc-stack/smart-sport-analyzer"

try:
    GITHUB_BRANCH = st.secrets.get("GITHUB_BRANCH", "main")
except Exception:
    GITHUB_BRANCH = "main"

try:
    GITHUB_VALIDACAO_PATH = st.secrets.get(
        "GITHUB_VALIDACAO_PATH",
        "data/validacao_alertas.csv"
    )
except Exception:
    GITHUB_VALIDACAO_PATH = "data/validacao_alertas.csv"

LIGAS = {
    271: "Superliga",
    501: "Premiership",
    513: "Premiership Play-Offs",
    1659: "Superliga Play-offs"
}

FIXTURE_REPLAY = 19700205

if "historico_live" not in st.session_state:
    st.session_state.historico_live = {}

if "sim_historico" not in st.session_state:
    st.session_state.sim_historico = []

if "ultimo_nivel_alerta" not in st.session_state:
    st.session_state.ultimo_nivel_alerta = {}

if "ultimo_nivel_simulador" not in st.session_state:
    st.session_state.ultimo_nivel_simulador = None

if "demo_validacao_criada" not in st.session_state:
    st.session_state.demo_validacao_criada = False

st.title("⚽ Analisador Esportivo Inteligente")
st.caption(
    "Monitor automático de domínio geral, momento recente e alertas estatísticos"
)


def requisicao(url, params):
    try:
        resposta = requests.get(
            url,
            params=params,
            timeout=20
        )

        if resposta.status_code != 200:
            return None, resposta.status_code

        return resposta.json(), 200

    except requests.exceptions.RequestException:
        return None, -1


def buscar_fixture(
    fixture_id,
    incluir_eventos=False
):
    url = f"{BASE_URL}/fixtures/{fixture_id}"

    include = (
        "participants;"
        "scores;"
        "statistics.type;"
        "state"
    )

    if incluir_eventos:
        include += ";events.type"

    params = {
        "api_token": TOKEN,
        "include": include
    }

    dados, status = requisicao(
        url,
        params
    )

    if status != 200:
        return None

    return dados.get("data", {})


def identificar_times(jogo):
    casa = "Casa"
    visitante = "Visitante"

    ids = {
        "home": None,
        "away": None
    }

    nomes_por_id = {}

    for participante in jogo.get(
        "participants",
        []
    ):
        pid = participante.get("id")
        nome = participante.get("name", "Time")

        nomes_por_id[pid] = nome

        local = participante.get(
            "meta", {}
        ).get("location")

        if local == "home":
            casa = nome
            ids["home"] = pid

        elif local == "away":
            visitante = nome
            ids["away"] = pid

    return casa, visitante, ids, nomes_por_id


def placar_atual(jogo):
    gols_home = 0
    gols_away = 0

    for placar in jogo.get("scores", []):
        if placar.get("description") == "CURRENT":
            score = placar.get("score", {})
            lado = score.get("participant")

            if lado == "home":
                gols_home = score.get("goals", 0)

            elif lado == "away":
                gols_away = score.get("goals", 0)

    return gols_home, gols_away


def ler_estatisticas(jogo, ids):
    dados = {
        "home": {
            "possession": 0,
            "corners": 0,
            "dribbles": 0,
            "yellow": 0,
            "red": 0
        },
        "away": {
            "possession": 0,
            "corners": 0,
            "dribbles": 0,
            "yellow": 0,
            "red": 0
        }
    }

    for item in jogo.get("statistics", []):
        participant_id = item.get("participant_id")

        if participant_id == ids["home"]:
            lado = "home"

        elif participant_id == ids["away"]:
            lado = "away"

        else:
            continue

        tipo = str(
            item.get("type", {}).get("name", "")
        ).strip().lower()

        valor = item.get(
            "data", {}
        ).get("value", 0)

        try:
            valor = float(valor)
        except (TypeError, ValueError):
            valor = 0

        if "corner" in tipo or "escanteio" in tipo:
            dados[lado]["corners"] = valor

        elif "possession" in tipo or "posse" in tipo:
            dados[lado]["possession"] = valor

        elif "successful dribble" in tipo or "drible" in tipo:
            dados[lado]["dribbles"] = valor

        elif "yellowred" in tipo or "yellow-red" in tipo:
            dados[lado]["red"] += valor

        elif (
            "redcard" in tipo
            or "red card" in tipo
            or "cartão vermelho" in tipo
        ):
            dados[lado]["red"] += valor

        elif (
            "yellowcard" in tipo
            or "yellow card" in tipo
            or "cartão amarelo" in tipo
        ):
            dados[lado]["yellow"] = valor

    return dados


def participacao(a, b):
    total = a + b

    if total <= 0:
        return 50.0

    return (a / total) * 100


def calcular_indice(home, away):
    posse_h = participacao(
        home["possession"],
        away["possession"]
    )

    posse_a = 100 - posse_h

    corners_h = participacao(
        home["corners"],
        away["corners"]
    )

    corners_a = 100 - corners_h

    dribles_h = participacao(
        home["dribbles"],
        away["dribbles"]
    )

    dribles_a = 100 - dribles_h

    disciplina_h = max(
        0,
        100
        - home["yellow"] * 2
        - home["red"] * 12
    )

    disciplina_a = max(
        0,
        100
        - away["yellow"] * 2
        - away["red"] * 12
    )

    bruto_h = (
        posse_h * 0.35
        + corners_h * 0.35
        + dribles_h * 0.20
        + disciplina_h * 0.10
    )

    bruto_a = (
        posse_a * 0.35
        + corners_a * 0.35
        + dribles_a * 0.20
        + disciplina_a * 0.10
    )

    total = bruto_h + bruto_a

    if total <= 0:
        return 50.0, 50.0

    indice_h = (bruto_h / total) * 100
    indice_a = 100 - indice_h

    return round(indice_h, 1), round(indice_a, 1)


def preparar_eventos(
    jogo,
    nomes_por_id
):
    linhas = []

    for evento in jogo.get("events", []):
        minuto = (
            evento.get("minute", 0)
            or 0
        )

        extra = evento.get("extra_minute")

        participante_id = evento.get(
            "participant_id"
        )

        time = nomes_por_id.get(
            participante_id,
            "Sem time"
        )

        tipo = (
            evento.get("type", {}).get("name")
            if isinstance(
                evento.get("type"),
                dict
            )
            else None
        )

        if not tipo:
            tipo = evento.get(
                "addition",
                "Evento"
            )

        jogador = evento.get(
            "player_name",
            ""
        )

        resultado = evento.get(
            "result",
            ""
        )

        tempo = (
            f"{minuto}+{extra}'"
            if extra
            else f"{minuto}'"
        )

        linhas.append(
            {
                "minuto_num": minuto,
                "Tempo": tempo,
                "Time": time,
                "Evento": tipo,
                "Jogador": jogador,
                "Resultado": resultado
            }
        )

    linhas.sort(
        key=lambda x: x["minuto_num"]
    )

    return linhas


def pontuar_evento(evento):
    nome = str(
        evento["Evento"]
    ).lower()

    if "goal" in nome:
        return 8

    if "red" in nome:
        return -6

    if "yellow" in nome:
        return -2

    if "substitution" in nome:
        return 1

    return 1


def pressao_eventos(
    eventos,
    minuto_atual,
    casa,
    visitante,
    janela=10
):
    inicio_janela = max(
        0,
        minuto_atual - janela
    )

    recentes = [
        e
        for e in eventos
        if inicio_janela
        < e["minuto_num"]
        <= minuto_atual
    ]

    pontos_casa = 0
    pontos_visitante = 0

    for evento in recentes:
        pontos = pontuar_evento(
            evento
        )

        if evento["Time"] == casa:
            pontos_casa += pontos

        elif evento["Time"] == visitante:
            pontos_visitante += pontos

    positivos_casa = max(
        0,
        pontos_casa
    )

    positivos_visitante = max(
        0,
        pontos_visitante
    )

    soma = (
        positivos_casa
        + positivos_visitante
    )

    if soma == 0:
        indice_casa = 50
        indice_visitante = 50

    else:
        indice_casa = (
            positivos_casa / soma
        ) * 100

        indice_visitante = (
            100 - indice_casa
        )

    diferenca = (
        pontos_casa
        - pontos_visitante
    )

    if diferenca >= 6:
        leitura = (
            f"🔥 Momento recente forte: {casa}"
        )

    elif diferenca <= -6:
        leitura = (
            f"🔥 Momento recente forte: {visitante}"
        )

    elif diferenca >= 3:
        leitura = (
            f"📈 Momento recente favorável: {casa}"
        )

    elif diferenca <= -3:
        leitura = (
            f"📈 Momento recente favorável: {visitante}"
        )

    else:
        leitura = (
            "⚖️ Momento recente equilibrado"
        )

    return {
        "indice_casa": round(
            indice_casa,
            1
        ),
        "indice_visitante": round(
            indice_visitante,
            1
        ),
        "pontos_casa": pontos_casa,
        "pontos_visitante": pontos_visitante,
        "leitura": leitura,
        "recentes": recentes
    }


def minuto_estimado(jogo):
    """
    Tenta obter o minuto real sem assumir 90 quando o clock não vem na API.

    Ordem:
    1) clock/minute do state;
    2) campos de período, quando disponíveis;
    3) maior minuto dos eventos;
    4) estimativa pelo horário de início, apenas como fallback conservador.

    Retorna None se não houver informação suficiente.
    """
    estado = jogo.get(
        "state",
        {}
    ) or {}

    candidatos = []

    clock = estado.get(
        "clock"
    )

    if isinstance(clock, dict):
        candidatos.extend(
            [
                clock.get("minute"),
                clock.get("minutes"),
            ]
        )
    else:
        candidatos.append(clock)

    candidatos.extend(
        [
            estado.get("minute"),
            estado.get("minutes"),
        ]
    )

    periodos = jogo.get(
        "periods",
        []
    ) or []

    for periodo in periodos:
        if not isinstance(periodo, dict):
            continue

        candidatos.extend(
            [
                periodo.get("minute"),
                periodo.get("minutes"),
                periodo.get("time"),
            ]
        )

    for valor in candidatos:
        try:
            minuto = int(
                float(valor)
            )

            if 0 <= minuto <= 130:
                return minuto
        except Exception:
            pass

    # Se o provedor não envia clock, os eventos ainda podem
    # dar uma referência segura do andamento da partida.
    minutos_eventos = []

    for evento in jogo.get(
        "events",
        []
    ) or []:
        try:
            minuto_evento = int(
                float(
                    evento.get(
                        "minute",
                        0
                    ) or 0
                )
            )

            if 0 <= minuto_evento <= 130:
                minutos_eventos.append(
                    minuto_evento
                )
        except Exception:
            pass

    if minutos_eventos:
        return max(
            minutos_eventos
        )

    # Último fallback: aproximação pelo horário real desde o início.
    # Serve principalmente para começar a acompanhar cedo quando
    # ainda não ocorreu nenhum evento oficial.
    inicio = jogo.get(
        "starting_at"
    )

    if inicio:
        try:
            inicio_dt = pd.to_datetime(
                inicio,
                utc=True
            )

            agora_utc = pd.Timestamp.now(
                tz="UTC"
            )

            corridos = (
                agora_utc - inicio_dt
            ).total_seconds() / 60

            estado_txt = " ".join(
                [
                    str(
                        estado.get(
                            "name",
                            ""
                        )
                    ),
                    str(
                        estado.get(
                            "short_name",
                            ""
                        )
                    ),
                    str(
                        estado.get(
                            "developer_name",
                            ""
                        )
                    ),
                ]
            ).lower()

            # No segundo tempo, desconta aproximadamente o intervalo.
            if (
                "2nd" in estado_txt
                or "second" in estado_txt
                or "2º" in estado_txt
                or "2nd_half" in estado_txt
            ):
                corridos -= 15

            minuto_estimado_inicio = int(
                max(
                    0,
                    min(
                        90,
                        corridos
                    )
                )
            )

            if 0 <= minuto_estimado_inicio <= 90:
                return minuto_estimado_inicio

        except Exception:
            pass

    return None

def combinar_indices(
    dominio_h,
    dominio_a,
    momento_h,
    momento_a,
    home=None,
    away=None
):
    combinado_h = (
        dominio_h * 0.70
        + momento_h * 0.30
    )

    combinado_a = (
        dominio_a * 0.70
        + momento_a * 0.30
    )

    total = (
        combinado_h
        + combinado_a
    )

    if total <= 0:
        return 50.0, 50.0

    final_h = (
        combinado_h / total
    ) * 100

    final_a = (
        100 - final_h
    )

    return (
        round(final_h, 1),
        round(final_a, 1)
    )



def gerar_alerta_hibrido(
    casa,
    visitante,
    combinado_h,
    combinado_a,
    momento_h,
    momento_a,
    home,
    away
):
    """
    Alerta experimental de intensidade estatística.
    Não é previsão de gol nem recomendação de aposta.
    """

    if combinado_h >= combinado_a:
        time = casa
        indice = combinado_h
        momento = momento_h
        stats_time = home
        stats_adv = away
    else:
        time = visitante
        indice = combinado_a
        momento = momento_a
        stats_time = away
        stats_adv = home

    vantagem_corners = (
        stats_time["corners"] - stats_adv["corners"]
    )

    posse = stats_time["possession"]

    if (
        indice >= 62
        and momento >= 65
        and (
            posse >= 55
            or vantagem_corners >= 2
        )
    ):
        return {
            "nivel": "ALTA",
            "icone": "🔥",
            "texto": (
                f"Pressão estatística consistente de {time}: "
                f"índice geral {indice:.1f}% e momento recente {momento:.1f}%."
            )
        }

    if (
        indice >= 57
        and momento >= 60
    ):
        return {
            "nivel": "MÉDIA",
            "icone": "📈",
            "texto": (
                f"{time} apresenta vantagem estatística recente "
                f"({indice:.1f}% no índice geral)."
            )
        }

    return {
        "nivel": "BAIXA",
        "icone": "⚖️",
        "texto": (
            "Sem sinal estatístico forte neste momento."
        )
    }


def salvar_no_csv(
    fixture_id,
    casa,
    visitante,
    gols_h,
    gols_a,
    indice_h,
    indice_a,
    home,
    away
):
    linha = pd.DataFrame(
        [
            {
                "data_hora":
                    datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),

                "fixture_id":
                    fixture_id,

                "casa":
                    casa,

                "visitante":
                    visitante,

                "gols_casa":
                    gols_h,

                "gols_visitante":
                    gols_a,

                "indice_casa":
                    indice_h,

                "indice_visitante":
                    indice_a,

                "posse_casa":
                    home["possession"],

                "posse_visitante":
                    away["possession"],

                "escanteios_casa":
                    home["corners"],

                "escanteios_visitante":
                    away["corners"]
            }
        ]
    )

    if ARQUIVO_HISTORICO.exists():
        linha.to_csv(
            ARQUIVO_HISTORICO,
            mode="a",
            header=False,
            index=False
        )

    else:
        linha.to_csv(
            ARQUIVO_HISTORICO,
            index=False
        )


def registrar_live(
    fixture_id,
    casa,
    visitante,
    gols_h,
    gols_a,
    indice_h,
    indice_a,
    home,
    away
):
    if fixture_id not in st.session_state.historico_live:
        st.session_state.historico_live[
            fixture_id
        ] = []

    historico = st.session_state.historico_live[
        fixture_id
    ]

    snapshot = {
        "hora":
            datetime.now().strftime(
                "%H:%M:%S"
            ),
        "indice_home":
            indice_h,
        "indice_away":
            indice_a
    }

    if historico:
        ultimo = historico[-1]

        if (
            ultimo["indice_home"]
            == snapshot["indice_home"]
            and
            ultimo["indice_away"]
            == snapshot["indice_away"]
        ):
            return

    historico.append(snapshot)

    salvar_no_csv(
        fixture_id,
        casa,
        visitante,
        gols_h,
        gols_a,
        indice_h,
        indice_a,
        home,
        away
    )

    if len(historico) > 40:
        st.session_state.historico_live[
            fixture_id
        ] = historico[-40:]



def classificar_pressao_live(
    combinado_h,
    combinado_a,
    momento_h,
    momento_a,
    casa,
    visitante
):
    if combinado_h >= combinado_a:
        dominante = casa
        indice = combinado_h
        momento = momento_h
    else:
        dominante = visitante
        indice = combinado_a
        momento = momento_a

    diferenca = abs(combinado_h - combinado_a)

    if diferenca >= 25 and momento >= 60:
        return "ALTA", "🔥", dominante

    if diferenca >= 12 and momento >= 58:
        return "MODERADA", "📈", dominante

    return "BAIXA", "⚖️", dominante


def barra_pressao_html(
    casa,
    visitante,
    valor_casa,
    valor_visitante
):
    total = valor_casa + valor_visitante

    if total <= 0:
        pct_casa = 50
        pct_visitante = 50
    else:
        pct_casa = (valor_casa / total) * 100
        pct_visitante = 100 - pct_casa

    st.markdown(
        f"""
        <div style="
            display:flex;
            width:100%;
            height:18px;
            border-radius:999px;
            overflow:hidden;
            border:1px solid rgba(148,163,184,0.20);
            margin:8px 0 4px 0;
        ">
            <div style="
                width:{pct_casa:.1f}%;
                background:#ef4444;
            "></div>
            <div style="
                width:{pct_visitante:.1f}%;
                background:#3b82f6;
            "></div>
        </div>
        <div style="
            display:flex;
            justify-content:space-between;
            font-size:0.88rem;
            color:#94a3b8;
            margin-bottom:14px;
        ">
            <span>{casa} {pct_casa:.1f}%</span>
            <span>{pct_visitante:.1f}% {visitante}</span>
        </div>
        """,
        unsafe_allow_html=True
    )



def ler_alertas_historico():
    colunas = [
        "data_hora",
        "fixture_id",
        "jogo",
        "minuto",
        "placar",
        "nivel_anterior",
        "nivel_novo",
        "time_destaque",
        "indice",
        "momento_10_min",
        "qualidade_score",
        "qualidade_nivel",
        "origem"
    ]

    if not ARQUIVO_ALERTAS.exists():
        return pd.DataFrame(columns=colunas)

    try:
        df = pd.read_csv(
            ARQUIVO_ALERTAS,
            dtype=object
        )
    except Exception:
        return pd.DataFrame(columns=colunas)

    for coluna in colunas:
        if coluna not in df.columns:
            df[coluna] = ""

    return df[colunas].astype("object")


def salvar_alerta_csv(
    fixture_id,
    casa,
    visitante,
    minuto,
    placar,
    nivel_anterior,
    nivel_novo,
    dominante,
    indice,
    momento,
    posse_dominante=50,
    vantagem_escanteios=0,
    origem="REAL"
):
    qualidade = calcular_qualidade_alerta(
        indice,
        momento,
        posse_dominante,
        vantagem_escanteios
    )

    linha = pd.DataFrame(
        [
            {
                "data_hora": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "fixture_id": fixture_id,
                "jogo": f"{casa} x {visitante}",
                "minuto": minuto,
                "placar": placar,
                "nivel_anterior": nivel_anterior,
                "nivel_novo": nivel_novo,
                "time_destaque": dominante,
                "indice": round(indice, 1),
                "momento_10_min": round(momento, 1),
                "qualidade_score": qualidade["score"],
                "qualidade_nivel": qualidade["nivel"],
                "origem": origem
            }
        ]
    )

    historico = ler_alertas_historico()

    historico = pd.concat(
        [historico, linha],
        ignore_index=True
    )

    historico.to_csv(
        ARQUIVO_ALERTAS,
        index=False
    )



def registrar_transicao_alerta(
    fixture_id,
    casa,
    visitante,
    minuto,
    gols_h,
    gols_a,
    nivel,
    dominante,
    combinado_h,
    combinado_a,
    momento_h,
    momento_a,
    home=None,
    away=None
):
    anterior = st.session_state.ultimo_nivel_alerta.get(
        fixture_id
    )

    st.session_state.ultimo_nivel_alerta[
        fixture_id
    ] = nivel

    if anterior is None:
        if nivel == "ALTA":
            if combinado_h >= combinado_a:
                indice = combinado_h
                momento = momento_h
            else:
                indice = combinado_a
                momento = momento_a

            posse_dominante = 50
            vantagem_escanteios = 0

            if home is not None and away is not None:
                if combinado_h >= combinado_a:
                    posse_dominante = home.get(
                        "possession",
                        50
                    )
                    vantagem_escanteios = (
                        home.get("corners", 0)
                        - away.get("corners", 0)
                    )
                else:
                    posse_dominante = away.get(
                        "possession",
                        50
                    )
                    vantagem_escanteios = (
                        away.get("corners", 0)
                        - home.get("corners", 0)
                    )

            salvar_alerta_csv(
                fixture_id,
                casa,
                visitante,
                minuto,
                f"{gols_h} x {gols_a}",
                "INICIAL",
                nivel,
                dominante,
                indice,
                momento,
                posse_dominante,
                vantagem_escanteios,
                "REAL"
            )

            criar_validacao_alerta_alta(
                fixture_id,
                casa,
                visitante,
                minuto,
                gols_h,
                gols_a,
                dominante,
                indice,
                momento,
                posse_dominante,
                vantagem_escanteios
            )

        return

    if anterior == nivel:
        return

    if combinado_h >= combinado_a:
        indice = combinado_h
        momento = momento_h
    else:
        indice = combinado_a
        momento = momento_a

    posse_dominante = 50
    vantagem_escanteios = 0

    if home is not None and away is not None:
        if combinado_h >= combinado_a:
            posse_dominante = home.get(
                "possession",
                50
            )
            vantagem_escanteios = (
                home.get("corners", 0)
                - away.get("corners", 0)
            )
        else:
            posse_dominante = away.get(
                "possession",
                50
            )
            vantagem_escanteios = (
                away.get("corners", 0)
                - home.get("corners", 0)
            )

    salvar_alerta_csv(
        fixture_id,
        casa,
        visitante,
        minuto,
        f"{gols_h} x {gols_a}",
        anterior,
        nivel,
        dominante,
        indice,
        momento,
        posse_dominante,
        vantagem_escanteios,
        "REAL"
    )

    if nivel == "ALTA":
        criar_validacao_alerta_alta(
            fixture_id,
            casa,
            visitante,
            minuto,
            gols_h,
            gols_a,
            dominante,
            indice,
            momento,
            posse_dominante,
            vantagem_escanteios
        )








def baixar_monitoramento_github():
    """
    Recupera o CSV remoto de monitoramento no GitHub.
    Retorna DataFrame ou None.
    """
    if not persistencia_github_ativa():
        return None

    url = (
        f"https://api.github.com/repos/{GITHUB_REPO}/contents/"
        f"{GITHUB_MONITORAMENTO_PATH}"
    )

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    try:
        resposta = requests.get(
            url,
            headers=headers,
            params={"ref": GITHUB_BRANCH},
            timeout=20
        )

        if resposta.status_code == 404:
            return None

        if resposta.status_code != 200:
            return None

        payload = resposta.json()
        conteudo_b64 = payload.get("content", "")

        if not conteudo_b64:
            return None

        import base64
        from io import StringIO

        texto_csv = base64.b64decode(
            conteudo_b64
        ).decode("utf-8-sig")

        return pd.read_csv(
            StringIO(texto_csv),
            dtype=object
        )

    except Exception:
        return None


def ler_monitoramento_oportunidades():
    colunas = [
        "id_snapshot",
        "data_hora",
        "fixture_id",
        "jogo",
        "minuto",
        "bucket_5min",
        "placar",
        "nivel",
        "time_destaque",
        "indice_destaque",
        "diferenca",
        "momento_destaque",
        "posse_destaque",
        "vantagem_corners",
        "status_monitoramento",
        "data_hora_finalizacao",
        "placar_final",
        "placar_final_origem",
    ]

    if not ARQUIVO_MONITORAMENTO.exists():
        remoto = baixar_monitoramento_github()

        if remoto is not None:
            for coluna in colunas:
                if coluna not in remoto.columns:
                    remoto[coluna] = ""

            remoto = remoto[colunas].astype("object")

            try:
                remoto.to_csv(
                    ARQUIVO_MONITORAMENTO,
                    index=False
                )
            except Exception:
                pass

            return remoto

        return pd.DataFrame(columns=colunas)

    try:
        df = pd.read_csv(
            ARQUIVO_MONITORAMENTO,
            dtype=object
        )
    except Exception:
        return pd.DataFrame(columns=colunas)

    for coluna in colunas:
        if coluna not in df.columns:
            df[coluna] = ""

    return df[colunas].astype("object")


def salvar_monitoramento_github(df):
    if not persistencia_github_ativa():
        return False

    import base64

    url = (
        f"https://api.github.com/repos/{GITHUB_REPO}/contents/"
        f"{GITHUB_MONITORAMENTO_PATH}"
    )

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    sha = None

    try:
        atual = requests.get(
            url,
            headers=headers,
            params={"ref": GITHUB_BRANCH},
            timeout=20
        )

        if atual.status_code == 200:
            sha = atual.json().get("sha")

        csv_bytes = df.to_csv(
            index=False
        ).encode("utf-8")

        payload = {
            "message": "Atualiza monitoramento de oportunidades",
            "content": base64.b64encode(
                csv_bytes
            ).decode("ascii"),
            "branch": GITHUB_BRANCH,
        }

        if sha:
            payload["sha"] = sha

        resposta = requests.put(
            url,
            headers=headers,
            json=payload,
            timeout=25
        )

        return resposta.status_code in (200, 201)

    except Exception:
        return False


def salvar_monitoramento_oportunidades(df):
    df.to_csv(
        ARQUIVO_MONITORAMENTO,
        index=False
    )

    sucesso_remoto = salvar_monitoramento_github(
        df
    )

    st.session_state[
        "monitoramento_github_ultimo_status"
    ] = sucesso_remoto


def registrar_snapshot_monitoramento(
    fixture_id,
    casa,
    visitante,
    minuto,
    gols_h,
    gols_a,
    nivel,
    dominante,
    combinado_h,
    combinado_a,
    momento_h,
    momento_a,
    home,
    away,
):
    """
    Grava no máximo 1 snapshot por jogo a cada bloco de 5 minutos.
    Não faz chamadas extras às APIs; usa apenas os dados já calculados
    pelo monitor ao vivo.
    """
    if minuto is None:
        return

    try:
        minuto_int = max(
            0,
            int(minuto)
        )
    except Exception:
        return

    bucket = minuto_int // 5
    id_snapshot = f"{fixture_id}-{bucket}"

    df = ler_monitoramento_oportunidades()

    if combinado_h >= combinado_a:
        indice = combinado_h
        momento_destaque = momento_h
        posse_destaque = home.get(
            "possession",
            50
        )
        vantagem_corners = (
            home.get("corners", 0)
            - away.get("corners", 0)
        )
    else:
        indice = combinado_a
        momento_destaque = momento_a
        posse_destaque = away.get(
            "possession",
            50
        )
        vantagem_corners = (
            away.get("corners", 0)
            - home.get("corners", 0)
        )

    mascara_snapshot = (
        df["id_snapshot"].astype(str)
        .eq(id_snapshot)
        if not df.empty
        else pd.Series(dtype=bool)
    )

    if (
        not df.empty
        and mascara_snapshot.any()
    ):
        idx_snapshot = df.index[
            mascara_snapshot
        ][-1]

        df.at[
            idx_snapshot,
            "data_hora"
        ] = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        df.at[
            idx_snapshot,
            "minuto"
        ] = minuto_int

        df.at[
            idx_snapshot,
            "placar"
        ] = f"{gols_h} x {gols_a}"

        df.at[
            idx_snapshot,
            "nivel"
        ] = nivel

        df.at[
            idx_snapshot,
            "time_destaque"
        ] = dominante

        df.at[
            idx_snapshot,
            "indice_destaque"
        ] = round(
            float(indice),
            1
        )

        df.at[
            idx_snapshot,
            "diferenca"
        ] = round(
            abs(
                float(combinado_h)
                - float(combinado_a)
            ),
            1
        )

        df.at[
            idx_snapshot,
            "momento_destaque"
        ] = round(
            float(momento_destaque),
            1
        )

        df.at[
            idx_snapshot,
            "posse_destaque"
        ] = round(
            float(posse_destaque),
            1
        )

        df.at[
            idx_snapshot,
            "vantagem_corners"
        ] = round(
            float(vantagem_corners),
            1
        )

        df.at[
            idx_snapshot,
            "status_monitoramento"
        ] = "AO_VIVO"

        salvar_monitoramento_oportunidades(
            df
        )

        return

    nova = pd.DataFrame(
        [
            {
                "id_snapshot": id_snapshot,
                "data_hora": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "fixture_id": fixture_id,
                "jogo": f"{casa} x {visitante}",
                "minuto": minuto_int,
                "bucket_5min": bucket,
                "placar": f"{gols_h} x {gols_a}",
                "nivel": nivel,
                "time_destaque": dominante,
                "indice_destaque": round(
                    float(indice),
                    1
                ),
                "diferenca": round(
                    abs(
                        float(combinado_h)
                        - float(combinado_a)
                    ),
                    1
                ),
                "momento_destaque": round(
                    float(momento_destaque),
                    1
                ),
                "posse_destaque": round(
                    float(posse_destaque),
                    1
                ),
                "vantagem_corners": round(
                    float(vantagem_corners),
                    1
                ),
                "status_monitoramento": "AO_VIVO",
                "data_hora_finalizacao": "",
                "placar_final": "",
                "placar_final_origem": "",
            }
        ]
    )

    df = pd.concat(
        [df, nova],
        ignore_index=True
    )

    salvar_monitoramento_oportunidades(
        df
    )



def atualizar_status_monitoramento_jogos(
    fixture_ids_ativos
):
    """
    Atualiza o estado dos jogos já monitorados sem fazer chamadas extras de API.

    Regra conservadora:
    - se o fixture está na lista ao vivo, fica AO_VIVO;
    - se sumiu da lista, só é considerado FINALIZADO quando:
      * o último snapshot foi no minuto 85+ e já se passaram 5 minutos; ou
      * já se passaram 25 minutos desde o último snapshot.

    Isso reduz o risco de confundir intervalo/instabilidade temporária com fim de jogo.
    """
    df = ler_monitoramento_oportunidades()

    if df.empty:
        return

    ativos = {
        str(fid)
        for fid in fixture_ids_ativos
        if fid is not None
    }

    alterou = False
    agora = datetime.now()

    fixtures = (
        df["fixture_id"]
        .astype(str)
        .dropna()
        .unique()
        .tolist()
    )

    for fixture in fixtures:
        mascara = (
            df["fixture_id"]
            .astype(str)
            .eq(str(fixture))
        )

        jogo_df = df[mascara].copy()

        if jogo_df.empty:
            continue

        if str(fixture) in ativos:
            status_atual = (
                jogo_df["status_monitoramento"]
                .astype(str)
            )

            if not status_atual.eq("AO_VIVO").all():
                df.loc[
                    mascara,
                    "status_monitoramento"
                ] = "AO_VIVO"

                df.loc[
                    mascara,
                    "data_hora_finalizacao"
                ] = ""

                alterou = True

            continue

        tempos = pd.to_datetime(
            jogo_df["data_hora"],
            errors="coerce"
        )

        if tempos.notna().any():
            idx_ultimo = tempos.idxmax()
            ultimo_horario = tempos.loc[idx_ultimo]
        else:
            idx_ultimo = jogo_df.index[-1]
            ultimo_horario = pd.NaT

        minuto_ultimo = pd.to_numeric(
            pd.Series(
                [df.at[idx_ultimo, "minuto"]]
            ),
            errors="coerce"
        ).iloc[0]

        minutos_sem_ver = None

        if pd.notna(ultimo_horario):
            minutos_sem_ver = (
                agora - ultimo_horario.to_pydatetime()
            ).total_seconds() / 60

        deve_finalizar = False

        if minutos_sem_ver is not None:
            if (
                pd.notna(minuto_ultimo)
                and float(minuto_ultimo) >= 85
                and minutos_sem_ver >= 5
            ):
                deve_finalizar = True

            elif minutos_sem_ver >= 25:
                deve_finalizar = True

        if deve_finalizar:
            ja_finalizado = (
                jogo_df["status_monitoramento"]
                .astype(str)
                .eq("FINALIZADO")
                .all()
            )

            if not ja_finalizado:
                df.loc[
                    mascara,
                    "status_monitoramento"
                ] = "FINALIZADO"

                df.loc[
                    mascara,
                    "data_hora_finalizacao"
                ] = agora.strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                placar_ultimo = str(
                    df.at[
                        idx_ultimo,
                        "placar"
                    ]
                )

                placar_final_atual = str(
                    df.at[
                        idx_ultimo,
                        "placar_final"
                    ]
                ).strip()

                if (
                    not placar_final_atual
                    or placar_final_atual.lower()
                    in {"nan", "none"}
                ):
                    df.loc[
                        mascara,
                        "placar_final"
                    ] = placar_ultimo

                    df.loc[
                        mascara,
                        "placar_final_origem"
                    ] = "ULTIMO_OBSERVADO"

                alterou = True

    if alterou:
        salvar_monitoramento_oportunidades(
            df
        )




def corrigir_placar_final_monitoramento(
    fixture_id,
    gols_casa,
    gols_visitante
):
    df = ler_monitoramento_oportunidades()

    if df.empty:
        return False

    mascara = (
        df["fixture_id"]
        .astype(str)
        .eq(str(fixture_id))
    )

    if not mascara.any():
        return False

    placar = (
        f"{int(gols_casa)} x "
        f"{int(gols_visitante)}"
    )

    df.loc[
        mascara,
        "placar_final"
    ] = placar

    df.loc[
        mascara,
        "placar_final_origem"
    ] = "MANUAL"

    salvar_monitoramento_oportunidades(
        df
    )

    return True


def diagnostico_finalizados_sem_alta():
    """
    Resume quão perto os jogos FINALIZADOS sem ALTA chegaram
    dos critérios atuais: diferença >= 25 e momento >= 60.
    Usa somente snapshots já gravados.
    """
    df = ler_monitoramento_oportunidades()

    if df.empty:
        return pd.DataFrame()

    linhas = []

    for fixture, grupo in df.groupby(
        df["fixture_id"].astype(str)
    ):
        grupo = grupo.copy()

        tempos = pd.to_datetime(
            grupo["data_hora"],
            errors="coerce"
        )

        if tempos.notna().any():
            idx_ultimo = tempos.idxmax()
        else:
            idx_ultimo = grupo.index[-1]

        status = str(
            df.at[
                idx_ultimo,
                "status_monitoramento"
            ]
        )

        chegou_alta = bool(
            grupo["nivel"]
            .astype(str)
            .eq("ALTA")
            .any()
        )

        if (
            status != "FINALIZADO"
            or chegou_alta
        ):
            continue

        diferencas = pd.to_numeric(
            grupo["diferenca"],
            errors="coerce"
        )

        momentos = pd.to_numeric(
            grupo["momento_destaque"],
            errors="coerce"
        )

        indices = pd.to_numeric(
            grupo["indice_destaque"],
            errors="coerce"
        )

        minutos = pd.to_numeric(
            grupo["minuto"],
            errors="coerce"
        )

        pico_diferenca = (
            float(diferencas.max())
            if diferencas.notna().any()
            else 0.0
        )

        pico_momento = (
            float(momentos.max())
            if momentos.notna().any()
            else 0.0
        )

        pico_indice = (
            float(indices.max())
            if indices.notna().any()
            else 0.0
        )

        # Distância normalizada até os dois critérios atuais.
        falta_diferenca = max(
            0.0,
            25.0 - pico_diferenca
        )

        falta_momento = max(
            0.0,
            60.0 - pico_momento
        )

        # Quanto menor, mais perto de ALTA.
        distancia_total = (
            falta_diferenca
            + falta_momento
        )

        if distancia_total <= 5:
            faixa = "QUASE ALTA"
        elif distancia_total <= 15:
            faixa = "PRÓXIMO"
        else:
            faixa = "LONGE"

        jogo = str(
            grupo["jogo"].iloc[-1]
        )

        time_destaque = str(
            grupo["time_destaque"].iloc[
                diferencas.fillna(-1).idxmax()
                if diferencas.notna().any()
                else -1
            ]
        ) if False else str(
            grupo["time_destaque"].iloc[-1]
        )

        ultimo_minuto = (
            int(minutos.max())
            if minutos.notna().any()
            else None
        )

        linhas.append(
            {
                "fixture_id": fixture,
                "jogo": jogo,
                "minuto_final_monitorado": ultimo_minuto,
                "nivel_maximo": (
                    "MODERADA"
                    if grupo["nivel"]
                    .astype(str)
                    .eq("MODERADA")
                    .any()
                    else "BAIXA"
                ),
                "pico_indice": round(
                    pico_indice,
                    1
                ),
                "pico_diferenca": round(
                    pico_diferenca,
                    1
                ),
                "pico_momento": round(
                    pico_momento,
                    1
                ),
                "faltou_diferenca": round(
                    falta_diferenca,
                    1
                ),
                "faltou_momento": round(
                    falta_momento,
                    1
                ),
                "distancia_total": round(
                    distancia_total,
                    1
                ),
                "faixa": faixa,
            }
        )

    if not linhas:
        return pd.DataFrame()

    resultado = pd.DataFrame(
        linhas
    ).sort_values(
        [
            "distancia_total",
            "pico_diferenca",
            "pico_momento",
        ],
        ascending=[
            True,
            False,
            False,
        ]
    )

    return resultado


def resumo_cobertura_monitoramento():
    df = ler_monitoramento_oportunidades()

    vazio = {
        "jogos": 0,
        "com_alta": 0,
        "sem_alta": 0,
        "taxa_alta": 0.0,
        "snapshots": 0,
        "em_acompanhamento": 0,
        "finalizados": 0,
        "finalizados_sem_alta": 0,
        "finalizados_com_alta": 0,
        "taxa_alta_finalizados": 0.0,
    }

    if df.empty:
        return vazio

    fixture_txt = df["fixture_id"].astype(str)

    resumo_jogos = []

    for fixture, grupo in df.groupby(
        fixture_txt
    ):
        grupo = grupo.copy()

        tempos = pd.to_datetime(
            grupo["data_hora"],
            errors="coerce"
        )

        if tempos.notna().any():
            idx_ultimo = tempos.idxmax()
        else:
            idx_ultimo = grupo.index[-1]

        status = str(
            df.at[
                idx_ultimo,
                "status_monitoramento"
            ]
        )

        chegou_alta = bool(
            grupo["nivel"]
            .astype(str)
            .eq("ALTA")
            .any()
        )

        resumo_jogos.append(
            {
                "fixture_id": fixture,
                "status": status,
                "chegou_alta": chegou_alta,
            }
        )

    jogos = len(resumo_jogos)

    com_alta = sum(
        1
        for item in resumo_jogos
        if item["chegou_alta"]
    )

    sem_alta = max(
        0,
        jogos - com_alta
    )

    em_acompanhamento = sum(
        1
        for item in resumo_jogos
        if item["status"] == "AO_VIVO"
    )

    finalizados = sum(
        1
        for item in resumo_jogos
        if item["status"] == "FINALIZADO"
    )

    finalizados_sem_alta = sum(
        1
        for item in resumo_jogos
        if (
            item["status"] == "FINALIZADO"
            and not item["chegou_alta"]
        )
    )

    finalizados_com_alta = sum(
        1
        for item in resumo_jogos
        if (
            item["status"] == "FINALIZADO"
            and item["chegou_alta"]
        )
    )

    taxa_alta = (
        com_alta / jogos * 100
        if jogos > 0
        else 0.0
    )

    taxa_alta_finalizados = (
        finalizados_com_alta
        / finalizados
        * 100
        if finalizados > 0
        else 0.0
    )

    return {
        "jogos": jogos,
        "com_alta": com_alta,
        "sem_alta": sem_alta,
        "taxa_alta": taxa_alta,
        "snapshots": len(df),
        "em_acompanhamento": em_acompanhamento,
        "finalizados": finalizados,
        "finalizados_sem_alta": finalizados_sem_alta,
        "finalizados_com_alta": finalizados_com_alta,
        "taxa_alta_finalizados": taxa_alta_finalizados,
    }



def persistencia_github_ativa():
    return bool(
        GITHUB_TOKEN
        and GITHUB_REPO
        and GITHUB_VALIDACAO_PATH
    )


def baixar_validacao_github():
    """
    Baixa o CSV remoto do GitHub. Retorna DataFrame ou None.
    """
    if not persistencia_github_ativa():
        return None

    url = (
        f"https://api.github.com/repos/{GITHUB_REPO}/contents/"
        f"{GITHUB_VALIDACAO_PATH}"
    )

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    params = {
        "ref": GITHUB_BRANCH
    }

    try:
        resposta = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=20
        )

        if resposta.status_code == 404:
            return None

        if resposta.status_code != 200:
            return None

        payload = resposta.json()
        conteudo_b64 = payload.get("content", "")

        if not conteudo_b64:
            # Arquivos maiores deixam de vir em base64 pela API de conteúdo.
            # Solicita então o conteúdo bruto, mantendo suporte a repositório
            # privado por meio do mesmo token.
            resposta_bruta = requests.get(
                url,
                headers={
                    **headers,
                    "Accept": "application/vnd.github.raw+json",
                },
                params=params,
                timeout=30,
            )
            if resposta_bruta.status_code != 200:
                return None
            from io import StringIO
            return pd.read_csv(
                StringIO(resposta_bruta.content.decode("utf-8-sig")),
                dtype=object,
            )

        import base64
        from io import StringIO

        texto_csv = base64.b64decode(
            conteudo_b64
        ).decode("utf-8-sig")

        return pd.read_csv(
            StringIO(texto_csv),
            dtype=object
        )

    except Exception:
        return None


def baixar_csv_github_caminho(caminho):
    """Lê um CSV arbitrário do mesmo repositório usado pelo worker."""
    if not GITHUB_REPO:
        return None
    caminho_limpo = str(caminho).lstrip("/")

    # Primeira opção: leitura pública direta. Ela não depende do token local,
    # evita o limite de 1 MB da API de conteúdo e funciona para o repositório
    # público usado pelo projeto.
    url_bruta = (
        f"https://raw.githubusercontent.com/{GITHUB_REPO}/"
        f"{GITHUB_BRANCH}/{caminho_limpo}"
    )
    try:
        resposta_bruta = requests.get(url_bruta, timeout=30)
        if resposta_bruta.status_code == 200 and resposta_bruta.content:
            from io import StringIO
            return pd.read_csv(
                StringIO(resposta_bruta.content.decode("utf-8-sig")),
                dtype=object,
            )
    except Exception:
        pass

    # Segunda opção: API autenticada, necessária se o repositório passar a
    # ser privado no futuro.
    if not GITHUB_TOKEN:
        return None
    url = (
        f"https://api.github.com/repos/{GITHUB_REPO}/contents/"
        f"{caminho_limpo}"
    )
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    try:
        resposta = requests.get(
            url,
            headers=headers,
            params={"ref": GITHUB_BRANCH},
            timeout=20,
        )
        if resposta.status_code != 200:
            return None
        conteudo = resposta.json().get("content", "")
        if not conteudo:
            resposta_bruta = requests.get(
                url,
                headers={
                    **headers,
                    "Accept": "application/vnd.github.raw+json",
                },
                params={"ref": GITHUB_BRANCH},
                timeout=30,
            )
            if resposta_bruta.status_code != 200:
                return None
            from io import StringIO
            return pd.read_csv(
                StringIO(resposta_bruta.content.decode("utf-8-sig")),
                dtype=object,
            )
        import base64
        from io import StringIO
        texto = base64.b64decode(conteudo).decode("utf-8-sig")
        return pd.read_csv(StringIO(texto), dtype=object)
    except Exception:
        return None


def salvar_validacao_github(df):
    """
    Salva o CSV no GitHub. Retorna True/False.
    Mantém o arquivo local como fallback.
    """
    if not persistencia_github_ativa():
        return False

    import base64

    url = (
        f"https://api.github.com/repos/{GITHUB_REPO}/contents/"
        f"{GITHUB_VALIDACAO_PATH}"
    )

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    sha = None

    try:
        atual = requests.get(
            url,
            headers=headers,
            params={"ref": GITHUB_BRANCH},
            timeout=20
        )

        if atual.status_code == 200:
            sha = atual.json().get("sha")

        csv_bytes = df.to_csv(
            index=False
        ).encode("utf-8")

        payload = {
            "message": "Atualiza validação automática",
            "content": base64.b64encode(
                csv_bytes
            ).decode("ascii"),
            "branch": GITHUB_BRANCH,
        }

        if sha:
            payload["sha"] = sha

        resposta = requests.put(
            url,
            headers=headers,
            json=payload,
            timeout=25
        )

        return resposta.status_code in (200, 201)

    except Exception:
        return False


def validar_backup_validacao(df):
    """
    Valida se um CSV possui a estrutura mínima esperada antes de restaurar
    a base de validações.
    """
    colunas_obrigatorias = {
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
        "gol_time_destaque_5_min",
        "gol_time_destaque_10_min",
        "escanteio_time_destaque_5_min",
        "escanteio_time_destaque_10_min",
        "status",
    }

    faltantes = sorted(
        colunas_obrigatorias - set(df.columns)
    )

    return len(faltantes) == 0, faltantes


def ler_validacoes():
    colunas = [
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
        "status"
    ]

    # O worker do Railway grava no GitHub. Quando a persistência remota está
    # configurada, o GitHub é a fonte principal e o CSV local funciona como
    # cache/fallback. Assim sinais novos aparecem sem apagar arquivos à mão.
    if persistencia_github_ativa():
        remoto = baixar_validacao_github()
        if remoto is not None:
            for coluna in colunas:
                if coluna not in remoto.columns:
                    remoto[coluna] = ""
            remoto = remoto[colunas].astype("object")
            try:
                remoto.to_csv(ARQUIVO_VALIDACAO, index=False)
            except Exception:
                pass
            return remoto

    if not ARQUIVO_VALIDACAO.exists():
        remoto = baixar_validacao_github()

        if remoto is not None:
            for coluna in colunas:
                if coluna not in remoto.columns:
                    remoto[coluna] = ""

            remoto = remoto[colunas].astype("object")

            # Recria também o cache local.
            try:
                remoto.to_csv(
                    ARQUIVO_VALIDACAO,
                    index=False
                )
            except Exception:
                pass

            return remoto

        return pd.DataFrame(columns=colunas)

    try:
        df = pd.read_csv(
            ARQUIVO_VALIDACAO,
            dtype=object
        )
    except Exception:
        return pd.DataFrame(columns=colunas)

    for coluna in colunas:
        if coluna not in df.columns:
            df[coluna] = ""

    return df[colunas].astype("object")


def salvar_validacoes(df):
    # Sempre salva localmente primeiro.
    df.to_csv(
        ARQUIVO_VALIDACAO,
        index=False
    )

    # Se configurado, replica no GitHub.
    salvar_validacao_github(
        df
    )


def atualizar_resultados_financeiros(df):
    """Calcula o resultado das entradas simuladas já registradas."""
    if df.empty:
        return df, False

    alterou = False

    for idx in df.index:
        odd = pd.to_numeric(
            pd.Series([df.at[idx, "odd_simulada"]]),
            errors="coerce"
        ).iloc[0]
        stake = pd.to_numeric(
            pd.Series([df.at[idx, "stake_simulada"]]),
            errors="coerce"
        ).iloc[0]

        if pd.isna(odd) or pd.isna(stake) or odd <= 1 or stake <= 0:
            continue

        desfecho = str(df.at[idx, "gol_ate_10_min"]).strip().upper()

        if desfecho == "SIM":
            resultado = "GREEN"
            lucro = round(float(stake) * (float(odd) - 1), 2)
        elif desfecho in {"NÃO", "NAO"}:
            resultado = "RED"
            lucro = round(-float(stake), 2)
        else:
            resultado = "ACOMPANHANDO"
            lucro = ""

        if (
            str(df.at[idx, "resultado_financeiro"]) != resultado
            or str(df.at[idx, "lucro_prejuizo"]) != str(lucro)
        ):
            df.at[idx, "resultado_financeiro"] = resultado
            df.at[idx, "lucro_prejuizo"] = lucro
            alterou = True

    return df, alterou


def criar_validacao_alerta_alta(
    fixture_id,
    casa,
    visitante,
    minuto,
    gols_h,
    gols_a,
    dominante,
    indice,
    momento,
    posse_dominante=50,
    vantagem_escanteios=0
):
    df = ler_validacoes()

    if not df.empty:
        fixture_num = pd.to_numeric(
            df["fixture_id"],
            errors="coerce"
        )

        minuto_num = pd.to_numeric(
            df["minuto_alerta"],
            errors="coerce"
        )

        duplicado = (
            (fixture_num == fixture_id)
            & (minuto_num == minuto)
            & (df["status"].astype(str) != "DEMO")
        ).any()

        if duplicado:
            return

    agora = datetime.now()

    qualidade = calcular_qualidade_alerta(
        indice,
        momento,
        posse_dominante,
        vantagem_escanteios
    )

    id_alerta = (
        f"{fixture_id}-"
        f"{agora.strftime('%Y%m%d%H%M%S')}"
    )

    nova = pd.DataFrame(
        [
            {
                "id_alerta": id_alerta,
                "data_hora_alerta": agora.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "fixture_id": fixture_id,
                "jogo": f"{casa} x {visitante}",
                "minuto_alerta": minuto,
                "placar_alerta": f"{gols_h} x {gols_a}",
                "time_destaque": dominante,
                "indice_alerta": round(indice, 1),
                "momento_10_min": round(momento, 1),
                "qualidade_score": qualidade["score"],
                "qualidade_nivel": qualidade["nivel"],
                "gol_ate_5_min": "PENDENTE",
                "gol_ate_10_min": "PENDENTE",
                "time_gol": "",
                "minuto_gol": "",
                "minutos_apos_alerta": "",
                "resultado_gol": "PENDENTE",
                "gol_time_destaque_5_min": "PENDENTE",
                "gol_time_destaque_10_min": "PENDENTE",
                "escanteio_ate_5_min": "PENDENTE",
                "escanteio_ate_10_min": "PENDENTE",
                "escanteio_time_destaque_5_min": "PENDENTE",
                "escanteio_time_destaque_10_min": "PENDENTE",
                "primeiro_escanteio_time": "",
                "primeiro_escanteio_minuto": "",
                "minutos_ate_escanteio": "",
                "mercado_simulado": "",
                "odd_simulada": "",
                "stake_simulada": "",
                "resultado_financeiro": "NÃO REGISTRADA",
                "lucro_prejuizo": "",
                "status": "ACOMPANHANDO"
            }
        ]
    )

    df = pd.concat(
        [df, nova],
        ignore_index=True
    )

    salvar_validacoes(df)


def atualizar_validacoes_jogo(
    fixture_id,
    minuto_atual,
    eventos
):
    df = ler_validacoes()

    if df.empty:
        return

    fixture_num = pd.to_numeric(
        df["fixture_id"],
        errors="coerce"
    )

    indices = df.index[
        (fixture_num == fixture_id)
        & (df["status"].astype(str) == "ACOMPANHANDO")
    ].tolist()

    if not indices:
        return

    alterou = False

    for idx in indices:
        try:
            minuto_alerta = int(
                float(df.at[idx, "minuto_alerta"])
            )
        except Exception:
            continue

        time_destaque = str(
            df.at[idx, "time_destaque"]
        )

        gols_depois = []

        for evento in eventos:
            nome = str(
                evento.get("Evento", "")
            ).lower()

            if "goal" not in nome:
                continue

            try:
                minuto_evento = int(
                    evento.get("minuto_num", 0)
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
            key=lambda e: e.get(
                "minuto_num",
                999
            )
        )

        primeiro_gol = (
            gols_depois[0]
            if gols_depois
            else None
        )

        # Escanteios após o alerta
        escanteios_depois = []

        for evento in eventos:
            nome_evento = str(
                evento.get("Evento", "")
            ).lower()

            if (
                "corner" not in nome_evento
                and "escanteio" not in nome_evento
            ):
                continue

            try:
                minuto_evento = int(
                    evento.get("minuto_num", 0)
                )
            except Exception:
                continue

            if (
                minuto_alerta
                < minuto_evento
                <= minuto_alerta + 10
            ):
                escanteios_depois.append(evento)

        escanteios_depois.sort(
            key=lambda e: e.get("minuto_num", 999)
        )

        primeiro_escanteio = (
            escanteios_depois[0]
            if escanteios_depois
            else None
        )

        if primeiro_escanteio:
            minuto_corner = int(
                primeiro_escanteio.get("minuto_num", 0)
            )
            delta_corner = minuto_corner - minuto_alerta
            time_corner = str(
                primeiro_escanteio.get("Time", "")
            )
            corner_destaque = (
                time_corner == time_destaque
            )

            df.at[idx, "primeiro_escanteio_time"] = time_corner
            df.at[idx, "primeiro_escanteio_minuto"] = minuto_corner
            df.at[idx, "minutos_ate_escanteio"] = delta_corner

            if delta_corner <= 5:
                df.at[idx, "escanteio_ate_5_min"] = "SIM"
                df.at[
                    idx,
                    "escanteio_time_destaque_5_min"
                ] = "SIM" if corner_destaque else "NÃO"

            if delta_corner <= 10:
                df.at[idx, "escanteio_ate_10_min"] = "SIM"
                df.at[
                    idx,
                    "escanteio_time_destaque_10_min"
                ] = "SIM" if corner_destaque else "NÃO"

            alterou = True

        else:
            if (
                minuto_atual >= minuto_alerta + 5
                and str(
                    df.at[idx, "escanteio_ate_5_min"]
                ) == "PENDENTE"
            ):
                df.at[idx, "escanteio_ate_5_min"] = "NÃO"
                df.at[
                    idx,
                    "escanteio_time_destaque_5_min"
                ] = "NÃO"
                alterou = True

            if (
                minuto_atual >= minuto_alerta + 10
                and str(
                    df.at[idx, "escanteio_ate_10_min"]
                ) == "PENDENTE"
            ):
                df.at[idx, "escanteio_ate_10_min"] = "NÃO"
                df.at[
                    idx,
                    "escanteio_time_destaque_10_min"
                ] = "NÃO"
                alterou = True

        if primeiro_gol:
            minuto_gol = int(
                primeiro_gol.get(
                    "minuto_num",
                    0
                )
            )

            delta = (
                minuto_gol
                - minuto_alerta
            )

            time_gol = str(
                primeiro_gol.get(
                    "Time",
                    ""
                )
            )

            marcou_destaque = (
                time_gol == time_destaque
            )

            df.at[idx, "time_gol"] = time_gol
            df.at[idx, "minuto_gol"] = minuto_gol
            df.at[idx, "minutos_apos_alerta"] = delta

            if marcou_destaque:
                df.at[idx, "resultado_gol"] = "TIME_DESTAQUE"
            else:
                df.at[idx, "resultado_gol"] = "ADVERSARIO"

            if delta <= 5:
                df.at[idx, "gol_ate_5_min"] = "SIM"

                df.at[
                    idx,
                    "gol_time_destaque_5_min"
                ] = (
                    "SIM"
                    if marcou_destaque
                    else "NÃO"
                )

            if delta <= 10:
                df.at[idx, "gol_ate_10_min"] = "SIM"

                df.at[
                    idx,
                    "gol_time_destaque_10_min"
                ] = (
                    "SIM"
                    if marcou_destaque
                    else "NÃO"
                )

            df.at[idx, "status"] = "VALIDADO_COM_GOL"
            alterou = True

        else:
            if (
                minuto_atual >= minuto_alerta + 5
                and str(
                    df.at[
                        idx,
                        "gol_ate_5_min"
                    ]
                ) == "PENDENTE"
            ):
                df.at[idx, "gol_ate_5_min"] = "NÃO"
                df.at[
                    idx,
                    "gol_time_destaque_5_min"
                ] = "NÃO"
                alterou = True

            if minuto_atual >= minuto_alerta + 10:
                df.at[idx, "gol_ate_10_min"] = "NÃO"
                df.at[
                    idx,
                    "gol_time_destaque_10_min"
                ] = "NÃO"
                df.at[idx, "resultado_gol"] = "SEM_GOL"
                df.at[idx, "status"] = "ENCERRADO_SEM_GOL"
                alterou = True

    if alterou:
        salvar_validacoes(df)


def criar_demo_validacao():
    df = ler_validacoes()

    if (
        not df.empty
        and (
            df["status"].astype(str)
            == "DEMO"
        ).any()
    ):
        return False

    agora = datetime.now()

    demo = pd.DataFrame(
        [
            {
                "id_alerta": "DEMO-ALTA",
                "data_hora_alerta": agora.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "fixture_id": 0,
                "jogo": "Time A x Time B",
                "minuto_alerta": 60,
                "placar_alerta": "0 x 0",
                "time_destaque": "Time A",
                "indice_alerta": 68.1,
                "momento_10_min": 70.0,
                "qualidade_score": 72.5,
                "qualidade_nivel": "MUITO FORTE",
                "gol_ate_5_min": "SIM",
                "gol_ate_10_min": "SIM",
                "time_gol": "Time A",
                "minuto_gol": 64,
                "minutos_apos_alerta": 4,
                "resultado_gol": "TIME_DESTAQUE",
                "gol_time_destaque_5_min": "SIM",
                "gol_time_destaque_10_min": "SIM",
                "escanteio_ate_5_min": "SIM",
                "escanteio_ate_10_min": "SIM",
                "escanteio_time_destaque_5_min": "SIM",
                "escanteio_time_destaque_10_min": "SIM",
                "primeiro_escanteio_time": "Time A",
                "primeiro_escanteio_minuto": 62,
                "minutos_ate_escanteio": 2,
                "status": "DEMO"
            }
        ]
    )

    df = pd.concat(
        [df, demo],
        ignore_index=True
    )

    salvar_validacoes(df)
    return True



def criar_demo_gol_adversario():
    df = ler_validacoes()

    if (
        not df.empty
        and (
            df["id_alerta"].astype(str)
            == "DEMO-ADVERSARIO"
        ).any()
    ):
        return False

    agora = datetime.now()

    demo = pd.DataFrame(
        [
            {
                "id_alerta": "DEMO-ADVERSARIO",
                "data_hora_alerta": agora.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "fixture_id": 0,
                "jogo": "Time A x Time B",
                "minuto_alerta": 70,
                "placar_alerta": "1 x 0",
                "time_destaque": "Time A",
                "indice_alerta": 66.0,
                "momento_10_min": 68.0,
                "qualidade_score": 66.0,
                "qualidade_nivel": "MUITO FORTE",
                "gol_ate_5_min": "SIM",
                "gol_ate_10_min": "SIM",
                "time_gol": "Time B",
                "minuto_gol": 73,
                "minutos_apos_alerta": 3,
                "resultado_gol": "ADVERSARIO",
                "gol_time_destaque_5_min": "NÃO",
                "gol_time_destaque_10_min": "NÃO",
                "escanteio_ate_5_min": "SIM",
                "escanteio_ate_10_min": "SIM",
                "escanteio_time_destaque_5_min": "NÃO",
                "escanteio_time_destaque_10_min": "NÃO",
                "primeiro_escanteio_time": "Time B",
                "primeiro_escanteio_minuto": 72,
                "minutos_ate_escanteio": 2,
                "status": "DEMO"
            }
        ]
    )

    df = pd.concat(
        [df, demo],
        ignore_index=True
    )

    salvar_validacoes(df)
    return True


def limpar_demo_validacao():
    df = ler_validacoes()

    if df.empty:
        return

    df = df[
        df["status"].astype(str)
        != "DEMO"
    ].copy()

    salvar_validacoes(df)



def classificar_resultado_validacao(row):
    resultado = str(
        row.get("resultado_gol", "")
    )

    if resultado == "TIME_DESTAQUE":
        return "🟢 GOL DO TIME EM DESTAQUE"

    if resultado == "ADVERSARIO":
        return "🔴 GOL DO ADVERSÁRIO"

    if resultado == "SEM_GOL":
        return "⚪ NENHUM GOL"

    return "⏳ EM ACOMPANHAMENTO"


def resumo_resultados_validacao(df):
    if df.empty:
        return {
            "total": 0,
            "gol_destaque": 0,
            "gol_adversario": 0,
            "sem_gol": 0,
            "pendentes": 0,
            "taxa_destaque": 0.0,
            "taxa_adversario": 0.0,
            "taxa_sem_gol": 0.0
        }

    resultados = df[
        "resultado_gol"
    ].astype(str)

    gol_destaque = int(
        (resultados == "TIME_DESTAQUE").sum()
    )

    gol_adversario = int(
        (resultados == "ADVERSARIO").sum()
    )

    sem_gol = int(
        (resultados == "SEM_GOL").sum()
    )

    concluidos = (
        gol_destaque
        + gol_adversario
        + sem_gol
    )

    pendentes = max(
        0,
        len(df) - concluidos
    )

    if concluidos > 0:
        taxa_destaque = (
            gol_destaque / concluidos
        ) * 100

        taxa_adversario = (
            gol_adversario / concluidos
        ) * 100

        taxa_sem_gol = (
            sem_gol / concluidos
        ) * 100
    else:
        taxa_destaque = 0.0
        taxa_adversario = 0.0
        taxa_sem_gol = 0.0

    return {
        "total": len(df),
        "gol_destaque": gol_destaque,
        "gol_adversario": gol_adversario,
        "sem_gol": sem_gol,
        "pendentes": pendentes,
        "taxa_destaque": taxa_destaque,
        "taxa_adversario": taxa_adversario,
        "taxa_sem_gol": taxa_sem_gol
    }






def diagnostico_calibracao_alerta_alta(df):
    """
    Diagnóstico descritivo dos alertas ALTA reais já concluídos.
    Não altera os limites automaticamente.

    Importante:
    - avalia qualidade/precisão dos alertas já emitidos;
    - não consegue concluir se o modelo está 'rígido demais' sem um
      denominador de partidas/oportunidades monitoradas.
    """
    vazio = {
        "amostra": 0,
        "gol10": 0,
        "gol10_taxa": 0.0,
        "corner10": 0,
        "corner10_taxa": 0.0,
        "util10": 0,
        "util10_taxa": 0.0,
        "gol_adv": 0,
        "gol_adv_taxa": 0.0,
        "nivel": "AMOSTRA INSUFICIENTE",
        "icone": "🧪",
        "mensagem": (
            "Ainda não há alertas reais concluídos suficientes "
            "para avaliar a calibração."
        ),
    }

    if df.empty:
        return vazio

    base = df[
        df["status"].astype(str) != "DEMO"
    ].copy()

    if base.empty:
        return vazio

    gol10 = base["gol_time_destaque_10_min"].astype(str)
    corner10 = base["escanteio_time_destaque_10_min"].astype(str)

    concluidos = base[
        gol10.isin(["SIM", "NÃO"])
        & corner10.isin(["SIM", "NÃO"])
    ].copy()

    n = len(concluidos)

    if n == 0:
        return vazio

    gol10_s = concluidos[
        "gol_time_destaque_10_min"
    ].astype(str)

    corner10_s = concluidos[
        "escanteio_time_destaque_10_min"
    ].astype(str)

    resultado = concluidos[
        "resultado_gol"
    ].astype(str)

    gols = int((gol10_s == "SIM").sum())
    corners = int((corner10_s == "SIM").sum())

    util = int(
        (
            (gol10_s == "SIM")
            | (corner10_s == "SIM")
        ).sum()
    )

    gols_adv = int(
        (resultado == "ADVERSARIO").sum()
    )

    taxa_gol = gols / n * 100
    taxa_corner = corners / n * 100
    taxa_util = util / n * 100
    taxa_adv = gols_adv / n * 100

    if n < 10:
        nivel = "AMOSTRA INSUFICIENTE"
        icone = "🧪"
        mensagem = (
            f"Há {n} alerta(s) real(is) concluído(s). "
            "Aguarde pelo menos 10 para uma primeira leitura "
            "e, de preferência, 30+ antes de recalibrar limites."
        )

    elif taxa_util >= 65 and taxa_adv <= 20:
        nivel = "SELETIVIDADE BOA"
        icone = "✅"
        mensagem = (
            "Os alertas ALTA estão produzindo uma proporção forte de "
            "gol ou escanteio do time em destaque em até 10 minutos. "
            "Não há sinal imediato de que o corte esteja frouxo."
        )

    elif taxa_util >= 45 and taxa_adv <= 30:
        nivel = "CALIBRAÇÃO INTERMEDIÁRIA"
        icone = "⚖️"
        mensagem = (
            "A eficiência está em uma faixa intermediária. "
            "Vale continuar coletando dados antes de alterar os limites."
        )

    else:
        nivel = "POSSIVELMENTE FROUXO"
        icone = "⚠️"
        mensagem = (
            "A taxa de resposta favorável em até 10 minutos está baixa "
            "ou a incidência de gol adversário está elevada. "
            "Com amostra suficiente, pode valer endurecer o corte de ALTA."
        )

    return {
        "amostra": n,
        "gol10": gols,
        "gol10_taxa": taxa_gol,
        "corner10": corners,
        "corner10_taxa": taxa_corner,
        "util10": util,
        "util10_taxa": taxa_util,
        "gol_adv": gols_adv,
        "gol_adv_taxa": taxa_adv,
        "nivel": nivel,
        "icone": icone,
        "mensagem": mensagem,
    }


def tabela_validacoes_em_andamento(df):
    """
    Retorna apenas alertas REAIS ainda em acompanhamento,
    com uma leitura simples da próxima etapa esperada.
    """
    if df.empty:
        return pd.DataFrame()

    base = df[
        df["status"].astype(str).eq("ACOMPANHANDO")
    ].copy()

    if base.empty:
        return pd.DataFrame()

    def etapa(row):
        gol5 = str(row.get("gol_time_destaque_5_min", ""))
        corner5 = str(row.get("escanteio_time_destaque_5_min", ""))
        gol10 = str(row.get("gol_time_destaque_10_min", ""))
        corner10 = str(row.get("escanteio_time_destaque_10_min", ""))

        if gol5 == "PENDENTE" or corner5 == "PENDENTE":
            return "⏳ Aguardando fechar 5 min"

        if gol10 == "PENDENTE" or corner10 == "PENDENTE":
            return "🕒 Aguardando fechar 10 min"

        return "✅ Concluído"

    base["etapa_atual"] = base.apply(etapa, axis=1)

    colunas = [
        "data_hora_alerta",
        "jogo",
        "minuto_alerta",
        "placar_alerta",
        "time_destaque",
        "indice_alerta",
        "momento_10_min",
        "qualidade_score",
        "qualidade_nivel",
        "etapa_atual",
    ]

    existentes = [c for c in colunas if c in base.columns]

    return base[existentes].sort_values(
        "data_hora_alerta",
        ascending=False
    )


def resumo_status_validacao(df):
    """
    Mostra em que etapa estão os alertas REAIS:
    - aguardando completar a janela de 5 minutos;
    - janela de 5 min concluída e aguardando 10 minutos;
    - janelas de 5 e 10 minutos já concluídas.

    Registros DEMO não entram.
    """
    if df.empty:
        return {
            "reais": 0,
            "aguardando_5": 0,
            "aguardando_10": 0,
            "concluidos": 0,
        }

    base = df[
        df["status"].astype(str) != "DEMO"
    ].copy()

    if base.empty:
        return {
            "reais": 0,
            "aguardando_5": 0,
            "aguardando_10": 0,
            "concluidos": 0,
        }

    gol5 = base["gol_time_destaque_5_min"].astype(str)
    corner5 = base["escanteio_time_destaque_5_min"].astype(str)
    gol10 = base["gol_time_destaque_10_min"].astype(str)
    corner10 = base["escanteio_time_destaque_10_min"].astype(str)

    pendente_5 = (gol5 == "PENDENTE") | (corner5 == "PENDENTE")

    cinco_resolvido = (
        gol5.isin(["SIM", "NÃO"])
        & corner5.isin(["SIM", "NÃO"])
    )

    pendente_10 = (
        (gol10 == "PENDENTE")
        | (corner10 == "PENDENTE")
    )

    dez_resolvido = (
        gol10.isin(["SIM", "NÃO"])
        & corner10.isin(["SIM", "NÃO"])
    )

    aguardando_5 = int(pendente_5.sum())
    aguardando_10 = int(
        (cinco_resolvido & pendente_10).sum()
    )
    concluidos = int(dez_resolvido.sum())

    return {
        "reais": len(base),
        "aguardando_5": aguardando_5,
        "aguardando_10": aguardando_10,
        "concluidos": concluidos,
    }


def resumo_janelas_validacao(df):
    """
    Consolida o desempenho real dos alertas ALTA nas janelas de 5 e 10 minutos.
    Usa somente registros não-DEMO e apenas linhas em que cada campo já foi
    efetivamente validado como SIM/NÃO.
    """
    if df.empty:
        return {
            "concluidos": 0,
            "gol5": 0,
            "gol5_base": 0,
            "gol5_taxa": 0.0,
            "gol10": 0,
            "gol10_base": 0,
            "gol10_taxa": 0.0,
            "corner5": 0,
            "corner5_base": 0,
            "corner5_taxa": 0.0,
            "corner10": 0,
            "corner10_base": 0,
            "corner10_taxa": 0.0,
        }

    base = df[
        df["status"].astype(str) != "DEMO"
    ].copy()

    concluidos = base[
        base["resultado_gol"].astype(str).isin(
            ["TIME_DESTAQUE", "ADVERSARIO", "SEM_GOL"]
        )
    ].copy()

    def calcular(coluna):
        validos = base[
            base[coluna].astype(str).isin(["SIM", "NÃO"])
        ]
        acertos = int(
            (validos[coluna].astype(str) == "SIM").sum()
        )
        total = len(validos)
        taxa = acertos / total * 100 if total > 0 else 0.0
        return acertos, total, taxa

    gol5, gol5_base, gol5_taxa = calcular(
        "gol_time_destaque_5_min"
    )
    gol10, gol10_base, gol10_taxa = calcular(
        "gol_time_destaque_10_min"
    )
    corner5, corner5_base, corner5_taxa = calcular(
        "escanteio_time_destaque_5_min"
    )
    corner10, corner10_base, corner10_taxa = calcular(
        "escanteio_time_destaque_10_min"
    )

    return {
        "concluidos": len(concluidos),
        "gol5": gol5,
        "gol5_base": gol5_base,
        "gol5_taxa": gol5_taxa,
        "gol10": gol10,
        "gol10_base": gol10_base,
        "gol10_taxa": gol10_taxa,
        "corner5": corner5,
        "corner5_base": corner5_base,
        "corner5_taxa": corner5_taxa,
        "corner10": corner10,
        "corner10_base": corner10_base,
        "corner10_taxa": corner10_taxa,
    }


def tabela_faixas_desempenho(df):
    if df.empty:
        return pd.DataFrame()

    base = df.copy()

    base["indice_alerta_num"] = pd.to_numeric(
        base["indice_alerta"],
        errors="coerce"
    )

    base["momento_10_min_num"] = pd.to_numeric(
        base["momento_10_min"],
        errors="coerce"
    )

    base = base[
        base["resultado_gol"]
        .astype(str)
        .isin(
            [
                "TIME_DESTAQUE",
                "ADVERSARIO",
                "SEM_GOL"
            ]
        )
    ].copy()

    if base.empty:
        return pd.DataFrame()

    def faixa_indice(valor):
        if pd.isna(valor):
            return "Sem dado"
        if valor < 60:
            return "< 60"
        if valor < 65:
            return "60–64,9"
        if valor < 70:
            return "65–69,9"
        return "70+"

    def faixa_momento(valor):
        if pd.isna(valor):
            return "Sem dado"
        if valor < 60:
            return "< 60"
        if valor < 70:
            return "60–69,9"
        if valor < 80:
            return "70–79,9"
        return "80+"

    base["Faixa índice"] = base[
        "indice_alerta_num"
    ].apply(
        faixa_indice
    )

    base["Faixa momento"] = base[
        "momento_10_min_num"
    ].apply(
        faixa_momento
    )

    linhas = []

    for criterio, coluna in [
        ("Índice", "Faixa índice"),
        ("Momento 10 min", "Faixa momento")
    ]:
        for faixa, grupo in base.groupby(
            coluna,
            dropna=False
        ):
            total = len(grupo)

            destaque = int(
                (
                    grupo["resultado_gol"]
                    .astype(str)
                    == "TIME_DESTAQUE"
                ).sum()
            )

            adversario = int(
                (
                    grupo["resultado_gol"]
                    .astype(str)
                    == "ADVERSARIO"
                ).sum()
            )

            sem_gol = int(
                (
                    grupo["resultado_gol"]
                    .astype(str)
                    == "SEM_GOL"
                ).sum()
            )

            taxa = (
                destaque / total * 100
                if total > 0
                else 0
            )

            linhas.append(
                {
                    "Critério": criterio,
                    "Faixa": faixa,
                    "Alertas concluídos": total,
                    "Gol destaque": destaque,
                    "Gol adversário": adversario,
                    "Sem gol": sem_gol,
                    "Taxa gol destaque": round(
                        taxa,
                        1
                    )
                }
            )

    return pd.DataFrame(
        linhas
    )



def calcular_qualidade_alerta(
    indice,
    momento,
    posse=50,
    vantagem_escanteios=0
):
    """
    Índice experimental de qualidade do alerta.
    Ele NÃO é calibrado historicamente ainda.
    Serve como uma pontuação inicial para comparar alertas.
    """

    try:
        indice = float(indice)
    except Exception:
        indice = 50.0

    try:
        momento = float(momento)
    except Exception:
        momento = 50.0

    try:
        posse = float(posse)
    except Exception:
        posse = 50.0

    try:
        vantagem_escanteios = float(
            vantagem_escanteios
        )
    except Exception:
        vantagem_escanteios = 0.0

    pontos_indice = max(
        0,
        min(
            40,
            (indice - 50) * 2
        )
    )

    pontos_momento = max(
        0,
        min(
            35,
            (momento - 50) * 1.75
        )
    )

    pontos_posse = max(
        0,
        min(
            15,
            (posse - 50) * 1.0
        )
    )

    pontos_corners = max(
        0,
        min(
            10,
            vantagem_escanteios * 2.5
        )
    )

    score = (
        pontos_indice
        + pontos_momento
        + pontos_posse
        + pontos_corners
    )

    score = round(
        max(
            0,
            min(
                100,
                score
            )
        ),
        1
    )

    if score >= 80:
        nivel = "EXCEPCIONAL"
        icone = "🔥"
        estrelas = "⭐⭐⭐⭐"
    elif score >= 65:
        nivel = "MUITO FORTE"
        icone = "🚀"
        estrelas = "⭐⭐⭐"
    elif score >= 50:
        nivel = "FORTE"
        icone = "📈"
        estrelas = "⭐⭐"
    else:
        nivel = "COMUM"
        icone = "⚖️"
        estrelas = "⭐"

    return {
        "score": score,
        "nivel": nivel,
        "icone": icone,
        "estrelas": estrelas
    }


def resumo_qualidade_historica(df):
    """
    Resume desempenho real por faixa de qualidade.
    Usa somente registros concluídos e não-DEMO.
    """
    if df.empty:
        return pd.DataFrame()

    base = df.copy()

    if "qualidade_score" not in base.columns:
        return pd.DataFrame()

    base["qualidade_score_num"] = pd.to_numeric(
        base["qualidade_score"],
        errors="coerce"
    )

    base = base[
        base["resultado_gol"]
        .astype(str)
        .isin(
            [
                "TIME_DESTAQUE",
                "ADVERSARIO",
                "SEM_GOL"
            ]
        )
    ].copy()

    if base.empty:
        return pd.DataFrame()

    def faixa(score):
        if pd.isna(score):
            return "Sem score"
        if score >= 80:
            return "80–100 Excepcional"
        if score >= 65:
            return "65–79,9 Muito forte"
        if score >= 50:
            return "50–64,9 Forte"
        return "<50 Comum"

    base["Faixa qualidade"] = base[
        "qualidade_score_num"
    ].apply(faixa)

    linhas = []

    for faixa_nome, grupo in base.groupby(
        "Faixa qualidade",
        dropna=False
    ):
        total = len(grupo)

        gols_destaque = int(
            (
                grupo["resultado_gol"]
                .astype(str)
                == "TIME_DESTAQUE"
            ).sum()
        )

        gols_adversario = int(
            (
                grupo["resultado_gol"]
                .astype(str)
                == "ADVERSARIO"
            ).sum()
        )

        sem_gol = int(
            (
                grupo["resultado_gol"]
                .astype(str)
                == "SEM_GOL"
            ).sum()
        )

        corners_destaque = 0

        if (
            "escanteio_time_destaque_10_min"
            in grupo.columns
        ):
            corners_destaque = int(
                (
                    grupo[
                        "escanteio_time_destaque_10_min"
                    ].astype(str)
                    == "SIM"
                ).sum()
            )

        taxa_gol = (
            gols_destaque / total * 100
            if total > 0
            else 0
        )

        taxa_corner = (
            corners_destaque / total * 100
            if total > 0
            else 0
        )

        linhas.append(
            {
                "Faixa qualidade": faixa_nome,
                "Alertas concluídos": total,
                "Gol destaque": gols_destaque,
                "Gol adversário": gols_adversario,
                "Sem gol": sem_gol,
                "Taxa gol destaque": round(
                    taxa_gol,
                    1
                ),
                "Taxa corner destaque ≤10 min": round(
                    taxa_corner,
                    1
                )
            }
        )

    return pd.DataFrame(linhas)



def painel_desempenho_real(df_validacao):
    """
    Monta métricas apenas com registros REAIS e concluídos.
    Ignora DEMO e registros ainda pendentes.
    """

    if df_validacao.empty:
        return

    reais = df_validacao[
        df_validacao["status"].astype(str)
        != "DEMO"
    ].copy()

    if reais.empty:
        st.info(
            "Ainda não existem validações REAIS para calcular desempenho."
        )
        return

    concluidos = reais[
        reais["resultado_gol"]
        .astype(str)
        .isin(
            [
                "TIME_DESTAQUE",
                "ADVERSARIO",
                "SEM_GOL"
            ]
        )
    ].copy()

    pendentes = len(reais) - len(concluidos)

    st.write(
        "### 📊 Desempenho dos alertas REAIS"
    )

    m1, m2, m3, m4 = st.columns(4)

    m1.metric(
        "Alertas REAIS",
        len(reais)
    )

    m2.metric(
        "Concluídos",
        len(concluidos)
    )

    m3.metric(
        "Pendentes",
        pendentes
    )

    m4.metric(
        "Amostra concluída",
        (
            f"{(len(concluidos) / len(reais) * 100):.1f}%"
            if len(reais) > 0
            else "0.0%"
        )
    )

    if concluidos.empty:
        st.info(
            "Os alertas reais ainda estão em acompanhamento. "
            "As taxas aparecerão quando houver registros concluídos."
        )
        return

    resultados = concluidos[
        "resultado_gol"
    ].astype(str)

    gols_destaque = int(
        (resultados == "TIME_DESTAQUE").sum()
    )

    gols_adversario = int(
        (resultados == "ADVERSARIO").sum()
    )

    sem_gol = int(
        (resultados == "SEM_GOL").sum()
    )

    total = len(concluidos)

    taxa_destaque = (
        gols_destaque / total * 100
        if total > 0
        else 0
    )

    taxa_adversario = (
        gols_adversario / total * 100
        if total > 0
        else 0
    )

    taxa_sem_gol = (
        sem_gol / total * 100
        if total > 0
        else 0
    )

    g1, g2, g3 = st.columns(3)

    g1.metric(
        "🟢 Gol do destaque",
        f"{gols_destaque} ({taxa_destaque:.1f}%)"
    )

    g2.metric(
        "🔴 Gol do adversário",
        f"{gols_adversario} ({taxa_adversario:.1f}%)"
    )

    g3.metric(
        "⚪ Sem gol",
        f"{sem_gol} ({taxa_sem_gol:.1f}%)"
    )

    # Escanteios do time em destaque.
    if (
        "escanteio_time_destaque_5_min"
        in concluidos.columns
    ):
        base_corner5 = concluidos[
            concluidos[
                "escanteio_time_destaque_5_min"
            ]
            .astype(str)
            .isin(["SIM", "NÃO"])
        ]

        base_corner10 = concluidos[
            concluidos[
                "escanteio_time_destaque_10_min"
            ]
            .astype(str)
            .isin(["SIM", "NÃO"])
        ]

        corners5 = int(
            (
                base_corner5[
                    "escanteio_time_destaque_5_min"
                ].astype(str)
                == "SIM"
            ).sum()
        )

        corners10 = int(
            (
                base_corner10[
                    "escanteio_time_destaque_10_min"
                ].astype(str)
                == "SIM"
            ).sum()
        )

        taxa_corner5 = (
            corners5 / len(base_corner5) * 100
            if len(base_corner5) > 0
            else 0
        )

        taxa_corner10 = (
            corners10 / len(base_corner10) * 100
            if len(base_corner10) > 0
            else 0
        )

        st.write(
            "### 🚩 Escanteios do time em destaque"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Corner ≤5 min",
            corners5
        )

        c2.metric(
            "Taxa ≤5 min",
            f"{taxa_corner5:.1f}%"
        )

        c3.metric(
            "Corner ≤10 min",
            corners10
        )

        c4.metric(
            "Taxa ≤10 min",
            f"{taxa_corner10:.1f}%"
        )

    # Desempenho por qualidade.
    if (
        "qualidade_nivel" in concluidos.columns
        and "qualidade_score" in concluidos.columns
    ):
        qualidade = concluidos.copy()

        qualidade["qualidade_nivel"] = (
            qualidade["qualidade_nivel"]
            .fillna("SEM CLASSIFICAÇÃO")
            .astype(str)
            .replace("", "SEM CLASSIFICAÇÃO")
        )

        linhas = []

        for nivel, grupo in qualidade.groupby(
            "qualidade_nivel"
        ):
            total_nivel = len(grupo)

            destaque_nivel = int(
                (
                    grupo["resultado_gol"]
                    .astype(str)
                    == "TIME_DESTAQUE"
                ).sum()
            )

            adversario_nivel = int(
                (
                    grupo["resultado_gol"]
                    .astype(str)
                    == "ADVERSARIO"
                ).sum()
            )

            sem_gol_nivel = int(
                (
                    grupo["resultado_gol"]
                    .astype(str)
                    == "SEM_GOL"
                ).sum()
            )

            corner10_nivel = 0

            if (
                "escanteio_time_destaque_10_min"
                in grupo.columns
            ):
                corner10_nivel = int(
                    (
                        grupo[
                            "escanteio_time_destaque_10_min"
                        ].astype(str)
                        == "SIM"
                    ).sum()
                )

            score_medio = pd.to_numeric(
                grupo["qualidade_score"],
                errors="coerce"
            ).mean()

            linhas.append(
                {
                    "Qualidade": nivel,
                    "Alertas": total_nivel,
                    "Score médio": (
                        round(score_medio, 1)
                        if pd.notna(score_medio)
                        else None
                    ),
                    "Gol destaque": destaque_nivel,
                    "Taxa gol destaque": round(
                        (
                            destaque_nivel
                            / total_nivel
                            * 100
                        ),
                        1
                    ),
                    "Gol adversário": adversario_nivel,
                    "Sem gol": sem_gol_nivel,
                    "Corner destaque ≤10 min": corner10_nivel,
                    "Taxa corner destaque ≤10 min": round(
                        (
                            corner10_nivel
                            / total_nivel
                            * 100
                        ),
                        1
                    )
                }
            )

        tabela_qualidade = pd.DataFrame(
            linhas
        )

        if not tabela_qualidade.empty:
            ordem = {
                "EXCEPCIONAL": 4,
                "MUITO FORTE": 3,
                "FORTE": 2,
                "COMUM": 1,
                "SEM CLASSIFICAÇÃO": 0
            }

            tabela_qualidade["_ordem"] = (
                tabela_qualidade["Qualidade"]
                .map(ordem)
                .fillna(0)
            )

            tabela_qualidade = (
                tabela_qualidade
                .sort_values(
                    "_ordem",
                    ascending=False
                )
                .drop(
                    columns=["_ordem"]
                )
            )

            st.write(
                "### 💎 Desempenho por qualidade"
            )

            st.caption(
                "Esta é a tabela principal para calibrar o algoritmo. "
                "Com mais dados reais, compare a taxa de gol e de escanteio "
                "entre COMUM, FORTE, MUITO FORTE e EXCEPCIONAL."
            )

            st.dataframe(
                tabela_qualidade,
                width="stretch",
                hide_index=True
            )

            melhor = tabela_qualidade[
                tabela_qualidade["Alertas"] >= 5
            ]

            if not melhor.empty:
                melhor = melhor.sort_values(
                    "Taxa gol destaque",
                    ascending=False
                ).iloc[0]

                st.success(
                    "🏆 Melhor faixa até agora: "
                    f"{melhor['Qualidade']} — "
                    f"{melhor['Taxa gol destaque']:.1f}% "
                    "de gol do time em destaque."
                )
            else:
                st.info(
                    "Para destacar automaticamente a melhor faixa, "
                    "o sistema espera pelo menos 5 alertas concluídos "
                    "em uma mesma classificação."
                )


def classificar_pressao_simulador(
    indice_h,
    indice_a
):
    diferenca = abs(
        indice_h - indice_a
    )

    if indice_h >= indice_a:
        dominante = "Time A"
        indice = indice_h
    else:
        dominante = "Time B"
        indice = indice_a

    if diferenca >= 25:
        nivel = "ALTA"
        icone = "🔥"
    elif diferenca >= 12:
        nivel = "MODERADA"
        icone = "📈"
    else:
        nivel = "BAIXA"
        icone = "⚖️"

    return nivel, icone, dominante, indice


def registrar_alerta_simulador(
    nivel,
    dominante,
    indice,
    posse_dominante=50,
    vantagem_escanteios=0
):
    anterior = st.session_state.ultimo_nivel_simulador

    st.session_state.ultimo_nivel_simulador = nivel

    if anterior is None:
        return False

    if anterior == nivel:
        return False

    salvar_alerta_csv(
        0,
        "Time A",
        "Time B",
        0,
        "SIMULAÇÃO",
        anterior,
        nivel,
        dominante,
        indice,
        indice,
        posse_dominante,
        vantagem_escanteios,
        "SIMULACAO"
    )

    return True



def processar_partida_live_sem_interface(jogo):
    """
    Processa coleta, alertas e validação sem desenhar a partida na tela.
    Usa exatamente a mesma lógica do monitor ao vivo.
    """
    fixture_id = jogo.get("id")

    (
        casa,
        visitante,
        ids,
        nomes_por_id
    ) = identificar_times(jogo)

    gols_h, gols_a = placar_atual(jogo)

    stats = ler_estatisticas(
        jogo,
        ids
    )

    home = stats["home"]
    away = stats["away"]

    dominio_h, dominio_a = calcular_indice(
        home,
        away
    )

    eventos = preparar_eventos(
        jogo,
        nomes_por_id
    )

    minuto = minuto_estimado(jogo)

    if minuto is None:
        return {
            "fixture_id": fixture_id,
            "nivel": "SEM_MINUTO",
            "dominante": "-",
            "minuto": None,
        }

    momento = pressao_eventos(
        eventos,
        minuto,
        casa,
        visitante,
        janela=10
    )

    combinado_h, combinado_a = combinar_indices(
        dominio_h,
        dominio_a,
        momento["indice_casa"],
        momento["indice_visitante"]
    )

    registrar_live(
        fixture_id,
        casa,
        visitante,
        gols_h,
        gols_a,
        combinado_h,
        combinado_a,
        home,
        away
    )

    nivel, _, dominante = classificar_pressao_live(
        combinado_h,
        combinado_a,
        momento["indice_casa"],
        momento["indice_visitante"],
        casa,
        visitante
    )

    registrar_transicao_alerta(
        fixture_id,
        casa,
        visitante,
        minuto,
        gols_h,
        gols_a,
        nivel,
        dominante,
        combinado_h,
        combinado_a,
        momento["indice_casa"],
        momento["indice_visitante"],
        home,
        away
    )

    registrar_snapshot_monitoramento(
        fixture_id,
        casa,
        visitante,
        minuto,
        gols_h,
        gols_a,
        nivel,
        dominante,
        combinado_h,
        combinado_a,
        momento["indice_casa"],
        momento["indice_visitante"],
        home,
        away
    )

    atualizar_validacoes_jogo(
        fixture_id,
        minuto,
        eventos
    )

    return {
        "fixture_id": fixture_id,
        "nivel": nivel,
        "dominante": dominante,
        "minuto": minuto,
    }


def mostrar_partida_hibrida(
    jogo,
    modo_live=False
):
    fixture_id = jogo.get("id")

    (
        casa,
        visitante,
        ids,
        nomes_por_id
    ) = identificar_times(jogo)

    gols_h, gols_a = placar_atual(jogo)

    stats = ler_estatisticas(
        jogo,
        ids
    )

    home = stats["home"]
    away = stats["away"]

    dominio_h, dominio_a = calcular_indice(
        home,
        away
    )

    eventos = preparar_eventos(
        jogo,
        nomes_por_id
    )

    minuto = minuto_estimado(jogo)

    momento = pressao_eventos(
        eventos,
        minuto,
        casa,
        visitante,
        janela=10
    )

    combinado_h, combinado_a = combinar_indices(
        dominio_h,
        dominio_a,
        momento["indice_casa"],
        momento["indice_visitante"]
    )

    if modo_live:
        registrar_live(
            fixture_id,
            casa,
            visitante,
            gols_h,
            gols_a,
            combinado_h,
            combinado_a,
            home,
            away
        )

    nivel, icone, dominante = classificar_pressao_live(
        combinado_h,
        combinado_a,
        momento["indice_casa"],
        momento["indice_visitante"],
        casa,
        visitante
    )

    if modo_live:
        registrar_transicao_alerta(
            fixture_id,
            casa,
            visitante,
            minuto,
            gols_h,
            gols_a,
            nivel,
            dominante,
            combinado_h,
            combinado_a,
            momento["indice_casa"],
            momento["indice_visitante"],
            home,
            away
        )

        registrar_snapshot_monitoramento(
            fixture_id,
            casa,
            visitante,
            minuto,
            gols_h,
            gols_a,
            nivel,
            dominante,
            combinado_h,
            combinado_a,
            momento["indice_casa"],
            momento["indice_visitante"],
            home,
            away
        )

        atualizar_validacoes_jogo(
            fixture_id,
            minuto,
            eventos
        )

    st.markdown(
        f"## ⚽ {casa} {gols_h} × {gols_a} {visitante}"
    )

    st.caption(
        f"⏱️ Minuto estimado: {minuto}' • "
        f"Atualizado às {datetime.now().strftime('%H:%M:%S')}"
    )

    topo1, topo2, topo3, topo4 = st.columns(4)

    topo1.metric(
        "Pressão",
        nivel
    )

    topo2.metric(
        "Time em destaque",
        dominante
    )

    topo3.metric(
        "Índice dominante",
        f"{max(combinado_h, combinado_a):.1f}%"
    )

    topo4.metric(
        "Diferença",
        f"{abs(combinado_h - combinado_a):.1f} pts"
    )

    barra_pressao_html(
        casa,
        visitante,
        combinado_h,
        combinado_a
    )

    c1, c2 = st.columns(2)

    with c1:
        st.markdown(f"### 🏠 {casa}")

        m1, m2, m3 = st.columns(3)

        m1.metric(
            "Índice geral",
            f"{combinado_h:.1f}%"
        )

        m2.metric(
            "Domínio acumulado",
            f"{dominio_h:.1f}%"
        )

        m3.metric(
            "Momento 10 min",
            f"{momento['indice_casa']:.1f}%"
        )

        a1, a2 = st.columns(2)

        a1.metric(
            "Posse",
            f"{home['possession']:.0f}%"
        )

        a2.metric(
            "Escanteios",
            f"{home['corners']:.0f}"
        )

    with c2:
        st.markdown(f"### ✈️ {visitante}")

        m1, m2, m3 = st.columns(3)

        m1.metric(
            "Índice geral",
            f"{combinado_a:.1f}%"
        )

        m2.metric(
            "Domínio acumulado",
            f"{dominio_a:.1f}%"
        )

        m3.metric(
            "Momento 10 min",
            f"{momento['indice_visitante']:.1f}%"
        )

        a1, a2 = st.columns(2)

        a1.metric(
            "Posse",
            f"{away['possession']:.0f}%"
        )

        a2.metric(
            "Escanteios",
            f"{away['corners']:.0f}"
        )

    alerta = gerar_alerta_hibrido(
        casa,
        visitante,
        combinado_h,
        combinado_a,
        momento["indice_casa"],
        momento["indice_visitante"],
        home,
        away
    )

    if combinado_h >= combinado_a:
        posse_dominante_live = home.get(
            "possession",
            50
        )
        vantagem_corners_live = (
            home.get("corners", 0)
            - away.get("corners", 0)
        )
    else:
        posse_dominante_live = away.get(
            "possession",
            50
        )
        vantagem_corners_live = (
            away.get("corners", 0)
            - home.get("corners", 0)
        )

    qualidade_live = calcular_qualidade_alerta(
        max(combinado_h, combinado_a),
        max(
            momento["indice_casa"],
            momento["indice_visitante"]
        ),
        posse_dominante_live,
        vantagem_corners_live
    )

    st.write("### 💎 Qualidade do alerta")

    q1, q2 = st.columns(2)

    q1.metric(
        "Score de qualidade",
        f"{qualidade_live['score']:.1f}/100"
    )

    q2.metric(
        "Classificação",
        f"{qualidade_live['icone']} "
        f"{qualidade_live['nivel']} "
        f"{qualidade_live['estrelas']}"
    )

    st.caption(
        "Pontuação experimental baseada em índice, momento recente, posse e "
        "vantagem de escanteios. Ela ainda não é calibrada historicamente."
    )

    st.write("### 🚨 Alerta automático")

    if nivel == "ALTA":
        st.error(
            f"🔥 PRESSÃO ALTA — {dominante} | "
            f"Índice {max(combinado_h, combinado_a):.1f}%"
        )
    elif nivel == "MODERADA":
        st.warning(
            f"📈 PRESSÃO MODERADA — {dominante} | "
            f"Índice {max(combinado_h, combinado_a):.1f}%"
        )
    else:
        st.info(
            "⚖️ Pressão baixa ou cenário equilibrado neste momento."
        )

    st.caption(
        f"Leitura recente: {momento['leitura']} "
        f"• {alerta['texto']}"
    )

    st.write("### 🎯 Leitura híbrida")

    diferenca = combinado_h - combinado_a

    if diferenca >= 15:
        st.success(
            f"🔥 Controle estatístico forte: {casa}"
        )
    elif diferenca <= -15:
        st.success(
            f"🔥 Controle estatístico forte: {visitante}"
        )
    elif diferenca >= 8:
        st.warning(
            f"📈 Vantagem estatística: {casa}"
        )
    elif diferenca <= -8:
        st.warning(
            f"📈 Vantagem estatística: {visitante}"
        )
    else:
        st.info(
            "⚖️ Jogo equilibrado"
        )

    recentes = momento.get("recentes", [])

    if recentes:
        st.write("### 🕒 Eventos recentes")

        for evento in recentes[-5:]:
            linha = (
                f"**{evento['Tempo']}** — "
                f"{evento['Time']} — "
                f"{evento['Evento']}"
            )

            if evento.get("Jogador"):
                linha += f" — {evento['Jogador']}"

            st.write(linha)

    if modo_live:
        historico = (
            st.session_state
            .historico_live
            .get(
                fixture_id,
                []
            )
        )

        if len(historico) >= 2:
            df = pd.DataFrame(historico)

            grafico = df.copy()

            grafico.columns = [
                "Hora",
                casa,
                visitante
            ]

            grafico = grafico.set_index("Hora")

            st.write(
                "### 📈 Evolução do índice geral"
            )

            st.line_chart(grafico)


def data_hoje_brasil():
    return datetime.now(
        ZoneInfo("America/Sao_Paulo")
    ).date()


def buscar_jogos_hoje_sportmonks():
    hoje = data_hoje_brasil()

    url = (
        f"{BASE_URL}/fixtures/"
        f"between/"
        f"{hoje.isoformat()}/"
        f"{hoje.isoformat()}"
    )

    params = {
        "api_token": TOKEN,
        "include": "participants;state;scores",
        "per_page": 100
    }

    dados, status = requisicao(
        url,
        params
    )

    if status != 200:
        return [], status

    jogos = dados.get(
        "data",
        []
    )

    jogos = [
        jogo
        for jogo in jogos
        if jogo.get("league_id") in LIGAS
    ]

    jogos.sort(
        key=lambda jogo: str(
            jogo.get("starting_at", "")
        )
    )

    return jogos, 200


def buscar_jogos_hoje_apifootball():
    if not APIFOOTBALL_KEY:
        return [], "SEM_CHAVE", None

    hoje = data_hoje_brasil()

    url = "https://v3.football.api-sports.io/fixtures"

    params = {
        "date": hoje.isoformat(),
        "timezone": "America/Sao_Paulo"
    }

    headers = {
        "x-apisports-key": APIFOOTBALL_KEY
    }

    try:
        resposta = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=25
        )

        restante = resposta.headers.get(
            "x-ratelimit-requests-remaining"
        )

        if resposta.status_code != 200:
            return [], resposta.status_code, restante

        payload = resposta.json()

        erros = payload.get("errors")
        if erros:
            return [], f"API: {erros}", restante

        return (
            payload.get("response", []) or [],
            200,
            restante
        )

    except requests.exceptions.RequestException:
        return [], -1, None



@st.cache_data(ttl=60, show_spinner=False)
def buscar_estatisticas_api_football(fixture_id):
    if not APIFOOTBALL_KEY:
        return [], "SEM_CHAVE", None

    url = "https://v3.football.api-sports.io/fixtures/statistics"

    headers = {
        "x-apisports-key": APIFOOTBALL_KEY
    }

    params = {
        "fixture": fixture_id
    }

    try:
        resposta = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=25
        )

        restante = resposta.headers.get(
            "x-ratelimit-requests-remaining"
        )

        if resposta.status_code != 200:
            return [], resposta.status_code, restante

        payload = resposta.json()

        erros = payload.get("errors")
        if erros:
            return [], f"API: {erros}", restante

        return (
            payload.get("response", []) or [],
            200,
            restante
        )

    except requests.exceptions.RequestException:
        return [], -1, None


def normalizar_valor_api_football(valor):
    if valor is None:
        return 0.0

    if isinstance(valor, str):
        valor = valor.strip().replace("%", "")

    try:
        return float(valor)
    except Exception:
        return 0.0


def extrair_estatisticas_api_football(resposta):
    times = []

    for bloco in resposta:
        nome_time = (
            (bloco.get("team") or {}).get("name")
            or "Time"
        )

        mapa = {}

        for stat in bloco.get("statistics", []) or []:
            tipo = str(stat.get("type", "")).strip()
            valor = normalizar_valor_api_football(
                stat.get("value")
            )
            mapa[tipo] = valor

        times.append(
            {
                "nome": nome_time,
                "stats": mapa
            }
        )

    return times


def participacao_segura(a, b):
    total = float(a) + float(b)

    if total <= 0:
        return 50.0, 50.0

    pct_a = float(a) / total * 100
    return pct_a, 100 - pct_a


def calcular_pressao_api_football(times):
    if len(times) < 2:
        return None

    a = times[0]
    b = times[1]

    sa = a["stats"]
    sb = b["stats"]

    sog_a = sa.get("Shots on Goal", 0)
    sog_b = sb.get("Shots on Goal", 0)

    shots_a = sa.get("Total Shots", 0)
    shots_b = sb.get("Total Shots", 0)

    corners_a = sa.get("Corner Kicks", 0)
    corners_b = sb.get("Corner Kicks", 0)

    posse_a = sa.get("Ball Possession", 0)
    posse_b = sb.get("Ball Possession", 0)

    sog_pa, sog_pb = participacao_segura(sog_a, sog_b)
    shots_pa, shots_pb = participacao_segura(shots_a, shots_b)
    corners_pa, corners_pb = participacao_segura(corners_a, corners_b)

    if posse_a + posse_b <= 0:
        posse_pa, posse_pb = 50.0, 50.0
    else:
        posse_pa, posse_pb = participacao_segura(posse_a, posse_b)

    indice_a = (
        sog_pa * 0.35
        + shots_pa * 0.25
        + corners_pa * 0.20
        + posse_pa * 0.20
    )

    indice_b = (
        sog_pb * 0.35
        + shots_pb * 0.25
        + corners_pb * 0.20
        + posse_pb * 0.20
    )

    total = indice_a + indice_b

    if total <= 0:
        final_a = 50.0
        final_b = 50.0
    else:
        final_a = indice_a / total * 100
        final_b = 100 - final_a

    if final_a >= final_b:
        dominante = a["nome"]
        dominante_indice = final_a
    else:
        dominante = b["nome"]
        dominante_indice = final_b

    diferenca = abs(final_a - final_b)

    if dominante_indice >= 63 and diferenca >= 24:
        nivel = "ALTA"
        icone = "🔥"
    elif dominante_indice >= 58 and diferenca >= 12:
        nivel = "MODERADA"
        icone = "📈"
    else:
        nivel = "BAIXA"
        icone = "⚖️"

    return {
        "time_a": a["nome"],
        "time_b": b["nome"],
        "indice_a": round(final_a, 1),
        "indice_b": round(final_b, 1),
        "dominante": dominante,
        "dominante_indice": round(dominante_indice, 1),
        "diferenca": round(diferenca, 1),
        "nivel": nivel,
        "icone": icone,
        "sog_a": int(sog_a),
        "sog_b": int(sog_b),
        "shots_a": int(shots_a),
        "shots_b": int(shots_b),
        "corners_a": int(corners_a),
        "corners_b": int(corners_b),
        "posse_a": round(posse_a, 1),
        "posse_b": round(posse_b, 1),
        "yellow_a": int(sa.get("Yellow Cards", 0)),
        "yellow_b": int(sb.get("Yellow Cards", 0)),
        "red_a": int(sa.get("Red Cards", 0)),
        "red_b": int(sb.get("Red Cards", 0)),
        "saves_a": int(sa.get("Goalkeeper Saves", 0)),
        "saves_b": int(sb.get("Goalkeeper Saves", 0)),
    }



@st.cache_data(ttl=60, show_spinner=False)
def buscar_eventos_api_football(fixture_id):
    if not APIFOOTBALL_KEY:
        return [], "SEM_CHAVE", None

    url = "https://v3.football.api-sports.io/fixtures/events"

    headers = {
        "x-apisports-key": APIFOOTBALL_KEY
    }

    params = {
        "fixture": fixture_id
    }

    try:
        resposta = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=25
        )

        restante = resposta.headers.get(
            "x-ratelimit-requests-remaining"
        )

        if resposta.status_code != 200:
            return [], resposta.status_code, restante

        payload = resposta.json()

        erros = payload.get("errors")
        if erros:
            return [], f"API: {erros}", restante

        return (
            payload.get("response", []) or [],
            200,
            restante
        )

    except requests.exceptions.RequestException:
        return [], -1, None


def resumir_evento_api_football(evento):
    tempo = evento.get("time", {}) or {}
    time = evento.get("team", {}) or {}
    jogador = evento.get("player", {}) or {}

    minuto = tempo.get("elapsed")
    extra = tempo.get("extra")

    minuto_txt = "-"
    if minuto is not None:
        minuto_txt = str(minuto)
        if extra:
            minuto_txt += f"+{extra}"

    tipo = str(evento.get("type", "") or "")
    detalhe = str(evento.get("detail", "") or "")
    comentario = str(evento.get("comments", "") or "")

    icone = "📌"

    if tipo.lower() == "goal":
        icone = "⚽"
    elif tipo.lower() == "card":
        if "yellow" in detalhe.lower():
            icone = "🟨"
        elif "red" in detalhe.lower():
            icone = "🟥"
        else:
            icone = "🟨"
    elif tipo.lower() == "subst":
        icone = "🔄"
    elif "var" in tipo.lower():
        icone = "🖥️"

    return {
        "minuto": minuto_txt,
        "time": time.get("name") or "Time",
        "jogador": jogador.get("name") or "",
        "tipo": tipo,
        "detalhe": detalhe,
        "comentario": comentario,
        "icone": icone
    }



def calcular_momento_por_eventos(eventos, time_casa, time_fora, minuto_atual=None):
    """
    Indicador simplificado de momento baseado somente em eventos oficiais.
    Sempre parte de 50/50 e conhece os dois times pelo fixture.
    """
    if minuto_atual is None:
        minutos_validos = [
            (evento.get("time") or {}).get("elapsed")
            for evento in eventos
            if (evento.get("time") or {}).get("elapsed") is not None
        ]
        minuto_atual = max(minutos_validos) if minutos_validos else 0

    janela = 10
    inicio = max(0, minuto_atual - janela)

    # Pontuação pequena de propósito: eventos não equivalem a estatísticas de pressão.
    pontos = {time_casa: 0.0, time_fora: 0.0}

    for evento in eventos:
        tempo = evento.get("time", {}) or {}
        minuto = tempo.get("elapsed")
        if minuto is None or minuto < inicio:
            continue

        nome_time = (evento.get("team") or {}).get("name")
        if nome_time not in pontos:
            continue

        tipo = str(evento.get("type", "") or "")
        detalhe = str(evento.get("detail", "") or "")

        # Quanto mais antigo dentro da janela, menor o peso.
        idade = max(0, minuto_atual - minuto)
        fator_recencia = max(0.25, 1.0 - (idade / max(1, janela)))

        impacto = 0.0
        if tipo == "Goal":
            impacto = 12.0
        elif tipo == "Card":
            if "Red" in detalhe:
                impacto = -10.0
            elif "Yellow" in detalhe:
                impacto = -2.0
        elif tipo == "subst":
            impacto = 0.5
        elif "Var" in tipo:
            impacto = 2.0

        pontos[nome_time] += impacto * fator_recencia

    # Base igual para os dois lados. Limita o indicador para não parecer
    # uma probabilidade matemática ou estatística completa.
    base = 50.0
    bruto_casa = base + pontos[time_casa]
    bruto_fora = base + pontos[time_fora]
    total = max(1.0, bruto_casa + bruto_fora)

    pct_casa = 100.0 * bruto_casa / total
    pct_fora = 100.0 - pct_casa

    # Evita extremos quando temos apenas eventos.
    pct_casa = min(75.0, max(25.0, pct_casa))
    pct_fora = 100.0 - pct_casa

    diferenca = abs(pct_casa - pct_fora)
    if diferenca >= 22:
        nivel, icone = "FORTE", "🔥"
    elif diferenca >= 12:
        nivel, icone = "ATENÇÃO", "🟡"
    else:
        nivel, icone = "EQUILIBRADO", "⚖️"

    destaque = time_casa if pct_casa > pct_fora else time_fora if pct_fora > pct_casa else "Equilíbrio"

    return {
        "janela": janela,
        "time_casa": time_casa,
        "time_fora": time_fora,
        "pct_casa": round(pct_casa, 1),
        "pct_fora": round(pct_fora, 1),
        "destaque": destaque,
        "nivel": nivel,
        "icone": icone,
    }



def classificar_alerta_momento(leitura):
    """
    Classificação conservadora do momento por eventos.
    Só sobe o nível quando a diferença é realmente relevante.
    """

    diferenca = abs(
        leitura["pct_casa"]
        - leitura["pct_fora"]
    )

    if leitura["pct_casa"] > leitura["pct_fora"]:
        destaque = leitura["time_casa"]
        indice = leitura["pct_casa"]
    elif leitura["pct_fora"] > leitura["pct_casa"]:
        destaque = leitura["time_fora"]
        indice = leitura["pct_fora"]
    else:
        destaque = "Equilíbrio"
        indice = 50.0

    # 🔴 PRESSÃO ALTA:
    # exige diferença forte e índice alto.
    if diferenca >= 24 and indice >= 62:
        return {
            "nivel": "PRESSÃO ALTA",
            "icone": "🔴",
            "mensagem": (
                f"Pressão forte detectada para {destaque}"
            ),
            "destaque": destaque,
            "indice": indice
        }

    # 🟡 ATENÇÃO:
    # exige vantagem moderada, mas ainda sem chamar de pressão alta.
    if diferenca >= 12 and indice >= 56:
        return {
            "nivel": "ATENÇÃO",
            "icone": "🟡",
            "mensagem": (
                f"Momento crescendo para {destaque}"
            ),
            "destaque": destaque,
            "indice": indice
        }

    # 🟢 EQUILIBRADO:
    # tudo abaixo dos limiares acima.
    return {
        "nivel": "EQUILIBRADO",
        "icone": "🟢",
        "mensagem": (
            "Sem desequilíbrio forte por eventos"
        ),
        "destaque": destaque,
        "indice": indice
    }


def renderizar_momento_eventos_api_football(eventos, time_casa, time_fora):
    leitura = calcular_momento_por_eventos(eventos, time_casa, time_fora)

    st.markdown("#### 📈 Momento por eventos")

    c1, c2, c3 = st.columns(3)
    c1.metric(leitura["time_casa"], f"{leitura['pct_casa']:.1f}%")
    c2.metric("Momento recente", f"{leitura['icone']} {leitura['nivel']}")
    c3.metric(leitura["time_fora"], f"{leitura['pct_fora']:.1f}%")

    st.caption(
        f"Janela aproximada: últimos {leitura['janela']} minutos • "
        f"Destaque: {leitura['destaque']}"
    )
    st.progress(max(0.0, min(1.0, leitura["pct_casa"] / 100)))

    alerta = classificar_alerta_momento(
        leitura
    )

    st.markdown("#### 🚨 Alerta automático")

    if alerta["nivel"] == "PRESSÃO ALTA":
        st.error(
            f"{alerta['icone']} {alerta['mensagem']}"
        )
    elif alerta["nivel"] == "ATENÇÃO":
        st.warning(
            f"{alerta['icone']} {alerta['mensagem']}"
        )
    else:
        st.info(
            f"{alerta['icone']} {alerta['mensagem']}"
        )

    st.caption(
        f"Índice do time em destaque: {alerta['indice']:.1f}% • "
        "Este alerta usa somente eventos recentes quando não há estatísticas completas."
    )

    st.caption(
        "Indicador experimental baseado somente em eventos oficiais recentes. "
        "Parte de 50/50; cartões amarelos têm impacto pequeno e eventos antigos "
        "perdem peso. Não representa probabilidade de vitória nem substitui "
        "pressão calculada com posse, chutes e escanteios."
    )


def renderizar_eventos_api_football(fixture_id, time_casa=None, time_fora=None):
    eventos, status, restante = (
        buscar_eventos_api_football(
            fixture_id
        )
    )

    st.markdown("#### 🧭 Eventos ao vivo")

    if status != 200:
        st.warning(
            f"Não foi possível carregar os eventos deste jogo agora ({status})."
        )
        return False

    if restante is not None:
        st.caption(
            f"Requisições restantes na API-Football: {restante}"
        )

    if not eventos:
        st.info(
            "Ainda não há eventos detalhados disponíveis para esta partida."
        )
        return False

    # Os nomes vêm do fixture; se não vierem, tentamos inferir dos eventos.
    nomes_eventos = []
    for _evento in eventos:
        _nome = ((_evento.get("team") or {}).get("name"))
        if _nome and _nome not in nomes_eventos:
            nomes_eventos.append(_nome)

    if not time_casa:
        time_casa = nomes_eventos[0] if nomes_eventos else "Mandante"
    if not time_fora:
        time_fora = nomes_eventos[1] if len(nomes_eventos) > 1 else "Visitante"

    renderizar_momento_eventos_api_football(
        eventos, time_casa, time_fora
    )

    eventos_formatados = [
        resumir_evento_api_football(evento)
        for evento in eventos
    ]

    for evento in reversed(eventos_formatados[-12:]):
        linha = (
            f"{evento['icone']} **{evento['minuto']}' — "
            f"{evento['time']}**"
        )

        if evento["jogador"]:
            linha += f" • {evento['jogador']}"

        if evento["detalhe"]:
            linha += f" • {evento['detalhe']}"

        st.write(linha)

        if evento["comentario"]:
            st.caption(evento["comentario"])

    return True


def renderizar_analise_api_football(fixture_id, time_casa=None, time_fora=None):
    estatisticas, status, restante = (
        buscar_estatisticas_api_football(
            fixture_id
        )
    )

    if status != 200:
        st.warning(
            f"Não foi possível carregar as estatísticas "
            f"deste jogo agora ({status})."
        )
        return

    times = extrair_estatisticas_api_football(
        estatisticas
    )

    leitura = calcular_pressao_api_football(
        times
    )

    if leitura is None:
        st.info(
            "A API-Football ainda não disponibilizou estatísticas "
            "detalhadas para esta partida."
        )

        teve_eventos = renderizar_eventos_api_football(
            fixture_id,
            time_casa,
            time_fora
        )

        if teve_eventos:
            st.info("🧭 Fonte: eventos oficiais — estatísticas completas indisponíveis.")
            st.caption(
                "Como não há estatísticas completas, o painel mostra "
                "os eventos oficiais disponíveis. Eles ajudam no acompanhamento, "
                "mas não são suficientes para calcular pressão com a mesma qualidade."
            )

        return

    st.markdown("#### 📊 Análise ao vivo")
    st.success("📊 Fonte: estatísticas completas — prioridade para posse, chutes e escanteios.")

    if restante is not None:
        st.caption(
            f"Requisições restantes na API-Football: {restante}"
        )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        leitura["time_a"],
        f"{leitura['indice_a']:.1f}%"
    )

    c2.metric(
        "Pressão atual",
        f"{leitura['icone']} {leitura['nivel']}"
    )

    c3.metric(
        leitura["time_b"],
        f"{leitura['indice_b']:.1f}%"
    )

    d1, d2, d3 = st.columns(3)

    d1.metric(
        "Índice do destaque",
        f"{leitura['dominante_indice']:.1f}%"
    )

    d2.metric(
        "Diferença",
        f"{leitura['diferenca']:.1f} pts"
    )

    criterio_alta = (
        leitura["dominante_indice"] >= 67
        and leitura["diferenca"] >= 20
    )

    d3.metric(
        "Critério de ALTA",
        "✅ ATINGIDO" if criterio_alta else "⏳ NÃO ATINGIDO"
    )

    st.caption(
        "Regra atual da análise estatística: pressão ALTA exige "
        "índice do time dominante ≥ 67% e diferença ≥ 20 pontos. "
        "MODERADA exige índice ≥ 58% e diferença ≥ 10 pontos."
    )

    st.progress(
        max(
            0.0,
            min(
                1.0,
                leitura["indice_a"] / 100
            )
        )
    )

    st.caption(
        f"Time em destaque: **{leitura['dominante']}**"
    )

    tabela = pd.DataFrame(
        {
            "Estatística": [
                "Chutes no gol",
                "Finalizações",
                "Escanteios",
                "Posse (%)",
                "Amarelos",
                "Vermelhos",
                "Defesas"
            ],
            leitura["time_a"]: [
                leitura["sog_a"],
                leitura["shots_a"],
                leitura["corners_a"],
                leitura["posse_a"],
                leitura["yellow_a"],
                leitura["red_a"],
                leitura["saves_a"]
            ],
            leitura["time_b"]: [
                leitura["sog_b"],
                leitura["shots_b"],
                leitura["corners_b"],
                leitura["posse_b"],
                leitura["yellow_b"],
                leitura["red_b"],
                leitura["saves_b"]
            ]
        }
    )

    st.dataframe(
        tabela,
        hide_index=True,
        width="stretch"
    )

    if leitura["nivel"] == "ALTA":
        st.error(
            f"🔥 PRESSÃO ALTA — {leitura['dominante']}"
        )
    elif leitura["nivel"] == "MODERADA":
        st.warning(
            f"📈 PRESSÃO MODERADA — {leitura['dominante']}"
        )
    else:
        st.info(
            "⚖️ Pressão baixa/equilibrada neste momento."
        )

    st.caption(
        "Índice experimental calculado com chutes no gol (35%), "
        "finalizações (25%), escanteios (20%) e posse (20%). "
        "Não é previsão de gol nem garantia de resultado."
    )



def jogo_api_football_ao_vivo(jogo):
    status_curto = str(
        jogo.get("status_curto", "")
    ).upper()

    status_longo = str(
        jogo.get("status_longo", "")
    ).lower()

    status_live = {
        "1H", "HT", "2H", "ET", "BT", "P", "SUSP", "INT", "LIVE"
    }

    if status_curto in status_live:
        return True

    if jogo.get("elapsed") is not None:
        return True

    termos = (
        "first half",
        "second half",
        "extra time",
        "in progress",
        "primeiro tempo",
        "segundo tempo",
        "ao vivo"
    )

    return any(
        termo in status_longo
        for termo in termos
    )


def chave_competicao_api_football(jogo):
    pais = jogo.get("pais") or "Internacional"
    liga = jogo.get("liga") or "Competição"
    return f"{pais} • {liga}"


def separar_libertadores_api_football(jogos):
    libertadores = []

    for item in jogos:
        liga = item.get("league", {}) or {}
        liga_id = liga.get("id")
        nome = str(liga.get("name", "")).lower()

        if liga_id == 13 or "libertadores" in nome:
            libertadores.append(item)

    return libertadores


def formatar_fixture_api_football(item):
    fixture = item.get("fixture", {}) or {}
    teams = item.get("teams", {}) or {}
    league = item.get("league", {}) or {}
    goals = item.get("goals", {}) or {}
    status = fixture.get("status", {}) or {}

    casa = (teams.get("home") or {}).get("name") or "Casa"
    visitante = (teams.get("away") or {}).get("name") or "Visitante"
    liga = league.get("name") or "Competição"
    pais = league.get("country") or ""

    data_iso = str(fixture.get("date", ""))
    horario = "-"
    if "T" in data_iso:
        horario = data_iso.split("T", 1)[1][:5]

    return {
        "id": fixture.get("id"),
        "casa": casa,
        "visitante": visitante,
        "liga": liga,
        "pais": pais,
        "horario": horario,
        "status_longo": str(status.get("long", "")),
        "elapsed": status.get("elapsed"),
        "gols_h": goals.get("home"),
        "gols_a": goals.get("away")
    }


def nome_estado_jogo(jogo):
    estado = jogo.get(
        "state",
        {}
    ) or {}

    nome = (
        estado.get("name")
        or estado.get("state")
        or estado.get("short_name")
        or ""
    )

    return str(nome).strip()


@st.cache_data(ttl=15, show_spinner=False)
def buscar_jogos_live():
    url = (
        f"{BASE_URL}/livescores/inplay"
    )

    params = {
        "api_token": TOKEN,
        "include": (
            "participants;scores;statistics.type;"
            "state;events.type"
        )
    }

    dados, status = requisicao(
        url,
        params
    )

    if status != 200:
        return [], status

    lives = dados.get(
        "data",
        []
    )

    lives = [
        jogo
        for jogo in lives
        if jogo.get("league_id") in LIGAS
    ]

    return lives, 200



def criar_central_oportunidades(
    jogos
):
    oportunidades = []

    for jogo in jogos:
        (
            casa,
            visitante,
            ids,
            nomes_por_id
        ) = identificar_times(jogo)

        gols_h, gols_a = placar_atual(jogo)

        stats = ler_estatisticas(
            jogo,
            ids
        )

        home = stats["home"]
        away = stats["away"]

        dominio_h, dominio_a = calcular_indice(
            home,
            away
        )

        eventos = preparar_eventos(
            jogo,
            nomes_por_id
        )

        minuto = minuto_estimado(
            jogo
        )

        momento = pressao_eventos(
            eventos,
            minuto,
            casa,
            visitante,
            janela=10
        )

        combinado_h, combinado_a = combinar_indices(
            dominio_h,
            dominio_a,
            momento["indice_casa"],
            momento["indice_visitante"]
        )

        nivel, icone, destaque = classificar_pressao_live(
            combinado_h,
            combinado_a,
            momento["indice_casa"],
            momento["indice_visitante"],
            casa,
            visitante
        )

        if combinado_h >= combinado_a:
            indice = combinado_h
            momento_destaque = momento["indice_casa"]
            posse_dominante = home.get(
                "possession",
                50
            )
            vantagem_corners = (
                home.get("corners", 0)
                - away.get("corners", 0)
            )
        else:
            indice = combinado_a
            momento_destaque = momento["indice_visitante"]
            posse_dominante = away.get(
                "possession",
                50
            )
            vantagem_corners = (
                away.get("corners", 0)
                - home.get("corners", 0)
            )

        qualidade = calcular_qualidade_alerta(
            indice,
            momento_destaque,
            posse_dominante,
            vantagem_corners
        )

        prioridade_nivel = {
            "ALTA": 3,
            "MODERADA": 2,
            "BAIXA": 1
        }.get(
            nivel,
            0
        )

        score_prioridade = (
            prioridade_nivel * 1000
            + qualidade["score"] * 10
            + indice
        )

        oportunidades.append(
            {
                "Jogo": f"{casa} × {visitante}",
                "Placar": f"{gols_h} × {gols_a}",
                "Minuto": minuto,
                "Nível": nivel,
                "Ícone": icone,
                "Destaque": destaque,
                "Índice": round(indice, 1),
                "Momento": round(momento_destaque, 1),
                "Qualidade score": qualidade["score"],
                "Qualidade": qualidade["nivel"],
                "Qualidade ícone": qualidade["icone"],
                "Estrelas": qualidade["estrelas"],
                "Posse destaque": round(
                    float(posse_dominante),
                    1
                ),
                "Vantagem corners": round(
                    float(vantagem_corners),
                    1
                ),
                "_prioridade": score_prioridade
            }
        )

    oportunidades.sort(
        key=lambda x: x["_prioridade"],
        reverse=True
    )

    return oportunidades


def criar_ranking_hibrido(
    jogos
):
    ranking = []

    for jogo in jogos:
        (
            casa,
            visitante,
            ids,
            nomes_por_id
        ) = identificar_times(jogo)

        gols_h, gols_a = placar_atual(jogo)

        stats = ler_estatisticas(
            jogo,
            ids
        )

        home = stats["home"]
        away = stats["away"]

        dominio_h, dominio_a = calcular_indice(
            home,
            away
        )

        eventos = preparar_eventos(
            jogo,
            nomes_por_id
        )

        minuto = minuto_estimado(jogo)

        momento = pressao_eventos(
            eventos,
            minuto,
            casa,
            visitante,
            janela=10
        )

        combinado_h, combinado_a = combinar_indices(
            dominio_h,
            dominio_a,
            momento["indice_casa"],
            momento["indice_visitante"]
        )

        nivel, icone, destaque = classificar_pressao_live(
            combinado_h,
            combinado_a,
            momento["indice_casa"],
            momento["indice_visitante"],
            casa,
            visitante
        )

        if combinado_h >= combinado_a:
            indice = combinado_h
            momento_destaque = momento["indice_casa"]
        else:
            indice = combinado_a
            momento_destaque = momento["indice_visitante"]

        diferenca = abs(
            combinado_h - combinado_a
        )

        peso_nivel = {
            "ALTA": 3,
            "MODERADA": 2,
            "BAIXA": 1
        }.get(nivel, 0)

        score_ranking = (
            peso_nivel * 1000
            + indice * 10
            + diferenca
            + momento_destaque / 100
        )

        ranking.append(
            {
                "Jogo": f"{casa} × {visitante}",
                "Placar": f"{gols_h} × {gols_a}",
                "Minuto": minuto,
                "Destaque": destaque,
                "Índice": round(indice, 1),
                "Diferença": round(diferenca, 1),
                "Momento 10 min": round(momento_destaque, 1),
                "Nível": nivel,
                "Ícone": icone,
                "Posse casa": home["possession"],
                "Posse visitante": away["possession"],
                "Escanteios casa": home["corners"],
                "Escanteios visitante": away["corners"],
                "Leitura": momento["leitura"],
                "_score": score_ranking
            }
        )

    ranking.sort(
        key=lambda x: x["_score"],
        reverse=True
    )

    return ranking


(
    aba_live,
    aba_central,
    aba_ranking,
    aba_replay,
    aba_sim,
    aba_hoje,
    aba_futuros,
    aba_historico,
    aba_alertas,
    aba_validacao
) = st.tabs(
    [
        "🔴 Ao vivo",
        "🎯 Central de oportunidades",
        "🏆 Ranking",
        "🎞️ Replay histórico",
        "🧪 Simulador",
        "⚽ Jogos de hoje",
        "📅 Próximas partidas",
        "💾 Histórico salvo",
        "🚨 Histórico de alertas",
        "🎯 Validação dos alertas"
    ]
)


@st.fragment(
    run_every="60s"
)
def coletor_automatico_global():
    """
    Coleta em uma sessão ativa do Streamlit, independentemente da aba aberta.
    """
    jogos_auto, status_auto = buscar_jogos_live()

    if status_auto == 200:
        processados = 0
        sem_minuto = 0

        fixture_ids_ativos = [
            jogo_auto.get("id")
            for jogo_auto in jogos_auto
        ]

        atualizar_status_monitoramento_jogos(
            fixture_ids_ativos
        )

        for jogo_auto in jogos_auto:
            try:
                resultado_auto = (
                    processar_partida_live_sem_interface(
                        jogo_auto
                    )
                )

                if (
                    resultado_auto
                    and resultado_auto.get("minuto")
                    is not None
                ):
                    processados += 1
                else:
                    sem_minuto += 1
            except Exception:
                continue

        st.caption(
            "🤖 Coletor automático ativo • "
            f"última varredura {datetime.now().strftime('%H:%M:%S')} • "
            f"{processados} jogo(s) processado(s)"
            + (
                f" • {sem_minuto} sem minuto confiável"
                if sem_minuto
                else ""
            )
        )
    else:
        st.caption(
            "🤖 Coletor automático ativo • "
            f"última tentativa {datetime.now().strftime('%H:%M:%S')} • "
            f"API retornou status {status_auto}"
        )


with aba_live:
    st.write("### 🤖 Coletor automático")

    coletor_automatico_global()


    @st.fragment(
        run_every="20s"
    )
    def monitor_live():

        st.subheader(
            "🔴 Monitor híbrido ao vivo"
        )

        st.caption(
            "Atualização automática a cada 20 segundos • "
            "70% domínio acumulado + 30% momento dos últimos 10 minutos"
        )

        st.info(
            "O painel exibe pressão estatística, não previsão de gol. "
            "Os alertas dependem da cobertura disponível na sua conta."
        )

        st.success(
            "🟢 CAPTURA REAL ATIVA — quando uma partida entrar em PRESSÃO ALTA, "
            "o sistema salva o alerta, o score de qualidade e acompanha "
            "gol/escanteio nos próximos 5 e 10 minutos."
        )

        jogos, status = buscar_jogos_live()

        if status != 200:
            st.error(
                f"Erro na API: {status}"
            )
            return

        if not jogos:
            st.info(
                "Nenhum jogo ao vivo "
                "nas ligas disponíveis."
            )
            return

        st.success(
            f"✅ {len(jogos)} jogo(s) ao vivo"
        )

        for jogo in jogos:
            st.divider()

            mostrar_partida_hibrida(
                jogo,
                modo_live=True
            )

    monitor_live()


with aba_central:

    @st.fragment(
        run_every="20s"
    )
    def central_oportunidades_live():

        st.subheader(
            "🎯 Central de oportunidades"
        )

        st.caption(
            "Prioriza automaticamente os jogos ao vivo por nível de pressão "
            "e qualidade do alerta. Atualização a cada 20 segundos."
        )

        jogos, status = buscar_jogos_live()

        if status != 200:
            st.warning(
                f"SportMonks temporariamente indisponível (status {status}). "
                "A Central voltará a atualizar automaticamente quando o acesso normalizar."
            )
            return

        if not jogos:
            st.info(
                "Nenhum jogo ao vivo nas ligas disponíveis neste momento."
            )
            return

        oportunidades = criar_central_oportunidades(
            jogos
        )

        filtro1, filtro2, filtro3 = st.columns(
            [1, 1, 2]
        )

        with filtro1:
            nivel_filtro = st.selectbox(
                "Pressão",
                [
                    "Todos",
                    "ALTA",
                    "MODERADA",
                    "BAIXA"
                ],
                key="central_nivel"
            )

        with filtro2:
            qualidade_filtro = st.selectbox(
                "Qualidade",
                [
                    "Todas",
                    "EXCEPCIONAL",
                    "MUITO FORTE",
                    "FORTE",
                    "COMUM"
                ],
                key="central_qualidade"
            )

        with filtro3:
            busca_central = st.text_input(
                "Buscar time",
                "",
                placeholder="Digite parte do nome",
                key="central_busca"
            )

        if nivel_filtro != "Todos":
            oportunidades = [
                item
                for item in oportunidades
                if item["Nível"] == nivel_filtro
            ]

        if qualidade_filtro != "Todas":
            oportunidades = [
                item
                for item in oportunidades
                if item["Qualidade"] == qualidade_filtro
            ]

        if busca_central.strip():
            termo = busca_central.strip().lower()

            oportunidades = [
                item
                for item in oportunidades
                if termo in item["Jogo"].lower()
            ]

        if not oportunidades:
            st.warning(
                "Nenhum jogo corresponde aos filtros escolhidos."
            )
            return

        alta = sum(
            1
            for item in oportunidades
            if item["Nível"] == "ALTA"
        )

        moderada = sum(
            1
            for item in oportunidades
            if item["Nível"] == "MODERADA"
        )

        excepcionais = sum(
            1
            for item in oportunidades
            if item["Qualidade"] == "EXCEPCIONAL"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Jogos na central",
            len(oportunidades)
        )

        c2.metric(
            "🔥 Pressão ALTA",
            alta
        )

        c3.metric(
            "📈 Pressão MODERADA",
            moderada
        )

        c4.metric(
            "💎 Excepcionais",
            excepcionais
        )

        st.divider()

        for posicao, item in enumerate(
            oportunidades,
            start=1
        ):
            st.markdown(
                f"## {posicao}º — {item['Jogo']}"
            )

            st.caption(
                f"⏱️ {item['Minuto']}' • "
                f"Placar {item['Placar']}"
            )

            a1, a2, a3, a4, a5 = st.columns(5)

            a1.metric(
                "Pressão",
                f"{item['Ícone']} {item['Nível']}"
            )

            a2.metric(
                "Destaque",
                item["Destaque"]
            )

            a3.metric(
                "Índice",
                f"{item['Índice']:.1f}%"
            )

            a4.metric(
                "Momento 10 min",
                f"{item['Momento']:.1f}%"
            )

            a5.metric(
                "Qualidade",
                f"{item['Qualidade score']:.1f}/100"
            )

            st.write(
                f"💎 **{item['Qualidade ícone']} "
                f"{item['Qualidade']} {item['Estrelas']}**"
            )

            st.caption(
                f"Posse do time em destaque: "
                f"{item['Posse destaque']:.1f}% • "
                f"Vantagem de escanteios: "
                f"{item['Vantagem corners']:+.0f}"
            )

            if item["Nível"] == "ALTA":
                st.error(
                    f"🔥 PRIORIDADE ALTA — {item['Destaque']}"
                )
            elif item["Nível"] == "MODERADA":
                st.warning(
                    f"📈 OBSERVAR — {item['Destaque']}"
                )
            else:
                st.info(
                    "⚖️ Sem prioridade alta neste momento."
                )

            st.divider()

    central_oportunidades_live()


with aba_ranking:

    @st.fragment(
        run_every="20s"
    )
    def ranking_live():

        st.subheader(
            "🏆 Classificação de pressão ao vivo"
        )

        st.caption(
            "Atualização automática a cada 20 segundos • "
            "prioriza pressão ALTA, depois MODERADA e BAIXA"
        )

        jogos, status = buscar_jogos_live()

        if status != 200:
            st.error(
                f"Erro na API: {status}"
            )
            return

        if not jogos:
            st.info(
                "Nenhum jogo ao vivo para montar a classificação."
            )
            return

        ranking = criar_ranking_hibrido(
            jogos
        )

        f1, f2 = st.columns([1, 2])

        with f1:
            filtro_nivel = st.selectbox(
                "Filtrar pressão",
                [
                    "Todos",
                    "ALTA",
                    "MODERADA",
                    "BAIXA"
                ],
                key="ranking_filtro_nivel"
            )

        with f2:
            busca_time = st.text_input(
                "Buscar time",
                "",
                placeholder="Digite parte do nome do time",
                key="ranking_busca_time"
            )

        if filtro_nivel != "Todos":
            ranking = [
                item
                for item in ranking
                if item["Nível"] == filtro_nivel
            ]

        if busca_time.strip():
            termo = busca_time.strip().lower()

            ranking = [
                item
                for item in ranking
                if termo in item["Jogo"].lower()
            ]

        if not ranking:
            st.warning(
                "Nenhuma partida corresponde aos filtros escolhidos."
            )
            return

        alta = sum(
            1 for item in ranking
            if item["Nível"] == "ALTA"
        )

        moderada = sum(
            1 for item in ranking
            if item["Nível"] == "MODERADA"
        )

        baixa = sum(
            1 for item in ranking
            if item["Nível"] == "BAIXA"
        )

        r1, r2, r3, r4 = st.columns(4)

        r1.metric(
            "Jogos monitorados",
            len(ranking)
        )

        r2.metric(
            "Pressão alta",
            alta
        )

        r3.metric(
            "Pressão moderada",
            moderada
        )

        r4.metric(
            "Pressão baixa",
            baixa
        )

        st.divider()

        for posicao, item in enumerate(
            ranking,
            start=1
        ):
            st.markdown(
                f"## {posicao}º — {item['Jogo']}"
            )

            st.caption(
                f"⏱️ {item['Minuto']}' • "
                f"Placar {item['Placar']}"
            )

            c1, c2, c3, c4, c5 = st.columns(5)

            c1.metric(
                "Nível",
                f"{item['Ícone']} {item['Nível']}"
            )

            c2.metric(
                "Time em destaque",
                item["Destaque"]
            )

            c3.metric(
                "Índice",
                f"{item['Índice']:.1f}%"
            )

            c4.metric(
                "Momento 10 min",
                f"{item['Momento 10 min']:.1f}%"
            )

            c5.metric(
                "Diferença",
                f"{item['Diferença']:.1f} pts"
            )

            if item["Nível"] == "ALTA":
                st.error(
                    f"🔥 PRESSÃO ALTA — {item['Destaque']}"
                )
            elif item["Nível"] == "MODERADA":
                st.warning(
                    f"📈 PRESSÃO MODERADA — {item['Destaque']}"
                )
            else:
                st.info(
                    "⚖️ Pressão baixa ou jogo equilibrado."
                )

            st.caption(
                f"Posse: {item['Posse casa']:.0f}% × "
                f"{item['Posse visitante']:.0f}% • "
                f"Escanteios: {item['Escanteios casa']:.0f} × "
                f"{item['Escanteios visitante']:.0f} • "
                f"{item['Leitura']}"
            )

            st.divider()

    ranking_live()


with aba_replay:

    st.subheader(
        "🎞️ Replay histórico"
    )

    jogo_replay = buscar_fixture(
        FIXTURE_REPLAY,
        incluir_eventos=True
    )

    if not jogo_replay:
        st.error(
            "Não foi possível carregar "
            "o replay."
        )

    else:
        (
            casa,
            visitante,
            ids,
            nomes_por_id
        ) = identificar_times(
            jogo_replay
        )

        eventos = preparar_eventos(
            jogo_replay,
            nomes_por_id
        )

        minuto_maximo = max(
            [
                e["minuto_num"]
                for e in eventos
            ]
            or [90]
        )

        minuto_replay = st.slider(
            "⏱️ Minuto da partida",
            min_value=0,
            max_value=max(
                90,
                minuto_maximo
            ),
            value=0
        )

        eventos_ate_agora = [
            e
            for e in eventos
            if e["minuto_num"]
            <= minuto_replay
        ]

        gols_casa = 0
        gols_visitante = 0

        for evento in eventos_ate_agora:
            nome = str(
                evento["Evento"]
            ).lower()

            if "goal" in nome:
                if evento["Time"] == casa:
                    gols_casa += 1

                elif evento["Time"] == visitante:
                    gols_visitante += 1

        st.markdown(
            f"## ⚽ {casa} "
            f"{gols_casa} × "
            f"{gols_visitante} "
            f"{visitante}"
        )

        pressao = pressao_eventos(
            eventos,
            minuto_replay,
            casa,
            visitante,
            janela=10
        )

        p1, p2 = st.columns(2)

        p1.metric(
            casa,
            f"{pressao['indice_casa']}%"
        )

        p2.metric(
            visitante,
            f"{pressao['indice_visitante']}%"
        )

        st.write(
            pressao["leitura"]
        )

        if eventos_ate_agora:
            df_eventos = pd.DataFrame(
                eventos_ate_agora
            )

            st.dataframe(
                df_eventos[
                    [
                        "Tempo",
                        "Time",
                        "Evento",
                        "Jogador",
                        "Resultado"
                    ]
                ],
                width="stretch",
                hide_index=True
            )


with aba_sim:

    st.subheader(
        "🧪 Simulador"
    )

    st.caption(
        "Use esta aba para testar o motor de pressão e também o Histórico de Alertas."
    )

    s1, s2 = st.columns(2)

    with s1:
        st.markdown("### 🏠 Time A")

        sim_posse_h = st.slider(
            "Posse Time A",
            0,
            100,
            50,
            key="sim_posse_h"
        )

        sim_corners_h = st.number_input(
            "Escanteios Time A",
            min_value=0,
            value=3,
            key="sim_corners_h"
        )

        sim_dribles_h = st.slider(
            "Dribles certos Time A",
            0,
            100,
            50,
            key="sim_dribles_h"
        )

        sim_amarelos_h = st.number_input(
            "Amarelos Time A",
            min_value=0,
            value=1,
            key="sim_amarelos_h"
        )

    with s2:
        st.markdown("### ✈️ Time B")

        sim_posse_a = st.slider(
            "Posse Time B",
            0,
            100,
            50,
            key="sim_posse_a"
        )

        sim_corners_a = st.number_input(
            "Escanteios Time B",
            min_value=0,
            value=3,
            key="sim_corners_a"
        )

        sim_dribles_a = st.slider(
            "Dribles certos Time B",
            0,
            100,
            50,
            key="sim_dribles_a"
        )

        sim_amarelos_a = st.number_input(
            "Amarelos Time B",
            min_value=0,
            value=1,
            key="sim_amarelos_a"
        )

    sim_home = {
        "possession": sim_posse_h,
        "corners": sim_corners_h,
        "dribbles": sim_dribles_h,
        "yellow": sim_amarelos_h,
        "red": 0
    }

    sim_away = {
        "possession": sim_posse_a,
        "corners": sim_corners_a,
        "dribbles": sim_dribles_a,
        "yellow": sim_amarelos_a,
        "red": 0
    }

    sim_indice_h, sim_indice_a = calcular_indice(
        sim_home,
        sim_away
    )

    if sim_indice_h >= sim_indice_a:
        sim_posse_dominante = sim_home["possession"]
        sim_vantagem_corners = (
            sim_home["corners"]
            - sim_away["corners"]
        )
        sim_momento_aprox = sim_indice_h
    else:
        sim_posse_dominante = sim_away["possession"]
        sim_vantagem_corners = (
            sim_away["corners"]
            - sim_home["corners"]
        )
        sim_momento_aprox = sim_indice_a

    sim_qualidade = calcular_qualidade_alerta(
        max(sim_indice_h, sim_indice_a),
        sim_momento_aprox,
        sim_posse_dominante,
        sim_vantagem_corners
    )

    nivel_sim, icone_sim, dominante_sim, indice_sim = (
        classificar_pressao_simulador(
            sim_indice_h,
            sim_indice_a
        )
    )

    m1, m2, m3 = st.columns(3)

    m1.metric(
        "Índice Time A",
        f"{sim_indice_h:.1f}%"
    )

    m2.metric(
        "Índice Time B",
        f"{sim_indice_a:.1f}%"
    )

    m3.metric(
        "Nível atual",
        f"{icone_sim} {nivel_sim}"
    )

    if nivel_sim == "ALTA":
        st.error(
            f"🔥 PRESSÃO ALTA — {dominante_sim}"
        )
    elif nivel_sim == "MODERADA":
        st.warning(
            f"📈 PRESSÃO MODERADA — {dominante_sim}"
        )
    else:
        st.info(
            "⚖️ Cenário equilibrado ou pressão baixa."
        )

    st.write(
        "### 💎 Qualidade do alerta"
    )

    q1, q2 = st.columns(2)

    q1.metric(
        "Score de qualidade",
        f"{sim_qualidade['score']:.1f}/100"
    )

    q2.metric(
        "Classificação",
        f"{sim_qualidade['icone']} "
        f"{sim_qualidade['nivel']} "
        f"{sim_qualidade['estrelas']}"
    )

    st.caption(
        "No simulador, o momento recente é aproximado pelo maior índice atual. "
        "Esse score é experimental e serve para testar o comportamento do modelo."
    )

    sim_qualidade_gravacao = calcular_qualidade_alerta(
        indice_sim,
        indice_sim,
        sim_posse_dominante,
        sim_vantagem_corners
    )

    st.write(
        "### 💾 Score que será gravado"
    )

    sg1, sg2 = st.columns(2)

    sg1.metric(
        "Qualidade persistida",
        f"{sim_qualidade_gravacao['score']:.1f}/100"
    )

    sg2.metric(
        "Classificação persistida",
        sim_qualidade_gravacao["nivel"]
    )

    st.write(
        "### 🧪 Teste do Histórico de Alertas"
    )

    st.caption(
        "O botão abaixo grava somente quando o nível muda. "
        "Exemplo: BAIXA → MODERADA → ALTA."
    )

    if st.button(
        "🚨 Registrar nível atual no histórico",
        key="sim_registrar_alerta"
    ):
        mudou = registrar_alerta_simulador(
            nivel_sim,
            dominante_sim,
            indice_sim,
            sim_posse_dominante,
            sim_vantagem_corners
        )

        if mudou:
            st.success(
                f"✅ Mudança registrada: {nivel_sim}"
            )
        else:
            if (
                st.session_state.ultimo_nivel_simulador
                == nivel_sim
            ):
                st.info(
                    "ℹ️ Nível inicializado ou não houve mudança desde o último registro."
                )

    st.write(
        "Último nível registrado no simulador:",
        st.session_state.ultimo_nivel_simulador
        or "Nenhum"
    )

    if st.button(
        "🔄 Reiniciar teste de alertas",
        key="sim_reset_alertas"
    ):
        st.session_state.ultimo_nivel_simulador = None
        st.rerun()


with aba_hoje:

    hoje_br = data_hoje_brasil()

    st.subheader(
        "⚽ Jogos de hoje"
    )

    st.caption(
        f"Data no Brasil: {hoje_br.strftime('%d/%m/%Y')} • "
        "SportMonks + fonte gratuita complementar."
    )

    jogos_sm, status_sm = buscar_jogos_hoje_sportmonks()

    st.write(
        "### 🟢 Jogos cobertos pela SportMonks"
    )

    if status_sm != 200:
        st.warning(
            f"Não foi possível consultar a SportMonks agora "
            f"(status {status_sm})."
        )

    elif not jogos_sm:
        st.info(
            "Nenhuma partida de hoje foi encontrada nas ligas "
            "SportMonks configuradas no sistema."
        )

    else:
        st.success(
            f"✅ {len(jogos_sm)} partida(s) encontrada(s)"
        )

        for jogo in jogos_sm:
            (
                casa,
                visitante,
                _,
                _
            ) = identificar_times(
                jogo
            )

            liga = LIGAS.get(
                jogo.get("league_id"),
                "Liga"
            )

            gols_h, gols_a = placar_atual(
                jogo
            )

            estado = nome_estado_jogo(
                jogo
            )

            inicio = str(
                jogo.get(
                    "starting_at",
                    "-"
                )
            )

            st.markdown(
                f"⚽ **{casa} × {visitante}**"
            )

            detalhes = (
                f"🏆 {liga} • 🕒 {inicio}"
            )

            if estado:
                detalhes += f" • 📍 {estado}"

            if gols_h or gols_a:
                detalhes += (
                    f" • Placar: {gols_h} × {gols_a}"
                )

            st.caption(
                detalhes
            )

            st.divider()

    st.write(
        "### 🌎 Agenda complementar — football-data.org"
    )

    caminho_agenda_hoje = Path(
        "data/agenda_football_data.csv"
    )

    if not caminho_agenda_hoje.exists():
        st.warning(
            "Agenda do football-data.org ainda não está disponível."
        )

    elif caminho_agenda_hoje.stat().st_size == 0:
        st.info(
            "A agenda do football-data.org está vazia no momento."
        )

    else:
        try:
            agenda_hoje = pd.read_csv(
                caminho_agenda_hoje
            )

            if "data_hora" not in agenda_hoje.columns:
                st.warning(
                    "A agenda complementar está sem a coluna data_hora."
                )
            else:
                agenda_hoje["data_hora"] = pd.to_datetime(
                    agenda_hoje["data_hora"],
                    utc=True,
                    errors="coerce"
                )

                agenda_hoje = agenda_hoje.dropna(
                    subset=["data_hora"]
                )

                agenda_hoje["data_hora_brasilia"] = (
                    agenda_hoje["data_hora"]
                    .dt.tz_convert("America/Sao_Paulo")
                )

                agenda_hoje = agenda_hoje[
                    agenda_hoje["data_hora_brasilia"].dt.date
                    == hoje_br
                ].copy()

                agenda_hoje = agenda_hoje.sort_values(
                    "data_hora_brasilia"
                )

                if agenda_hoje.empty:
                    st.info(
                        "Nenhuma partida foi encontrada na agenda "
                        "complementar para hoje."
                    )
                else:
                    filtro_agenda = st.text_input(
                        "Filtrar competição ou time",
                        "",
                        placeholder="Ex.: Premier League, Arsenal...",
                        key="filtro_football_data_hoje"
                    )

                    if filtro_agenda.strip():
                        termo = filtro_agenda.strip().lower()

                        mascara = (
                            agenda_hoje["casa"].fillna("")
                            .astype(str).str.lower().str.contains(
                                termo,
                                regex=False
                            )
                            | agenda_hoje["fora"].fillna("")
                            .astype(str).str.lower().str.contains(
                                termo,
                                regex=False
                            )
                            | agenda_hoje["competicao"].fillna("")
                            .astype(str).str.lower().str.contains(
                                termo,
                                regex=False
                            )
                        )

                        agenda_hoje = agenda_hoje[
                            mascara
                        ].copy()

                    st.success(
                        f"✅ {len(agenda_hoje)} partida(s) encontrada(s) "
                        "na agenda complementar"
                    )

                    for _, jogo in agenda_hoje.iterrows():
                        data_local = jogo[
                            "data_hora_brasilia"
                        ]

                        horario = data_local.strftime(
                            "%H:%M"
                        )

                        casa = jogo.get(
                            "casa",
                            "Casa"
                        )

                        fora = jogo.get(
                            "fora",
                            "Visitante"
                        )

                        competicao = jogo.get(
                            "competicao",
                            "Competição"
                        )

                        rodada = jogo.get(
                            "rodada",
                            "-"
                        )

                        status = jogo.get(
                            "status",
                            "-"
                        )

                        st.markdown(
                            f"⚽ **{casa} × {fora}**"
                        )

                        st.caption(
                            f"🕒 {horario} • 🏆 {competicao} • "
                            f"Rodada {rodada} • 📌 {status}"
                        )

                        st.divider()

        except Exception as erro_agenda_hoje:
            st.warning(
                "Não foi possível carregar a agenda complementar "
                f"agora: {erro_agenda_hoje}"
            )

    st.info(
        "ℹ️ A aba 'Jogos de hoje' reúne SportMonks + "
        "football-data.org. Pressão, score e validação automática "
        "continuam exclusivos das partidas cobertas pela SportMonks."
    )


with aba_futuros:

    st.subheader("📅 Próximas partidas")

    caminho_agenda = Path("data/agenda_football_data.csv")

    if caminho_agenda.exists():

        agenda = pd.read_csv(caminho_agenda)

        if not agenda.empty:

            agenda["data_hora"] = pd.to_datetime(
                agenda["data_hora"],
                utc=True,
                errors="coerce"
            )

            agenda = agenda.dropna(
                subset=["data_hora"]
            )

            agora_utc = pd.Timestamp.now(tz="UTC")

            agenda = agenda[
                agenda["data_hora"] >= agora_utc
            ].copy()

            agenda = agenda.sort_values(
                "data_hora"
            )

            agenda["data_hora_brasilia"] = (
                agenda["data_hora"]
                .dt.tz_convert("America/Sao_Paulo")
            )

            st.caption(
                "Agenda carregada via football-data.org"
            )

            st.write(
                f"Partidas futuras encontradas: "
                f"{len(agenda)}"
            )

            for _, jogo in agenda.head(30).iterrows():

                data_local = jogo[
                    "data_hora_brasilia"
                ]

                data_formatada = data_local.strftime(
                    "%d/%m/%Y às %H:%M"
                )

                casa = jogo.get(
                    "casa",
                    "Casa"
                )

                fora = jogo.get(
                    "fora",
                    "Visitante"
                )

                competicao = jogo.get(
                    "competicao",
                    "Competição"
                )

                rodada = jogo.get(
                    "rodada",
                    "-"
                )

                status = jogo.get(
                    "status",
                    "-"
                )

                st.write(
                    f"⚽ **{casa} x {fora}**  \n"
                    f"📅 {data_formatada}  \n"
                    f"🏆 {competicao} • Rodada {rodada}  \n"
                    f"📌 Status: {status}"
                )

                st.divider()

        else:
            st.info(
                "A agenda está vazia no momento."
            )

    else:
        st.warning(
            "Arquivo data/agenda_football_data.csv "
            "ainda não encontrado."
        )
with aba_historico:

    st.subheader(
        "💾 Histórico salvo"
    )

    if ARQUIVO_HISTORICO.exists():
        historico_salvo = pd.read_csv(
            ARQUIVO_HISTORICO
        )

        st.success(
            f"✅ {len(historico_salvo)} "
            "registros salvos"
        )

        st.dataframe(
            historico_salvo,
            width="stretch"
        )

    else:
        st.info(
            "Ainda não existe histórico salvo."
        )

with aba_alertas:

    st.subheader(
        "🚨 Histórico de alertas"
    )

    st.caption(
        "Registra mudanças de nível de pressão e salva também "
        "o score de qualidade calculado no momento do alerta."
    )

    alertas_salvos = ler_alertas_historico()

    if not alertas_salvos.empty:

        # Compatibilidade com registros antigos:
        # placar SIMULAÇÃO => SIMULACAO; demais => REAL.
        origem_atual = (
            alertas_salvos["origem"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        mascara_sem_origem = origem_atual.eq("")

        alertas_salvos.loc[
            mascara_sem_origem
            & alertas_salvos["placar"]
            .astype(str)
            .str.upper()
            .str.contains("SIMULA"),
            "origem"
        ] = "SIMULACAO"

        alertas_salvos.loc[
            mascara_sem_origem
            & ~alertas_salvos["placar"]
            .astype(str)
            .str.upper()
            .str.contains("SIMULA"),
            "origem"
        ] = "REAL"

        reais_alertas = alertas_salvos[
            alertas_salvos["origem"]
            .astype(str)
            .eq("REAL")
        ].copy()

        simulados_alertas = alertas_salvos[
            alertas_salvos["origem"]
            .astype(str)
            .eq("SIMULACAO")
        ].copy()

        st.success(
            f"✅ {len(alertas_salvos)} mudança(s) de pressão registrada(s)"
        )

        r1, r2, r3 = st.columns(3)

        r1.metric(
            "🟢 Alertas REAIS",
            len(reais_alertas)
        )

        r2.metric(
            "🧪 Alertas de SIMULAÇÃO",
            len(simulados_alertas)
        )

        scores_reais = pd.to_numeric(
            reais_alertas["qualidade_score"],
            errors="coerce"
        ).dropna()

        qualidade_real_media = (
            scores_reais.mean()
            if len(scores_reais) > 0
            else 0
        )

        r3.metric(
            "💎 Qualidade média REAL",
            (
                f"{qualidade_real_media:.1f}/100"
                if len(scores_reais) > 0
                else "Sem dados"
            )
        )

        a1, a2, a3, a4 = st.columns(4)

        a1.metric(
            "Entradas em ALTA",
            int(
                (
                    alertas_salvos["nivel_novo"]
                    .astype(str)
                    == "ALTA"
                ).sum()
            )
        )

        a2.metric(
            "Entradas em MODERADA",
            int(
                (
                    alertas_salvos["nivel_novo"]
                    .astype(str)
                    == "MODERADA"
                ).sum()
            )
        )

        a3.metric(
            "Entradas em BAIXA",
            int(
                (
                    alertas_salvos["nivel_novo"]
                    .astype(str)
                    == "BAIXA"
                ).sum()
            )
        )

        scores = pd.to_numeric(
            alertas_salvos["qualidade_score"],
            errors="coerce"
        ).dropna()

        score_medio = (
            scores.mean()
            if len(scores) > 0
            else 0
        )

        a4.metric(
            "Qualidade média geral",
            f"{score_medio:.1f}/100"
        )

        st.write(
            "### 💎 Distribuição por qualidade"
        )

        qualidade_counts = (
            alertas_salvos["qualidade_nivel"]
            .fillna("Sem classificação")
            .astype(str)
            .replace("", "Sem classificação")
            .value_counts()
            .rename_axis("Qualidade")
            .reset_index(name="Quantidade")
        )

        st.dataframe(
            qualidade_counts,
            width="stretch",
            hide_index=True
        )

        st.write(
            "### 📋 Registros"
        )

        colunas_exibir = [
            "data_hora",
            "jogo",
            "minuto",
            "placar",
            "nivel_anterior",
            "nivel_novo",
            "time_destaque",
            "indice",
            "momento_10_min",
            "qualidade_score",
            "qualidade_nivel",
            "origem"
        ]

        st.dataframe(
            alertas_salvos[
                colunas_exibir
            ].sort_values(
                "data_hora",
                ascending=False
            ),
            width="stretch",
            hide_index=True
        )

        st.write(
            "### 🟢 Base REAL para calibração"
        )

        if reais_alertas.empty:
            st.info(
                "Ainda não existem alertas REAIS. "
                "As simulações ficam armazenadas, mas não entram na calibração real."
            )
        else:
            st.dataframe(
                reais_alertas[
                    colunas_exibir
                ].sort_values(
                    "data_hora",
                    ascending=False
                ),
                width="stretch",
                hide_index=True
            )

        st.download_button(
            "⬇️ Baixar histórico de alertas",
            data=alertas_salvos.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="historico_alertas.csv",
            mime="text/csv"
        )

        st.caption(
            "Registros antigos podem aparecer sem score. "
            "Os próximos alertas reais serão gravados com qualidade automaticamente."
        )

    else:

        st.info(
            "Ainda não há mudanças de pressão registradas. "
            "O arquivo será criado automaticamente quando um jogo ao vivo "
            "mudar de nível."
        )


def total_gols_placar_auditoria(placar):
    texto = str(placar).lower().replace("×", "x").replace("-", "x")
    partes = texto.split("x")
    if len(partes) != 2:
        return None
    try:
        return int(float(partes[0].strip())) + int(float(partes[1].strip()))
    except (TypeError, ValueError):
        return None


def construir_auditoria_sinais(df_monitoramento, df_validacao_af=None):
    colunas_saida = [
        "data_hora", "fixture_id", "jogo", "liga", "minuto", "placar",
        "time_destaque", "indice_destaque", "dna_pressao", "dna_score",
        "novos_chutes_gol", "novos_escanteios", "novas_finalizacoes",
        "elegivel_v2_sombra", "motivo_v2_sombra",
        "elegivel_v3_sombra", "motivo_v3_sombra",
        "versao_experimento", "versao_filtro_v1",
        "versao_filtro_v2", "versao_filtro_v3",
        "versao_filtro_v4", "previsao_v4_proximo_gol",
        "motivo_v4_proximo_gol", "status_proximo_gol",
        "time_proximo_gol", "minuto_proximo_gol",
        "resultado_proximo_gol_v4", "odd_time_destaque", "odd_adversario",
        "odd_nenhum_gol", "status_captura_odds_v4",
        "mercado_odds_v4", "data_hora_odds_v4", "odd_previsao_v4",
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
        "decisao", "explicacao", "etapa_confirmacao",
        "curva_pressao", "variacao_indice",
        "resultado_5_min", "resultado_10_min",
        "resultado_gol", "time_gol",
        "gol_time_destaque_5_min", "gol_time_destaque_10_min",
        "origem_registro",
    ]
    if df_monitoramento is None or df_monitoramento.empty:
        return pd.DataFrame(columns=colunas_saida)

    base = df_monitoramento.copy()
    for coluna in [
        "data_hora", "fixture_id", "jogo", "liga", "minuto", "placar",
        "time_destaque", "indice_destaque", "dna_pressao", "dna_score",
        "dna_motivos", "nivel_pressao", "qualidade_coleta",
        "elegivel_telegram", "motivo_bloqueio", "rastreamento_id",
        "novos_chutes_gol", "novos_escanteios", "novas_finalizacoes",
        "elegivel_v2_sombra", "motivo_v2_sombra",
        "elegivel_v3_sombra", "motivo_v3_sombra",
        "versao_experimento", "versao_filtro_v1",
        "versao_filtro_v2", "versao_filtro_v3",
        "versao_filtro_v4", "previsao_v4_proximo_gol",
        "motivo_v4_proximo_gol", "status_proximo_gol",
        "time_proximo_gol", "minuto_proximo_gol",
        "resultado_proximo_gol_v4", "odd_time_destaque", "odd_adversario",
        "odd_nenhum_gol", "status_captura_odds_v4",
        "mercado_odds_v4", "data_hora_odds_v4", "odd_previsao_v4",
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
        "rastreamento_origem_minuto", "rastreamento_etapa",
        "curva_pressao", "variacao_indice",
    ]:
        if coluna not in base.columns:
            base[coluna] = ""

    base["minuto_num"] = pd.to_numeric(base["minuto"], errors="coerce")
    base["data_ordem"] = pd.to_datetime(base["data_hora"], errors="coerce")
    base["gols_total"] = base["placar"].apply(total_gols_placar_auditoria)
    base = base.sort_values(["fixture_id", "minuto_num", "data_ordem"])
    nivel_normalizado = base["nivel_pressao"].fillna("").astype(str).str.upper()
    dna_normalizado = base["dna_pressao"].fillna("").astype(str).str.upper()
    indice_num = pd.to_numeric(base["indice_destaque"], errors="coerce").fillna(0)
    dna_score_num = pd.to_numeric(base["dna_score"], errors="coerce").fillna(0)

    pressao_alta = nivel_normalizado.eq("ALTA")
    quase_sinal = (
        nivel_normalizado.isin(["MODERADA", "COLETANDO"])
        & base["minuto_num"].between(10, 80, inclusive="both")
        & (
            indice_num.ge(60)
            | dna_score_num.ge(50)
            | dna_normalizado.isin(["PERIGOSA", "DESESPERADA"])
        )
    )
    candidatos = base[pressao_alta | quase_sinal].copy()
    ids_rastreamento = candidatos["rastreamento_id"].fillna("").astype(str).str.strip()
    com_id = candidatos[
        ~ids_rastreamento.str.lower().isin(["", "nan", "none"])
    ].drop_duplicates("rastreamento_id", keep="first")
    sem_id = candidatos[
        ids_rastreamento.str.lower().isin(["", "nan", "none"])
    ]
    candidatos = pd.concat([com_id, sem_id], ignore_index=False).sort_values(
        ["fixture_id", "minuto_num", "data_ordem"]
    )

    linhas = []
    for _, candidato in candidatos.iterrows():
        minuto = candidato["minuto_num"]
        gols_iniciais = candidato["gols_total"]
        posteriores = base[
            base["fixture_id"].astype(str).eq(str(candidato["fixture_id"]))
            & (base["minuto_num"] > minuto)
        ].copy()
        posteriores["delta_min"] = posteriores["minuto_num"] - minuto

        def resultado_janela(limite):
            janela = posteriores[
                (posteriores["delta_min"] >= limite)
                & (posteriores["delta_min"] <= limite + 5)
            ]
            if janela.empty or pd.isna(gols_iniciais):
                return "⏳ SEM JANELA"
            gols_depois = janela.iloc[0]["gols_total"]
            if pd.isna(gols_depois):
                return "⏳ SEM JANELA"
            return "🟢 GOL" if gols_depois > gols_iniciais else "⚪ SEM GOL"

        nivel_candidato = str(candidato["nivel_pressao"]).upper()
        aprovado = str(candidato["elegivel_telegram"]).upper() == "SIM"
        if nivel_candidato != "ALTA":
            decisao = "👻 MODO SOMBRA"
            razoes_sombra = []
            if pd.to_numeric(candidato["indice_destaque"], errors="coerce") >= 60:
                razoes_sombra.append("índice próximo do sinal")
            if pd.to_numeric(candidato["dna_score"], errors="coerce") >= 50:
                razoes_sombra.append("DNA score relevante")
            if str(candidato["dna_pressao"]).upper() in {"PERIGOSA", "DESESPERADA"}:
                razoes_sombra.append(f"DNA {candidato['dna_pressao']}")
            explicacao = (
                "Observado silenciosamente: "
                + ", ".join(razoes_sombra)
                + f"; pressão ainda {candidato['nivel_pressao']}."
            )
        elif aprovado:
            decisao = "✅ ENVIADO"
            explicacao = (
                f"Escudo aprovado: dados {candidato['qualidade_coleta']}; "
                f"DNA {candidato['dna_pressao']} ({candidato['dna_score']}). "
                f"{candidato['dna_motivos']}"
            )
        else:
            decisao = "🛡️ BLOQUEADO"
            motivo = str(candidato["motivo_bloqueio"]).strip()
            explicacao = motivo if motivo and motivo.lower() not in {"nan", "none"} else (
                "Não cumpriu todos os critérios do Escudo de Qualidade."
            )

        leitura_curva = candidato
        rastreamento_id = str(candidato["rastreamento_id"]).strip()
        if rastreamento_id and rastreamento_id.lower() not in {"nan", "none"}:
            leituras_rastreamento = base[
                base["rastreamento_id"].astype(str).eq(rastreamento_id)
                & (base["minuto_num"] >= minuto)
            ]
            if not leituras_rastreamento.empty:
                leitura_curva = leituras_rastreamento.iloc[-1]

        linhas.append({
            "data_hora": candidato["data_hora"],
            "fixture_id": candidato["fixture_id"],
            "jogo": candidato["jogo"],
            "liga": candidato["liga"],
            "minuto": candidato["minuto"],
            "placar": candidato["placar"],
            "time_destaque": candidato["time_destaque"],
            "indice_destaque": candidato["indice_destaque"],
            "dna_pressao": candidato["dna_pressao"],
            "dna_score": candidato["dna_score"],
            "novos_chutes_gol": candidato["novos_chutes_gol"],
            "novos_escanteios": candidato["novos_escanteios"],
            "novas_finalizacoes": candidato["novas_finalizacoes"],
            "elegivel_v2_sombra": candidato["elegivel_v2_sombra"],
            "motivo_v2_sombra": candidato["motivo_v2_sombra"],
            "elegivel_v3_sombra": candidato["elegivel_v3_sombra"],
            "motivo_v3_sombra": candidato["motivo_v3_sombra"],
            "versao_experimento": candidato["versao_experimento"],
            "versao_filtro_v1": candidato["versao_filtro_v1"],
            "versao_filtro_v2": candidato["versao_filtro_v2"],
            "versao_filtro_v3": candidato["versao_filtro_v3"],
            "versao_filtro_v4": candidato["versao_filtro_v4"],
            "previsao_v4_proximo_gol": candidato["previsao_v4_proximo_gol"],
            "motivo_v4_proximo_gol": candidato["motivo_v4_proximo_gol"],
            "status_proximo_gol": candidato["status_proximo_gol"],
            "time_proximo_gol": candidato["time_proximo_gol"],
            "minuto_proximo_gol": candidato["minuto_proximo_gol"],
            "resultado_proximo_gol_v4": candidato[
                "resultado_proximo_gol_v4"
            ],
            "odd_time_destaque": candidato["odd_time_destaque"],
            "odd_adversario": candidato["odd_adversario"],
            "odd_nenhum_gol": candidato["odd_nenhum_gol"],
            "status_captura_odds_v4": candidato["status_captura_odds_v4"],
            "mercado_odds_v4": candidato["mercado_odds_v4"],
            "data_hora_odds_v4": candidato["data_hora_odds_v4"],
            "odd_previsao_v4": candidato["odd_previsao_v4"],
            "versao_filtro_v41": candidato["versao_filtro_v41"],
            "elegivel_v41_sombra": candidato["elegivel_v41_sombra"],
            "previsao_v41_proximo_gol": candidato[
                "previsao_v41_proximo_gol"
            ],
            "motivo_v41_proximo_gol": candidato["motivo_v41_proximo_gol"],
            "resultado_proximo_gol_v41": candidato[
                "resultado_proximo_gol_v41"
            ],
            "odd_previsao_v41": candidato["odd_previsao_v41"],
            "versao_filtro_v42": candidato["versao_filtro_v42"],
            "elegivel_v42_sombra": candidato["elegivel_v42_sombra"],
            "previsao_v42_proximo_gol": candidato[
                "previsao_v42_proximo_gol"
            ],
            "motivo_v42_proximo_gol": candidato[
                "motivo_v42_proximo_gol"
            ],
            "resultado_proximo_gol_v42": candidato[
                "resultado_proximo_gol_v42"
            ],
            "odd_previsao_v42": candidato["odd_previsao_v42"],
            "versao_filtro_v43": candidato["versao_filtro_v43"],
            "elegivel_v43_sombra": candidato["elegivel_v43_sombra"],
            "previsao_v43_proximo_gol": candidato[
                "previsao_v43_proximo_gol"
            ],
            "motivo_v43_proximo_gol": candidato[
                "motivo_v43_proximo_gol"
            ],
            "resultado_proximo_gol_v43": candidato[
                "resultado_proximo_gol_v43"
            ],
            "odd_previsao_v43": candidato["odd_previsao_v43"],
            "versao_filtro_v44": candidato["versao_filtro_v44"],
            "elegivel_v44_sombra": candidato["elegivel_v44_sombra"],
            "previsao_v44_proximo_gol": candidato[
                "previsao_v44_proximo_gol"
            ],
            "motivo_v44_proximo_gol": candidato[
                "motivo_v44_proximo_gol"
            ],
            "resultado_proximo_gol_v44": candidato[
                "resultado_proximo_gol_v44"
            ],
            "odd_previsao_v44": candidato["odd_previsao_v44"],
            "snapshot_alerta_original": candidato[
                "snapshot_alerta_original"
            ],
            "decisao": decisao,
            "explicacao": explicacao,
            "etapa_confirmacao": leitura_curva["rastreamento_etapa"],
            "curva_pressao": leitura_curva["curva_pressao"],
            "variacao_indice": leitura_curva["variacao_indice"],
            "resultado_5_min": resultado_janela(5),
            "resultado_10_min": resultado_janela(10),
            "resultado_gol": "",
            "time_gol": "",
            "gol_time_destaque_5_min": "",
            "gol_time_destaque_10_min": "",
            "origem_registro": "SNAPSHOT",
        })

    auditoria = pd.DataFrame(linhas, columns=colunas_saida)
    if df_validacao_af is None or df_validacao_af.empty:
        return auditoria

    # Um sinal ENVIADO somente é real quando existe no arquivo que o worker
    # grava antes de chamar o Telegram. Snapshots elegíveis não podem ser
    # contados como mensagens enviadas.
    auditoria = auditoria[~auditoria["decisao"].eq("✅ ENVIADO")].copy()
    validacoes = df_validacao_af.copy()
    for coluna in [
        "id_alerta", "data_hora_alerta", "fixture_id", "jogo",
        "minuto_alerta", "placar_alerta", "time_destaque",
        "indice_alerta", "liga", "dna_pressao", "dna_score",
        "dna_motivos", "gol_ate_5_min", "gol_ate_10_min",
        "novos_chutes_gol", "novos_escanteios", "novas_finalizacoes",
        "elegivel_v2_sombra", "motivo_v2_sombra",
        "elegivel_v3_sombra", "motivo_v3_sombra",
        "versao_experimento", "versao_filtro_v1",
        "versao_filtro_v2", "versao_filtro_v3",
        "versao_filtro_v4", "previsao_v4_proximo_gol",
        "motivo_v4_proximo_gol", "status_proximo_gol",
        "time_proximo_gol", "minuto_proximo_gol",
        "resultado_proximo_gol_v4", "odd_time_destaque",
        "odd_nenhum_gol",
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
        "resultado_gol", "time_gol", "gol_time_destaque_5_min",
        "gol_time_destaque_10_min",
    ]:
        if coluna not in validacoes.columns:
            validacoes[coluna] = ""

    def resultado_validacao(valor):
        texto = str(valor).strip().upper()
        if texto == "SIM":
            return "🟢 GOL"
        if texto in {"NÃO", "NAO"}:
            return "⚪ SEM GOL"
        return "⏳ SEM JANELA"

    alertas_reais = []
    for _, alerta in validacoes.iterrows():
        id_alerta = str(alerta.get("id_alerta", "")).strip()
        if not id_alerta or id_alerta.lower() in {"nan", "none"}:
            continue
        fixture_id = str(alerta.get("fixture_id", ""))
        minuto_alerta = pd.to_numeric(
            pd.Series([alerta.get("minuto_alerta", "")]), errors="coerce"
        ).iloc[0]
        correspondentes = base[
            base["fixture_id"].astype(str).eq(fixture_id)
        ].copy()
        if not correspondentes.empty and not pd.isna(minuto_alerta):
            correspondentes["distancia_alerta"] = (
                correspondentes["minuto_num"] - float(minuto_alerta)
            ).abs()
            snapshot = correspondentes.sort_values(
                ["distancia_alerta", "data_ordem"]
            ).iloc[0]
        else:
            snapshot = pd.Series(dtype="object")

        # A curva exibida no alerta real deve ter começado no próprio minuto
        # do alerta. Isso impede herdar, por exemplo, "GOL APÓS O SINAL" de
        # um rastreamento anterior do mesmo jogo.
        leitura_curva_alerta = pd.Series(dtype="object")
        if not correspondentes.empty and not pd.isna(minuto_alerta):
            origens = pd.to_numeric(
                correspondentes["rastreamento_origem_minuto"], errors="coerce"
            )
            curvas_do_alerta = correspondentes[
                origens.eq(float(minuto_alerta))
                & correspondentes["minuto_num"].ge(float(minuto_alerta))
            ].copy()
            if not curvas_do_alerta.empty:
                leitura_curva_alerta = curvas_do_alerta.sort_values(
                    ["minuto_num", "data_ordem"]
                ).iloc[-1]

        def valor_alerta(nome_alerta, nome_snapshot=""):
            valor = alerta.get(nome_alerta, "")
            if str(valor).strip().lower() not in {"", "nan", "none"}:
                return valor
            return snapshot.get(nome_snapshot or nome_alerta, "")

        dna = valor_alerta("dna_pressao")
        dna_score = valor_alerta("dna_score")
        motivos = valor_alerta("dna_motivos")
        alertas_reais.append({
            "data_hora": alerta.get("data_hora_alerta", ""),
            "fixture_id": alerta.get("fixture_id", ""),
            "jogo": valor_alerta("jogo"),
            "liga": valor_alerta("liga"),
            "minuto": alerta.get("minuto_alerta", ""),
            "placar": alerta.get("placar_alerta", ""),
            "time_destaque": alerta.get("time_destaque", ""),
            "indice_destaque": alerta.get("indice_alerta", ""),
            "dna_pressao": dna,
            "dna_score": dna_score,
            "novos_chutes_gol": valor_alerta("novos_chutes_gol"),
            "novos_escanteios": valor_alerta("novos_escanteios"),
            "novas_finalizacoes": valor_alerta("novas_finalizacoes"),
            "elegivel_v2_sombra": valor_alerta("elegivel_v2_sombra"),
            "motivo_v2_sombra": valor_alerta("motivo_v2_sombra"),
            "elegivel_v3_sombra": valor_alerta("elegivel_v3_sombra"),
            "motivo_v3_sombra": valor_alerta("motivo_v3_sombra"),
            "versao_experimento": valor_alerta("versao_experimento"),
            "versao_filtro_v1": valor_alerta("versao_filtro_v1"),
            "versao_filtro_v2": valor_alerta("versao_filtro_v2"),
            "versao_filtro_v3": valor_alerta("versao_filtro_v3"),
            "versao_filtro_v4": valor_alerta("versao_filtro_v4"),
            "previsao_v4_proximo_gol": valor_alerta(
                "previsao_v4_proximo_gol"
            ),
            "motivo_v4_proximo_gol": valor_alerta(
                "motivo_v4_proximo_gol"
            ),
            "status_proximo_gol": valor_alerta("status_proximo_gol"),
            "time_proximo_gol": valor_alerta("time_proximo_gol"),
            "minuto_proximo_gol": valor_alerta("minuto_proximo_gol"),
            "resultado_proximo_gol_v4": valor_alerta(
                "resultado_proximo_gol_v4"
            ),
            "odd_time_destaque": valor_alerta("odd_time_destaque"),
            "odd_adversario": valor_alerta("odd_adversario"),
            "odd_nenhum_gol": valor_alerta("odd_nenhum_gol"),
            "status_captura_odds_v4": valor_alerta(
                "status_captura_odds_v4"
            ),
            "mercado_odds_v4": valor_alerta("mercado_odds_v4"),
            "data_hora_odds_v4": valor_alerta("data_hora_odds_v4"),
            "odd_previsao_v4": valor_alerta("odd_previsao_v4"),
            "versao_filtro_v41": valor_alerta("versao_filtro_v41"),
            "elegivel_v41_sombra": valor_alerta("elegivel_v41_sombra"),
            "previsao_v41_proximo_gol": valor_alerta(
                "previsao_v41_proximo_gol"
            ),
            "motivo_v41_proximo_gol": valor_alerta(
                "motivo_v41_proximo_gol"
            ),
            "resultado_proximo_gol_v41": valor_alerta(
                "resultado_proximo_gol_v41"
            ),
            "odd_previsao_v41": valor_alerta("odd_previsao_v41"),
            "versao_filtro_v42": valor_alerta("versao_filtro_v42"),
            "elegivel_v42_sombra": valor_alerta("elegivel_v42_sombra"),
            "previsao_v42_proximo_gol": valor_alerta(
                "previsao_v42_proximo_gol"
            ),
            "motivo_v42_proximo_gol": valor_alerta(
                "motivo_v42_proximo_gol"
            ),
            "resultado_proximo_gol_v42": valor_alerta(
                "resultado_proximo_gol_v42"
            ),
            "odd_previsao_v42": valor_alerta("odd_previsao_v42"),
            "versao_filtro_v43": valor_alerta("versao_filtro_v43"),
            "elegivel_v43_sombra": valor_alerta("elegivel_v43_sombra"),
            "previsao_v43_proximo_gol": valor_alerta(
                "previsao_v43_proximo_gol"
            ),
            "motivo_v43_proximo_gol": valor_alerta(
                "motivo_v43_proximo_gol"
            ),
            "resultado_proximo_gol_v43": valor_alerta(
                "resultado_proximo_gol_v43"
            ),
            "odd_previsao_v43": valor_alerta("odd_previsao_v43"),
            "versao_filtro_v44": valor_alerta("versao_filtro_v44"),
            "elegivel_v44_sombra": valor_alerta("elegivel_v44_sombra"),
            "previsao_v44_proximo_gol": valor_alerta(
                "previsao_v44_proximo_gol"
            ),
            "motivo_v44_proximo_gol": valor_alerta(
                "motivo_v44_proximo_gol"
            ),
            "resultado_proximo_gol_v44": valor_alerta(
                "resultado_proximo_gol_v44"
            ),
            "odd_previsao_v44": valor_alerta("odd_previsao_v44"),
            "snapshot_alerta_original": valor_alerta(
                "snapshot_alerta_original"
            ),
            "decisao": "✅ ENVIADO",
            "explicacao": (
                f"Alerta confirmado no registro do Telegram. DNA {dna} "
                f"({dna_score}). {motivos}"
            ).strip(),
            "etapa_confirmacao": alerta.get(
                "status", leitura_curva_alerta.get("rastreamento_etapa", "")
            ),
            "curva_pressao": leitura_curva_alerta.get("curva_pressao", ""),
            "variacao_indice": leitura_curva_alerta.get("variacao_indice", ""),
            "resultado_5_min": resultado_validacao(
                alerta.get("gol_ate_5_min", "")
            ),
            "resultado_10_min": resultado_validacao(
                alerta.get("gol_ate_10_min", "")
            ),
            "resultado_gol": alerta.get("resultado_gol", ""),
            "time_gol": alerta.get("time_gol", ""),
            "gol_time_destaque_5_min": alerta.get(
                "gol_time_destaque_5_min", ""
            ),
            "gol_time_destaque_10_min": alerta.get(
                "gol_time_destaque_10_min", ""
            ),
            "origem_registro": "TELEGRAM",
        })

    if alertas_reais:
        auditoria = pd.concat(
            [auditoria, pd.DataFrame(alertas_reais, columns=colunas_saida)],
            ignore_index=True,
        )
    return auditoria


with aba_validacao:

    st.subheader(
        "🎯 Validação dos alertas ALTA"
    )

    st.caption(
        "Avalia o que acontece após alertas de pressão ALTA em até 10 minutos "
        "e separa a performance REAL por gol, escanteio e qualidade do alerta."
    )

    st.info(
        "A captura REAL é automática. Para validar gols e eventos corretamente, "
        "o fixture ao vivo é consultado com events.type e statistics.type."
    )

    st.write(
        "### 💾 Backup da validação"
    )

    if persistencia_github_ativa():
        st.success(
            "☁️ Persistência remota GitHub ATIVA — "
            "as validações são salvas localmente e replicadas no repositório."
        )
    else:
        st.info(
            "☁️ Persistência remota ainda não configurada. "
            "O sistema continua funcionando com CSV local + backup manual."
        )

    df_backup_atual = ler_validacoes()

    csv_backup = df_backup_atual.to_csv(
        index=False
    ).encode("utf-8-sig")

    b1, b2 = st.columns(2)

    with b1:
        st.download_button(
            "⬇️ Baixar backup da validação",
            data=csv_backup,
            file_name="validacao_alertas_backup.csv",
            mime="text/csv",
            use_container_width=True
        )

    with b2:
        arquivo_backup = st.file_uploader(
            "Restaurar backup CSV",
            type=["csv"],
            key="upload_backup_validacao"
        )

    if arquivo_backup is not None:
        try:
            df_importado = pd.read_csv(
                arquivo_backup
            )

            valido, faltantes = validar_backup_validacao(
                df_importado
            )

            if not valido:
                st.error(
                    "O arquivo não parece ser um backup válido da validação. "
                    "Colunas ausentes: "
                    + ", ".join(faltantes)
                )
            else:
                st.warning(
                    f"Backup válido detectado com {len(df_importado)} registro(s). "
                    "Restaurar substituirá a base atual de validação."
                )

                confirmar = st.checkbox(
                    "Confirmo que desejo substituir a base atual",
                    key="confirmar_restore_validacao"
                )

                if st.button(
                    "♻️ Restaurar este backup",
                    disabled=not confirmar,
                    use_container_width=True
                ):
                    df_importado.to_csv(
                        ARQUIVO_VALIDACAO,
                        index=False
                    )
                    st.success(
                        f"Backup restaurado com sucesso: "
                        f"{len(df_importado)} registro(s)."
                    )
                    st.rerun()

        except Exception as erro:
            st.error(
                f"Não foi possível ler este CSV: {erro}"
            )

    st.caption(
        "O backup contém os registros da validação. "
        "Antes de restaurar, o sistema confere a estrutura mínima do CSV."
    )

    st.divider()

    df_validacao = ler_validacoes()

    df_validacao, financeiro_alterou = (
        atualizar_resultados_financeiros(df_validacao)
    )

    if financeiro_alterou:
        salvar_validacoes(df_validacao)

    st.write(
        "### 💰 Banca simulada — R$ 50"
    )

    st.caption(
        "Mercado experimental: gol nos próximos 10 minutos após o alerta ALTA. "
        "A odd é informada manualmente e nenhuma aposta real é realizada."
    )

    alertas_reais = df_validacao[
        df_validacao["status"].astype(str) != "DEMO"
    ].copy()

    if alertas_reais.empty:
        st.info(
            "Quando surgir um alerta ALTA real, ele aparecerá aqui para registrar a odd."
        )
    else:
        opcoes_alerta = alertas_reais["id_alerta"].astype(str).tolist()

        def rotulo_alerta(id_alerta):
            linha = alertas_reais[
                alertas_reais["id_alerta"].astype(str) == str(id_alerta)
            ].iloc[0]
            return (
                f"{linha['jogo']} • {linha['minuto_alerta']}' • "
                f"{linha['placar_alerta']} • {linha['time_destaque']}"
            )

        with st.form("registrar_entrada_simulada"):
            id_escolhido = st.selectbox(
                "Alerta",
                opcoes_alerta,
                format_func=rotulo_alerta
            )

            e1, e2 = st.columns(2)

            with e1:
                odd_informada = st.number_input(
                    "Odd no momento do alerta",
                    min_value=1.01,
                    max_value=100.0,
                    value=1.50,
                    step=0.01
                )

            with e2:
                stake_informada = st.number_input(
                    "Stake simulada (R$)",
                    min_value=0.50,
                    max_value=5.00,
                    value=1.00,
                    step=0.50
                )

            registrar_entrada = st.form_submit_button(
                "Registrar entrada simulada",
                use_container_width=True
            )

        if registrar_entrada:
            mascara = (
                df_validacao["id_alerta"].astype(str)
                == str(id_escolhido)
            )
            idx = df_validacao.index[mascara][0]
            df_validacao.at[idx, "mercado_simulado"] = (
                "Gol nos próximos 10 minutos"
            )
            df_validacao.at[idx, "odd_simulada"] = round(
                float(odd_informada), 2
            )
            df_validacao.at[idx, "stake_simulada"] = round(
                float(stake_informada), 2
            )
            df_validacao.at[idx, "resultado_financeiro"] = "ACOMPANHANDO"
            df_validacao.at[idx, "lucro_prejuizo"] = ""
            df_validacao, _ = atualizar_resultados_financeiros(
                df_validacao
            )
            salvar_validacoes(df_validacao)
            st.success("Entrada simulada registrada.")
            st.rerun()

        entradas = df_validacao[
            df_validacao["mercado_simulado"].astype(str).str.len() > 0
        ].copy()

        if not entradas.empty:
            lucro_total = pd.to_numeric(
                entradas["lucro_prejuizo"],
                errors="coerce"
            ).fillna(0).sum()
            saldo_simulado = 50.0 + float(lucro_total)
            green = int(
                (entradas["resultado_financeiro"].astype(str) == "GREEN").sum()
            )
            red = int(
                (entradas["resultado_financeiro"].astype(str) == "RED").sum()
            )

            f1, f2, f3, f4 = st.columns(4)
            f1.metric("Entradas", len(entradas))
            f2.metric("GREEN", green)
            f3.metric("RED", red)
            f4.metric(
                "Saldo simulado",
                f"R$ {saldo_simulado:.2f}".replace(".", ","),
                f"R$ {lucro_total:.2f}".replace(".", ",")
            )

            st.dataframe(
                entradas[[
                    "data_hora_alerta",
                    "jogo",
                    "minuto_alerta",
                    "placar_alerta",
                    "odd_simulada",
                    "stake_simulada",
                    "resultado_financeiro",
                    "lucro_prejuizo"
                ]].sort_values("data_hora_alerta", ascending=False),
                width="stretch",
                hide_index=True
            )

    st.divider()

    status_validacao = resumo_status_validacao(
        df_validacao
    )

    st.write(
        "### ⏱️ Status da validação real"
    )

    s1, s2, s3, s4 = st.columns(4)

    s1.metric(
        "Alertas reais",
        status_validacao["reais"]
    )

    s2.metric(
        "⏳ Aguardando 5 min",
        status_validacao["aguardando_5"]
    )

    s3.metric(
        "🕒 Aguardando 10 min",
        status_validacao["aguardando_10"]
    )

    s4.metric(
        "✅ Concluídos",
        status_validacao["concluidos"]
    )

    st.caption(
        "DEMO não entra neste quadro. "
        "Um alerta só conta como concluído quando as janelas de gol e escanteio "
        "até 10 minutos já foram resolvidas."
    )

    diagnostico = diagnostico_calibracao_alerta_alta(
        df_validacao
    )

    st.write(
        "### 🧠 Diagnóstico da calibração"
    )

    d1, d2, d3, d4 = st.columns(4)

    d1.metric(
        "Amostra concluída",
        diagnostico["amostra"]
    )

    d2.metric(
        "⚽ Gol destaque ≤10 min",
        f"{diagnostico['gol10_taxa']:.1f}%"
    )

    d3.metric(
        "🚩 Corner destaque ≤10 min",
        f"{diagnostico['corner10_taxa']:.1f}%"
    )

    d4.metric(
        "🎯 Gol ou corner ≤10 min",
        f"{diagnostico['util10_taxa']:.1f}%"
    )

    st.info(
        f"{diagnostico['icone']} **{diagnostico['nivel']}** — "
        f"{diagnostico['mensagem']}"
    )

    st.caption(
        "Este diagnóstico é descritivo e não muda a fórmula automaticamente."
    )

    cobertura = resumo_cobertura_monitoramento()

    st.write(
        "### 👀 Cobertura do monitoramento"
    )

    if persistencia_github_ativa():
        st.success(
            "☁️ Persistência do monitoramento no GitHub ATIVA"
        )

        if st.button(
            "🔄 Sincronizar monitoramento com GitHub agora",
            key="sincronizar_monitoramento_github"
        ):
            df_sync = ler_monitoramento_oportunidades()
            ok_sync = salvar_monitoramento_github(
                df_sync
            )

            if ok_sync:
                st.success(
                    "✅ monitoramento_oportunidades.csv sincronizado no GitHub."
                )
            else:
                st.error(
                    "❌ Não foi possível sincronizar o monitoramento com o GitHub."
                )
    else:
        st.info(
            "☁️ Persistência do monitoramento no GitHub INATIVA nesta execução. "
            "No localhost, os mesmos Secrets do GitHub também precisam existir "
            "em .streamlit/secrets.toml. No Streamlit Cloud, use os Secrets do app."
        )

    m1, m2, m3, m4 = st.columns(4)

    m1.metric(
        "Jogos monitorados",
        cobertura["jogos"]
    )

    m2.metric(
        "Chegaram a ALTA",
        cobertura["com_alta"]
    )

    m3.metric(
        "Nunca chegaram a ALTA",
        cobertura["sem_alta"]
    )

    m4.metric(
        "Taxa de chegada a ALTA",
        f"{cobertura['taxa_alta']:.1f}%"
    )

    f1, f2, f3, f4 = st.columns(4)

    f1.metric(
        "🟢 Em acompanhamento",
        cobertura["em_acompanhamento"]
    )

    f2.metric(
        "🏁 Finalizados",
        cobertura["finalizados"]
    )

    f3.metric(
        "⚪ Finalizados sem ALTA",
        cobertura["finalizados_sem_alta"]
    )

    f4.metric(
        "🔥 Finalizados com ALTA",
        cobertura["finalizados_com_alta"]
    )

    if cobertura["finalizados"] > 0:
        st.caption(
            "Entre os jogos já finalizados, "
            f"{cobertura['taxa_alta_finalizados']:.1f}% "
            "chegaram a ALTA em algum momento."
        )

    diagnostico_sem_alta = (
        diagnostico_finalizados_sem_alta()
    )

    if not diagnostico_sem_alta.empty:
        st.write(
            "### 📊 Diagnóstico dos finalizados sem ALTA"
        )

        total_sem_alta = len(
            diagnostico_sem_alta
        )

        quase_alta = int(
            (
                diagnostico_sem_alta["faixa"]
                == "QUASE ALTA"
            ).sum()
        )

        proximos = int(
            (
                diagnostico_sem_alta["faixa"]
                == "PRÓXIMO"
            ).sum()
        )

        longe = int(
            (
                diagnostico_sem_alta["faixa"]
                == "LONGE"
            ).sum()
        )

        s1, s2, s3, s4 = st.columns(4)

        s1.metric(
            "Finalizados sem ALTA",
            total_sem_alta
        )

        s2.metric(
            "🟠 Quase ALTA",
            quase_alta
        )

        s3.metric(
            "🟡 Próximos",
            proximos
        )

        s4.metric(
            "⚪ Longe",
            longe
        )

        st.caption(
            "Faixas experimentais: QUASE ALTA quando a soma do que faltou "
            "para diferença 25 + momento 60 é ≤ 5; PRÓXIMO quando é ≤ 15; "
            "acima disso, LONGE. Isso não altera os critérios atuais."
        )

        tabela_sem_alta = (
            diagnostico_sem_alta[
                [
                    "jogo",
                    "minuto_final_monitorado",
                    "nivel_maximo",
                    "pico_indice",
                    "pico_diferenca",
                    "pico_momento",
                    "faltou_diferenca",
                    "faltou_momento",
                    "faixa",
                ]
            ]
            .rename(
                columns={
                    "jogo": "Jogo",
                    "minuto_final_monitorado": "Último minuto",
                    "nivel_maximo": "Nível máximo",
                    "pico_indice": "Pico índice",
                    "pico_diferenca": "Pico diferença",
                    "pico_momento": "Pico momento",
                    "faltou_diferenca": "Faltou diferença",
                    "faltou_momento": "Faltou momento",
                    "faixa": "Faixa",
                }
            )
        )

        st.dataframe(
            tabela_sem_alta,
            use_container_width=True,
            hide_index=True
        )

        if total_sem_alta < 10:
            st.info(
                "🧪 Amostra ainda pequena. Use este quadro apenas para observação "
                "até acumular pelo menos 10 jogos finalizados sem ALTA."
            )
        else:
            taxa_quase = (
                quase_alta
                / total_sem_alta
                * 100
            )

            if taxa_quase >= 40:
                st.warning(
                    "⚠️ Muitos jogos estão terminando muito perto da ALTA. "
                    "Isso pode ser um sinal de corte rígido, mas ainda deve ser "
                    "comparado com a qualidade dos alertas ALTA reais antes de "
                    "qualquer recalibração."
                )
            else:
                st.success(
                    "✅ A maioria dos jogos sem ALTA terminou longe do corte atual. "
                    "Não há sinal forte, por este indicador isolado, de rigidez excessiva."
                )

    st.caption(
        f"{cobertura['snapshots']} snapshot(s) armazenado(s), "
        "no máximo um por jogo a cada bloco de 5 minutos. "
        "Isso não consome chamadas extras de API. "
        "Com essa base, passamos a medir também o denominador de jogos "
        "monitorados, necessário para avaliar futuramente se o corte de ALTA "
        "pode estar rígido demais."
    )

    df_monitor = ler_monitoramento_oportunidades()

    st.write(
        "### 🧾 Auditoria do coletor"
    )

    if df_monitor.empty:
        st.info(
            "Ainda não há snapshots disponíveis para auditoria."
        )
    else:
        auditoria = df_monitor.copy()

        auditoria["data_hora"] = pd.to_datetime(
            auditoria["data_hora"],
            errors="coerce"
        )

        for coluna in [
            "minuto",
            "indice_destaque",
            "diferenca",
            "momento_destaque",
            "posse_destaque",
            "vantagem_corners",
        ]:
            auditoria[coluna] = pd.to_numeric(
                auditoria[coluna],
                errors="coerce"
            )

        auditoria = auditoria.sort_values(
            "data_hora",
            ascending=False
        )

        total_snapshots = len(auditoria)

        ultimo_snapshot = auditoria.iloc[0]

        jogos_unicos = (
            auditoria["fixture_id"]
            .astype(str)
            .nunique()
        )

        minutos_validos = int(
            auditoria["minuto"]
            .notna()
            .sum()
        )

        a1, a2, a3, a4 = st.columns(4)

        a1.metric(
            "Snapshots totais",
            total_snapshots
        )

        a2.metric(
            "Jogos únicos",
            jogos_unicos
        )

        a3.metric(
            "Minutos válidos",
            minutos_validos
        )

        a4.metric(
            "Último snapshot",
            (
                ultimo_snapshot["data_hora"]
                .strftime("%H:%M:%S")
                if pd.notna(
                    ultimo_snapshot["data_hora"]
                )
                else "-"
            )
        )

        st.caption(
            "Este quadro mostra exatamente o que o coletor já armazenou. "
            "Ele não faz chamadas adicionais às APIs."
        )

        filtro_jogo = st.selectbox(
            "Filtrar auditoria por jogo",
            ["Todos"]
            + sorted(
                auditoria["jogo"]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            ),
            key="filtro_auditoria_coletor"
        )

        auditoria_filtrada = auditoria.copy()

        if filtro_jogo != "Todos":
            auditoria_filtrada = (
                auditoria_filtrada[
                    auditoria_filtrada["jogo"]
                    .astype(str)
                    .eq(filtro_jogo)
                ]
            )

        tabela_auditoria = (
            auditoria_filtrada[
                [
                    "data_hora",
                    "jogo",
                    "minuto",
                    "placar",
                    "placar_final",
                    "placar_final_origem",
                    "nivel",
                    "time_destaque",
                    "indice_destaque",
                    "diferenca",
                    "momento_destaque",
                    "posse_destaque",
                    "vantagem_corners",
                    "status_monitoramento",
                ]
            ]
            .rename(
                columns={
                    "data_hora": "Data/hora",
                    "jogo": "Jogo",
                    "minuto": "Minuto",
                    "placar": "Placar snapshot",
                    "placar_final": "Placar final",
                    "placar_final_origem": "Origem placar final",
                    "nivel": "Nível",
                    "time_destaque": "Destaque",
                    "indice_destaque": "Índice",
                    "diferenca": "Diferença",
                    "momento_destaque": "Momento",
                    "posse_destaque": "Posse",
                    "vantagem_corners": "Vantagem corners",
                    "status_monitoramento": "Status",
                }
            )
        )

        st.dataframe(
            tabela_auditoria,
            use_container_width=True,
            hide_index=True
        )

        finalizados_df = auditoria[
            auditoria["status_monitoramento"]
            .astype(str)
            .eq("FINALIZADO")
        ].copy()

        if not finalizados_df.empty:
            st.write(
                "#### 🛠️ Corrigir placar final"
            )

            opcoes_finalizados = (
                finalizados_df[
                    [
                        "fixture_id",
                        "jogo",
                    ]
                ]
                .drop_duplicates()
            )

            mapa_jogos = {
                f"{row['jogo']} • fixture {row['fixture_id']}":
                    row["fixture_id"]
                for _, row in opcoes_finalizados.iterrows()
            }

            jogo_correcao = st.selectbox(
                "Jogo finalizado",
                list(
                    mapa_jogos.keys()
                ),
                key="jogo_correcao_placar_final"
            )

            c1, c2 = st.columns(2)

            with c1:
                gols_casa_corrigir = st.number_input(
                    "Gols do time da casa",
                    min_value=0,
                    max_value=30,
                    value=0,
                    step=1,
                    key="gols_casa_corrigir"
                )

            with c2:
                gols_visitante_corrigir = st.number_input(
                    "Gols do visitante",
                    min_value=0,
                    max_value=30,
                    value=0,
                    step=1,
                    key="gols_visitante_corrigir"
                )

            if st.button(
                "💾 Salvar placar final corrigido",
                key="salvar_placar_final_corrigido"
            ):
                fixture_corrigir = (
                    mapa_jogos[
                        jogo_correcao
                    ]
                )

                sucesso_correcao = (
                    corrigir_placar_final_monitoramento(
                        fixture_corrigir,
                        gols_casa_corrigir,
                        gols_visitante_corrigir
                    )
                )

                if sucesso_correcao:
                    st.success(
                        "✅ Placar final corrigido e sincronizado."
                    )
                    st.rerun()
                else:
                    st.error(
                        "Não foi possível corrigir o placar."
                    )

            st.caption(
                "A correção manual altera apenas o placar final do jogo. "
                "Os placares históricos de cada snapshot permanecem preservados."
            )

        st.download_button(
            "⬇️ Baixar auditoria do coletor em CSV",
            data=auditoria_filtrada.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="auditoria_coletor.csv",
            mime="text/csv",
            use_container_width=False
        )

    if not df_monitor.empty:
        st.write(
            "### 📈 Evolução dos jogos monitorados"
        )

        jogos_disp = (
            df_monitor["jogo"]
            .dropna()
            .astype(str)
            .drop_duplicates()
            .tolist()
        )

        if jogos_disp:
            jogo_escolhido = st.selectbox(
                "Escolha um jogo para ver a evolução",
                jogos_disp,
                key="jogo_evolucao_monitoramento"
            )

            evolucao = df_monitor[
                df_monitor["jogo"].astype(str)
                == jogo_escolhido
            ].copy()

            evolucao["minuto"] = pd.to_numeric(
                evolucao["minuto"],
                errors="coerce"
            )

            for coluna in [
                "indice_destaque",
                "diferenca",
                "momento_destaque",
                "posse_destaque",
                "vantagem_corners",
            ]:
                evolucao[coluna] = pd.to_numeric(
                    evolucao[coluna],
                    errors="coerce"
                )

            evolucao = evolucao.sort_values(
                ["minuto", "data_hora"]
            )

            if not evolucao.empty:
                ultimo = evolucao.iloc[-1]

                e1, e2, e3, e4 = st.columns(4)

                e1.metric(
                    "Último índice",
                    f"{ultimo['indice_destaque']:.1f}%"
                    if pd.notna(ultimo["indice_destaque"])
                    else "-"
                )

                e2.metric(
                    "Última diferença",
                    f"{ultimo['diferenca']:.1f} pts"
                    if pd.notna(ultimo["diferenca"])
                    else "-"
                )

                e3.metric(
                    "Último momento",
                    f"{ultimo['momento_destaque']:.1f}%"
                    if pd.notna(ultimo["momento_destaque"])
                    else "-"
                )

                e4.metric(
                    "Nível atual",
                    str(ultimo.get("nivel", "-"))
                )

                grafico = (
                    evolucao[
                        [
                            "minuto",
                            "indice_destaque",
                            "momento_destaque",
                            "diferenca",
                        ]
                    ]
                    .dropna(subset=["minuto"])
                    .set_index("minuto")
                    .rename(
                        columns={
                            "indice_destaque": "Índice destaque",
                            "momento_destaque": "Momento recente",
                            "diferenca": "Diferença",
                        }
                    )
                )

                if not grafico.empty:
                    st.line_chart(
                        grafico,
                        use_container_width=True
                    )

                tabela_evolucao = evolucao[
                    [
                        "data_hora",
                        "minuto",
                        "placar",
                        "nivel",
                        "time_destaque",
                        "indice_destaque",
                        "diferenca",
                        "momento_destaque",
                        "posse_destaque",
                        "vantagem_corners",
                    ]
                ].copy()

                st.dataframe(
                    tabela_evolucao,
                    use_container_width=True,
                    hide_index=True
                )

                # Diagnóstico da trajetória de pressão do jogo.
                ordem_nivel = {
                    "BAIXA": 0,
                    "MODERADA": 1,
                    "ALTA": 2,
                }

                evolucao["nivel_ordem"] = (
                    evolucao["nivel"]
                    .astype(str)
                    .map(ordem_nivel)
                    .fillna(-1)
                )

                maior_ordem = int(
                    evolucao["nivel_ordem"].max()
                )

                nivel_maximo = {
                    0: "BAIXA",
                    1: "MODERADA",
                    2: "ALTA",
                }.get(
                    maior_ordem,
                    "-"
                )

                pico_diferenca = pd.to_numeric(
                    evolucao["diferenca"],
                    errors="coerce"
                ).max()

                pico_momento = pd.to_numeric(
                    evolucao["momento_destaque"],
                    errors="coerce"
                ).max()

                ultimo_diferenca = pd.to_numeric(
                    pd.Series(
                        [ultimo.get("diferenca")]
                    ),
                    errors="coerce"
                ).iloc[0]

                ultimo_momento = pd.to_numeric(
                    pd.Series(
                        [ultimo.get("momento_destaque")]
                    ),
                    errors="coerce"
                ).iloc[0]

                falta_diferenca = (
                    max(
                        0.0,
                        25.0 - float(ultimo_diferenca)
                    )
                    if pd.notna(ultimo_diferenca)
                    else None
                )

                falta_momento = (
                    max(
                        0.0,
                        60.0 - float(ultimo_momento)
                    )
                    if pd.notna(ultimo_momento)
                    else None
                )

                niveis_seq = (
                    evolucao["nivel"]
                    .astype(str)
                    .tolist()
                )

                transicoes = 0

                for i in range(
                    1,
                    len(niveis_seq)
                ):
                    if (
                        niveis_seq[i]
                        != niveis_seq[i - 1]
                    ):
                        transicoes += 1

                st.write(
                    "### 🚦 Trajetória da pressão"
                )

                t1, t2, t3, t4 = st.columns(4)

                t1.metric(
                    "Nível máximo alcançado",
                    nivel_maximo
                )

                t2.metric(
                    "Pico de diferença",
                    (
                        f"{pico_diferenca:.1f} pts"
                        if pd.notna(pico_diferenca)
                        else "-"
                    )
                )

                t3.metric(
                    "Pico de momento",
                    (
                        f"{pico_momento:.1f}%"
                        if pd.notna(pico_momento)
                        else "-"
                    )
                )

                t4.metric(
                    "Mudanças de nível",
                    transicoes
                )

                nivel_atual = str(
                    ultimo.get("nivel", "-")
                )

                if nivel_atual == "ALTA":
                    st.success(
                        "🔥 O jogo atingiu os critérios atuais de ALTA."
                    )
                elif (
                    falta_diferenca is not None
                    and falta_momento is not None
                ):
                    st.info(
                        "📍 Distância para ALTA no último snapshot: "
                        f"faltam {falta_diferenca:.1f} ponto(s) de diferença "
                        f"e {falta_momento:.1f} ponto(s) de momento. "
                        "Critério atual: diferença ≥ 25 e momento ≥ 60."
                    )

                # Marca visualmente onde ocorreram mudanças de nível.
                evolucao_transicoes = evolucao[
                    [
                        "minuto",
                        "nivel",
                        "time_destaque",
                        "indice_destaque",
                        "diferenca",
                        "momento_destaque",
                    ]
                ].copy()

                evolucao_transicoes[
                    "mudou_nivel"
                ] = (
                    evolucao_transicoes["nivel"]
                    .astype(str)
                    .ne(
                        evolucao_transicoes["nivel"]
                        .astype(str)
                        .shift()
                    )
                )

                mudancas = evolucao_transicoes[
                    evolucao_transicoes[
                        "mudou_nivel"
                    ]
                ].copy()

                if not mudancas.empty:
                    st.write(
                        "#### 🧭 Pontos de mudança de nível"
                    )

                    st.dataframe(
                        mudancas.drop(
                            columns=["mudou_nivel"]
                        ),
                        use_container_width=True,
                        hide_index=True
                    )

                st.caption(
                    "Essa série usa apenas os snapshots já coletados pelo monitor. "
                    "Não faz novas chamadas de API e não altera os critérios de pressão."
                )

    fila_validacao = tabela_validacoes_em_andamento(
        df_validacao
    )

    if not fila_validacao.empty:
        st.write(
            "### 📋 Alertas em acompanhamento"
        )
        st.caption(
            "Mostra somente alertas REAIS que ainda estão aguardando "
            "o fechamento das janelas de 5 ou 10 minutos."
        )
        st.dataframe(
            fila_validacao,
            width="stretch",
            hide_index=True
        )

    if not df_validacao.empty:
        painel_desempenho_real(
            df_validacao
        )

        st.divider()

    if df_validacao.empty:

        st.info(
            "Ainda não há alertas ALTA em acompanhamento. "
            "Quando uma partida ao vivo entrar em ALTA, "
            "o sistema criará uma avaliação automaticamente."
        )

    else:

        reais = df_validacao[
            df_validacao["status"].astype(str)
            != "DEMO"
        ].copy()

        demos = df_validacao[
            df_validacao["status"].astype(str)
            == "DEMO"
        ].copy()

        resumo_janelas = resumo_janelas_validacao(
            reais
        )

        st.write(
            "### 🎯 Eficiência do alerta ALTA"
        )

        st.caption(
            "Resumo dos alertas reais já validados. "
            "Cada taxa usa apenas registros com resultado SIM/NÃO naquela janela."
        )

        e1, e2, e3, e4, e5 = st.columns(5)

        e1.metric(
            "Alertas concluídos",
            resumo_janelas["concluidos"]
        )

        e2.metric(
            "⚽ Gol destaque ≤5 min",
            f"{resumo_janelas['gol5']} / {resumo_janelas['gol5_base']}",
            f"{resumo_janelas['gol5_taxa']:.1f}%"
        )

        e3.metric(
            "⚽ Gol destaque ≤10 min",
            f"{resumo_janelas['gol10']} / {resumo_janelas['gol10_base']}",
            f"{resumo_janelas['gol10_taxa']:.1f}%"
        )

        e4.metric(
            "🚩 Corner destaque ≤5 min",
            f"{resumo_janelas['corner5']} / {resumo_janelas['corner5_base']}",
            f"{resumo_janelas['corner5_taxa']:.1f}%"
        )

        e5.metric(
            "🚩 Corner destaque ≤10 min",
            f"{resumo_janelas['corner10']} / {resumo_janelas['corner10_base']}",
            f"{resumo_janelas['corner10_taxa']:.1f}%"
        )

        st.divider()

        resumo_reais = resumo_resultados_validacao(
            reais
        )

        st.write(
            "### 📊 Resumo real"
        )

        if resumo_reais["total"] == 0:

            st.info(
                "Ainda não existem alertas reais concluídos. "
                "Os registros DEMO ficam separados das estatísticas."
            )

        else:

            r1, r2, r3, r4, r5 = st.columns(5)

            r1.metric(
                "Alertas reais",
                resumo_reais["total"]
            )

            r2.metric(
                "🟢 Gol destaque",
                resumo_reais["gol_destaque"]
            )

            r3.metric(
                "🔴 Gol adversário",
                resumo_reais["gol_adversario"]
            )

            r4.metric(
                "⚪ Sem gol",
                resumo_reais["sem_gol"]
            )

            r5.metric(
                "⏳ Pendentes",
                resumo_reais["pendentes"]
            )

            t1, t2, t3 = st.columns(3)

            t1.metric(
                "Taxa gol destaque",
                f"{resumo_reais['taxa_destaque']:.1f}%"
            )

            t2.metric(
                "Taxa gol adversário",
                f"{resumo_reais['taxa_adversario']:.1f}%"
            )

            t3.metric(
                "Taxa sem gol",
                f"{resumo_reais['taxa_sem_gol']:.1f}%"
            )

            st.caption(
                "As taxas usam apenas alertas concluídos; "
                "os que ainda estão em acompanhamento ficam fora do denominador."
            )

            st.write(
                "### 🚩 Escanteios após PRESSÃO ALTA"
            )

            base_corner5 = reais[
                reais["escanteio_time_destaque_5_min"]
                .astype(str)
                .isin(["SIM", "NÃO"])
            ]

            base_corner10 = reais[
                reais["escanteio_time_destaque_10_min"]
                .astype(str)
                .isin(["SIM", "NÃO"])
            ]

            corners5 = int(
                (
                    reais["escanteio_time_destaque_5_min"]
                    .astype(str)
                    == "SIM"
                ).sum()
            )

            corners10 = int(
                (
                    reais["escanteio_time_destaque_10_min"]
                    .astype(str)
                    == "SIM"
                ).sum()
            )

            taxa_corner5 = (
                (
                    base_corner5[
                        "escanteio_time_destaque_5_min"
                    ].astype(str)
                    == "SIM"
                ).mean() * 100
                if len(base_corner5) > 0
                else 0
            )

            taxa_corner10 = (
                (
                    base_corner10[
                        "escanteio_time_destaque_10_min"
                    ].astype(str)
                    == "SIM"
                ).mean() * 100
                if len(base_corner10) > 0
                else 0
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Corner destaque ≤5 min",
                corners5
            )
            c2.metric(
                "Taxa corner ≤5 min",
                f"{taxa_corner5:.1f}%"
            )
            c3.metric(
                "Corner destaque ≤10 min",
                corners10
            )
            c4.metric(
                "Taxa corner ≤10 min",
                f"{taxa_corner10:.1f}%"
            )

            faixas = tabela_faixas_desempenho(
                reais
            )

            if not faixas.empty:

                st.write(
                    "### 🧠 Desempenho por faixa"
                )

                st.caption(
                    "Ajuda a descobrir quais níveis de índice e momento recente "
                    "têm melhor taxa de gol do time em destaque."
                )

                st.dataframe(
                    faixas,
                    width="stretch",
                    hide_index=True
                )

            qualidade_hist = resumo_qualidade_historica(
                reais
            )

            if not qualidade_hist.empty:

                st.write(
                    "### 💎 Eficiência por qualidade do alerta"
                )

                st.caption(
                    "Quando houver amostra real suficiente, esta tabela permitirá "
                    "comparar quais faixas de qualidade têm melhor desempenho."
                )

                st.dataframe(
                    qualidade_hist,
                    width="stretch",
                    hide_index=True
                )

        st.write(
            "### 📋 Registros"
        )

        tabela = df_validacao.copy()

        tabela[
            "resultado_resumido"
        ] = tabela.apply(
            classificar_resultado_validacao,
            axis=1
        )

        colunas_prioridade = [
            "data_hora_alerta",
            "jogo",
            "minuto_alerta",
            "placar_alerta",
            "time_destaque",
            "indice_alerta",
            "momento_10_min",
            "qualidade_score",
            "qualidade_nivel",
            "resultado_resumido",
            "time_gol",
            "minuto_gol",
            "minutos_apos_alerta",
            "gol_time_destaque_5_min",
            "gol_time_destaque_10_min",
            "escanteio_time_destaque_5_min",
            "escanteio_time_destaque_10_min",
            "primeiro_escanteio_time",
            "primeiro_escanteio_minuto",
            "minutos_ate_escanteio",
            "status"
        ]

        colunas_existentes = [
            c
            for c in colunas_prioridade
            if c in tabela.columns
        ]

        st.dataframe(
            tabela[
                colunas_existentes
            ].sort_values(
                "data_hora_alerta",
                ascending=False
            ),
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "⬇️ Baixar validação em CSV",
            data=df_validacao.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="validacao_alertas.csv",
            mime="text/csv"
        )

        if not demos.empty:
            st.caption(
                f"🧪 {len(demos)} registro(s) DEMO presente(s). "
                "Eles não entram nas métricas reais."
            )

    st.divider()

    st.write(
        "### 🧪 Teste do validador"
    )

    st.caption(
        "Use os DEMOs apenas para verificar o painel. "
        "Eles não entram nas taxas reais."
    )

    d1, d2, d3 = st.columns(3)

    with d1:
        if st.button(
            "DEMO: gol do destaque",
            key="criar_demo_validacao"
        ):
            criado = criar_demo_validacao()

            if criado:
                st.success(
                    "✅ DEMO criado: Time A marcou 4 min após o alerta."
                )
                st.rerun()
            else:
                st.info(
                    "Esse DEMO já existe."
                )

    with d2:
        if st.button(
            "DEMO: gol do adversário",
            key="criar_demo_adversario"
        ):
            criado = criar_demo_gol_adversario()

            if criado:
                st.success(
                    "✅ DEMO criado: adversário marcou 3 min após o alerta."
                )
                st.rerun()
            else:
                st.info(
                    "Esse DEMO já existe."
                )

    with d3:
        if st.button(
            "Remover testes DEMO",
            key="remover_demo_validacao"
        ):
            limpar_demo_validacao()
            st.success(
                "✅ DEMOs removidos."
            )
            st.rerun()

    st.divider()
    st.write("## 🧬 Laboratório do DNA da Pressão")
    st.caption(
        "Leitura experimental da API-Football. Mostra como cada padrão foi "
        "classificado e por que o sistema tomou essa decisão."
    )

    df_dna = baixar_csv_github_caminho(
        "data/monitoramento_apifootball.csv"
    )
    df_validacao_af = baixar_csv_github_caminho(
        "data/validacao_apifootball.csv"
    )

    if df_dna is None or df_dna.empty:
        st.info(
            "Ainda não existem snapshots da API-Football disponíveis. "
            "O laboratório será preenchido automaticamente."
        )
    else:
        colunas_dna = [
            "data_hora", "fixture_id", "liga", "pais", "jogo", "minuto",
            "placar", "qualidade_coleta", "nivel_pressao", "time_destaque",
            "indice_destaque", "diferenca", "dna_pressao", "dna_score",
            "dna_motivos", "acoes_recentes_destaque", "situacao_placar",
            "elegivel_telegram", "motivo_bloqueio", "quota_restante",
            "novos_chutes_gol", "novos_escanteios", "novas_finalizacoes",
            "elegivel_v2_sombra", "motivo_v2_sombra",
            "elegivel_v3_sombra", "motivo_v3_sombra",
            "rastreamento_id", "rastreamento_origem_minuto",
            "rastreamento_etapa",
            "curva_pressao", "variacao_indice",
            "confirmacao_telegram_enviada",
        ]
        for coluna in colunas_dna:
            if coluna not in df_dna.columns:
                df_dna[coluna] = ""

        df_dna["minuto_num"] = pd.to_numeric(
            df_dna["minuto"], errors="coerce"
        )
        df_dna["data_ordem"] = pd.to_datetime(
            df_dna["data_hora"], errors="coerce"
        )

        jogos_unicos = df_dna["fixture_id"].astype(str).nunique()
        perigosos = df_dna["dna_pressao"].astype(str).isin(
            ["PERIGOSA", "DESESPERADA"]
        ).sum()
        estereis = df_dna["dna_pressao"].astype(str).eq("ESTÉRIL").sum()
        altas = df_dna["nivel_pressao"].astype(str).eq("ALTA").sum()
        elegiveis = df_dna["elegivel_telegram"].astype(str).eq("SIM").sum()
        elegiveis_v2 = df_dna["elegivel_v2_sombra"].astype(str).eq("SIM").sum()
        elegiveis_v3 = df_dna["elegivel_v3_sombra"].astype(str).eq("SIM").sum()

        m1, m2, m3, m4, m5, m6 = st.columns(6)
        m1.metric("Jogos observados", jogos_unicos)
        m2.metric("Snapshots", len(df_dna))
        m3.metric("DNA perigoso", int(perigosos))
        m4.metric("Elegíveis Telegram", int(elegiveis))
        m5.metric("V2 sombra", int(elegiveis_v2))
        m6.metric("V3 Premium", int(elegiveis_v3))

        st.caption(
            f"Pressões ALTA registradas para estudo: {int(altas)}. "
            "Somente as aprovadas pelo Escudo de Qualidade são notificadas."
        )

        if estereis:
            st.info(
                f"🧊 {int(estereis)} snapshot(s) de pressão ESTÉRIL foram "
                "identificados e permanecem registrados para comparação."
            )

        opcoes_dna = ["TODOS"] + sorted(
            valor for valor in df_dna["dna_pressao"].dropna().astype(str).unique()
            if valor and valor.lower() not in {"nan", "none"}
        )
        filtro_dna = st.selectbox(
            "Filtrar pelo DNA",
            opcoes_dna,
            key="filtro_laboratorio_dna",
        )
        tabela_dna = df_dna.copy()
        if filtro_dna != "TODOS":
            tabela_dna = tabela_dna[
                tabela_dna["dna_pressao"].astype(str).eq(filtro_dna)
            ]

        exibir_dna = [
            "data_hora", "jogo", "minuto", "placar", "liga",
            "nivel_pressao", "time_destaque", "indice_destaque",
            "dna_pressao", "dna_score", "dna_motivos",
            "situacao_placar", "qualidade_coleta", "elegivel_telegram",
            "motivo_bloqueio", "novos_chutes_gol", "novos_escanteios",
            "novas_finalizacoes", "elegivel_v2_sombra", "motivo_v2_sombra",
            "elegivel_v3_sombra", "motivo_v3_sombra",
        ]
        tabela_dna = tabela_dna.sort_values(
            ["data_ordem", "minuto_num"], ascending=False
        )
        st.dataframe(
            tabela_dna[exibir_dna],
            width="stretch",
            hide_index=True,
        )
        st.download_button(
            "⬇️ Baixar laboratório DNA em CSV",
            data=df_dna[colunas_dna].to_csv(index=False).encode("utf-8-sig"),
            file_name="laboratorio_dna_pressao.csv",
            mime="text/csv",
        )

        st.divider()
        st.write("### 🏆 Ranking de Confiabilidade das Ligas")
        st.caption(
            "Mede a confiabilidade técnica da coleta — não representa lucro "
            "nem probabilidade de aposta vencedora. O resultado combina "
            "qualidade dos dados, formação de janelas válidas e amostra."
        )

        ranking_ligas = []
        base_ligas = df_dna.copy()
        base_ligas["liga_limpa"] = base_ligas["liga"].fillna("").astype(str).str.strip()
        base_ligas = base_ligas[
            ~base_ligas["liga_limpa"].str.lower().isin(["", "nan", "none"])
        ]

        for liga_nome, grupo in base_ligas.groupby("liga_limpa"):
            snapshots_liga = len(grupo)
            jogos_liga = grupo["fixture_id"].astype(str).nunique()
            taxa_alta_dados = (
                grupo["qualidade_coleta"].astype(str).str.upper().eq("ALTA").mean() * 100
            )
            dna_normalizado = grupo["dna_pressao"].fillna("").astype(str).str.upper()
            janela_valida = ~dna_normalizado.isin(
                ["", "NAN", "NONE", "EM_FORMAÇÃO"]
            )
            taxa_janela = janela_valida.mean() * 100
            fator_amostra = min(1.0, snapshots_liga / 20)
            score_confiabilidade = round(
                taxa_alta_dados * 0.55
                + taxa_janela * 0.25
                + fator_amostra * 100 * 0.20,
                1,
            )

            if snapshots_liga < 5:
                classificacao = "AMOSTRA INSUFICIENTE"
            elif score_confiabilidade >= 75 and snapshots_liga >= 10:
                classificacao = "CONFIÁVEL"
            elif score_confiabilidade >= 55:
                classificacao = "PROMISSORA"
            else:
                classificacao = "COBERTURA FRACA"

            ranking_ligas.append({
                "Liga": liga_nome,
                "Jogos": jogos_liga,
                "Snapshots": snapshots_liga,
                "Dados ALTA (%)": round(taxa_alta_dados, 1),
                "Janelas válidas (%)": round(taxa_janela, 1),
                "Score técnico": score_confiabilidade,
                "Classificação": classificacao,
            })

        if ranking_ligas:
            df_ranking_ligas = pd.DataFrame(ranking_ligas).sort_values(
                ["Score técnico", "Snapshots"], ascending=False
            )
            confiaveis = df_ranking_ligas[
                df_ranking_ligas["Classificação"].eq("CONFIÁVEL")
            ]
            if confiaveis.empty:
                st.warning(
                    "Ainda não há liga com amostra suficiente para ser "
                    "classificada como CONFIÁVEL. Isso é esperado nesta fase."
                )
            else:
                st.success(
                    f"{len(confiaveis)} liga(s) atingiram confiabilidade "
                    "técnica mínima de coleta."
                )
            st.dataframe(
                df_ranking_ligas,
                width="stretch",
                hide_index=True,
            )
            st.download_button(
                "⬇️ Baixar ranking das ligas",
                data=df_ranking_ligas.to_csv(index=False).encode("utf-8-sig"),
                file_name="ranking_confiabilidade_ligas.csv",
                mime="text/csv",
            )
        else:
            st.info("Ainda não há ligas suficientes para formar o ranking.")

        st.divider()
        st.write("## 🔎 Painel de Auditoria dos Sinais")
        st.caption(
            "Explica cada decisão do Escudo e compara o que aconteceu depois "
            "com sinais enviados, bloqueados e quase sinais do Modo Sombra. "
            "A auditoria usa somente os snapshots já coletados, não consome "
            "novas requisições e o Modo Sombra nunca envia alertas."
        )

        df_auditoria = construir_auditoria_sinais(
            df_dna, df_validacao_af
        )
        if df_auditoria.empty:
            st.info(
                "Ainda não existem pressões ALTA ou quase sinais suficientes "
                "para iniciar a auditoria. O painel será preenchido automaticamente."
            )
        else:
            enviados_auditoria = df_auditoria["decisao"].eq("✅ ENVIADO").sum()
            bloqueados_auditoria = df_auditoria["decisao"].eq("🛡️ BLOQUEADO").sum()
            sombras_auditoria = df_auditoria["decisao"].eq("👻 MODO SOMBRA").sum()
            concluidos_10 = ~df_auditoria["resultado_10_min"].eq("⏳ SEM JANELA")
            gols_10 = df_auditoria["resultado_10_min"].eq("🟢 GOL")

            a1, a2, a3, a4, a5 = st.columns(5)
            a1.metric("Casos auditados", len(df_auditoria))
            a2.metric("Enviados", int(enviados_auditoria))
            a3.metric("Bloqueados", int(bloqueados_auditoria))
            a4.metric("Modo Sombra", int(sombras_auditoria))
            a5.metric("Gols em 10 min", int(gols_10.sum()))

            resumo_auditoria = []
            for decisao_nome, grupo in df_auditoria.groupby("decisao"):
                validos_5 = ~grupo["resultado_5_min"].eq("⏳ SEM JANELA")
                validos_10 = ~grupo["resultado_10_min"].eq("⏳ SEM JANELA")
                gols_grupo_5 = grupo["resultado_5_min"].eq("🟢 GOL").sum()
                gols_grupo_10 = grupo["resultado_10_min"].eq("🟢 GOL").sum()
                resumo_auditoria.append({
                    "Decisão": decisao_nome,
                    "Sinais": len(grupo),
                    "Janelas 5 min": int(validos_5.sum()),
                    "Gol em 5 min (%)": round(
                        gols_grupo_5 / validos_5.sum() * 100, 1
                    ) if validos_5.any() else None,
                    "Janelas 10 min": int(validos_10.sum()),
                    "Gol em 10 min (%)": round(
                        gols_grupo_10 / validos_10.sum() * 100, 1
                    ) if validos_10.any() else None,
                })

            st.write("### ⚖️ Enviados x bloqueados x Modo Sombra")
            st.dataframe(
                pd.DataFrame(resumo_auditoria),
                width="stretch",
                hide_index=True,
            )

            st.write("### 🩺 Integridade da nova coleta V2/V3")
            st.caption(
                "Acompanha somente os alertas reais gravados com as decisões "
                "do V2 e do V3. A meta inicial é concluir 30 janelas de 10 minutos."
            )
            enviados_reais = df_auditoria[
                df_auditoria["decisao"].eq("✅ ENVIADO")
                & df_auditoria["origem_registro"].eq("TELEGRAM")
            ].copy()
            status_v2_integridade = (
                enviados_reais["elegivel_v2_sombra"].fillna("")
                .astype(str).str.strip().str.upper()
            )
            status_v3_integridade = (
                enviados_reais["elegivel_v3_sombra"].fillna("")
                .astype(str).str.strip().str.upper()
            )
            versao_integridade = (
                enviados_reais["versao_experimento"].fillna("")
                .astype(str).str.strip()
            )
            status_validos = {"SIM", "NÃO", "NAO"}
            completos_v2_v3 = (
                status_v2_integridade.isin(status_validos)
                & status_v3_integridade.isin(status_validos)
                & versao_integridade.ne("")
            )
            nova_coleta = enviados_reais[completos_v2_v3].copy()
            nova_coleta_concluida = nova_coleta[
                ~nova_coleta["resultado_10_min"].eq("⏳ SEM JANELA")
            ]
            total_nova_coleta = len(nova_coleta)
            total_concluido_nova_coleta = len(nova_coleta_concluida)
            faltam_nova_coleta = max(0, 30 - total_concluido_nova_coleta)

            i1, i2, i3, i4 = st.columns(4)
            i1.metric("Alertas completos V2/V3", total_nova_coleta)
            i2.metric("Janelas de 10 min concluídas", total_concluido_nova_coleta)
            i3.metric("Faltam para analisar", faltam_nova_coleta)
            i4.metric("Meta inicial", 30)
            st.progress(min(1.0, total_concluido_nova_coleta / 30))

            if total_nova_coleta:
                versoes_ativas = (
                    nova_coleta[
                        ["versao_experimento", "versao_filtro_v1",
                         "versao_filtro_v2", "versao_filtro_v3",
                         "versao_filtro_v4"]
                    ]
                    .fillna("")
                    .drop_duplicates()
                    .rename(columns={
                        "versao_experimento": "Experimento",
                        "versao_filtro_v1": "Versão V1",
                        "versao_filtro_v2": "Versão V2",
                        "versao_filtro_v3": "Versão V3",
                        "versao_filtro_v4": "Versão V4",
                    })
                )
                st.write("**Versões presentes na nova amostra**")
                st.dataframe(versoes_ativas, width="stretch", hide_index=True)
                primeira_coleta = pd.to_datetime(
                    nova_coleta["data_hora"], errors="coerce"
                ).min()
                datas_enviados = pd.to_datetime(
                    enviados_reais["data_hora"], errors="coerce"
                )
                faltantes_depois_correcao = enviados_reais[
                    datas_enviados.ge(primeira_coleta) & ~completos_v2_v3
                ]
                if faltantes_depois_correcao.empty:
                    st.success(
                        "Coleta íntegra: os novos alertas estão guardando "
                        "corretamente as decisões do V2 e do V3."
                    )
                else:
                    st.error(
                        f"Atenção: {len(faltantes_depois_correcao)} alerta(s) "
                        "novo(s) ficaram sem decisão completa do V2/V3."
                    )
            else:
                st.info(
                    "Aguardando o primeiro novo alerta após a correção. "
                    "Os registros históricos vazios não são contados como erro."
                )

            st.write("### 🎯 V4 silencioso: próxima equipe a marcar")
            st.caption(
                "Acompanha cada novo alerta até o primeiro gol posterior ou "
                "até o encerramento da partida. O V4 é apenas uma simulação "
                "e não envia apostas."
            )
            base_v4 = df_auditoria[
                df_auditoria["decisao"].eq("✅ ENVIADO")
                & df_auditoria["versao_filtro_v4"].fillna("").astype(str)
                .str.strip().ne("")
            ].copy()
            if base_v4.empty:
                st.info(
                    "O V4 aguarda o primeiro novo alerta. Esta seção será "
                    "preenchida automaticamente."
                )
            else:
                status_v4 = (
                    base_v4["status_proximo_gol"].fillna("").astype(str)
                    .str.strip().str.upper()
                )
                resultado_v4 = (
                    base_v4["resultado_proximo_gol_v4"].fillna("").astype(str)
                    .str.strip().str.upper()
                )
                concluidos_v4 = status_v4.isin(
                    ["CONCLUÍDO_GOL", "CONCLUIDO_GOL",
                     "CONCLUÍDO_SEM_GOL", "CONCLUIDO_SEM_GOL"]
                )
                acertos_v4 = resultado_v4.eq("ACERTO") & concluidos_v4
                sem_gol_v4 = (
                    base_v4["time_proximo_gol"].fillna("").astype(str)
                    .str.strip().str.upper().eq("NENHUM_GOL")
                    & concluidos_v4
                )
                total_concluido_v4 = int(concluidos_v4.sum())
                total_acertos_v4 = int(acertos_v4.sum())
                taxa_v4 = (
                    round(total_acertos_v4 / total_concluido_v4 * 100, 1)
                    if total_concluido_v4 else None
                )
                q1, q2, q3, q4, q5 = st.columns(5)
                q1.metric("Sinais V4", len(base_v4))
                q2.metric("Aguardando desfecho", int((~concluidos_v4).sum()))
                q3.metric("Concluídos", total_concluido_v4)
                q4.metric("Acertos do V4", total_acertos_v4)
                q5.metric(
                    "Taxa de acerto",
                    f"{taxa_v4:.1f}%" if taxa_v4 is not None else "—",
                )
                st.caption(
                    f"Partidas concluídas sem outro gol: {int(sem_gol_v4.sum())}. "
                    "As odds são registradas automaticamente quando o mercado "
                    "correspondente está aberto no instante do alerta."
                )
                tabela_v4 = base_v4[[
                    "data_hora", "jogo", "minuto", "time_destaque",
                    "previsao_v4_proximo_gol", "motivo_v4_proximo_gol",
                    "status_proximo_gol", "time_proximo_gol",
                    "minuto_proximo_gol", "resultado_proximo_gol_v4",
                    "odd_time_destaque", "odd_nenhum_gol",
                ]].copy()
                tabela_v4 = tabela_v4.rename(columns={
                    "data_hora": "Data/hora",
                    "jogo": "Jogo",
                    "minuto": "Minuto do alerta",
                    "time_destaque": "Time destacado",
                    "previsao_v4_proximo_gol": "Previsão V4",
                    "motivo_v4_proximo_gol": "Motivo",
                    "status_proximo_gol": "Status",
                    "time_proximo_gol": "Próximo gol",
                    "minuto_proximo_gol": "Minuto do gol",
                    "resultado_proximo_gol_v4": "Resultado V4",
                    "odd_time_destaque": "Odd time",
                    "odd_nenhum_gol": "Odd sem gol",
                })
                st.dataframe(
                    tabela_v4.sort_values("Data/hora", ascending=False),
                    width="stretch",
                    hide_index=True,
                )

            st.write("### 🔎 Auditoria das odds do V4")
            st.caption(
                "Confere a captura automática no instante do alerta e calcula "
                "o retorno real simulado com entrada unitária. Mercados "
                "suspensos ou indisponíveis permanecem sem odd e não entram "
                "no resultado financeiro. Esta seção reúne a V4 geral e não "
                "deve ser usada para avaliar isoladamente a V4.1."
            )
            if base_v4.empty:
                st.info(
                    "A auditoria aguarda o primeiro alerta da versão V4 com odds."
                )
            else:
                auditoria_odds_v4 = base_v4.copy()
                auditoria_odds_v4["odd_time_num"] = pd.to_numeric(
                    auditoria_odds_v4["odd_time_destaque"], errors="coerce"
                )
                auditoria_odds_v4["odd_adversario_num"] = pd.to_numeric(
                    auditoria_odds_v4["odd_adversario"], errors="coerce"
                )
                auditoria_odds_v4["odd_sem_gol_num"] = pd.to_numeric(
                    auditoria_odds_v4["odd_nenhum_gol"], errors="coerce"
                )
                previsao_odds_v4 = (
                    auditoria_odds_v4["previsao_v4_proximo_gol"]
                    .fillna("").astype(str).str.strip().str.upper()
                )
                auditoria_odds_v4["odd_previsao"] = (
                    auditoria_odds_v4["odd_time_num"].where(
                        previsao_odds_v4.eq("TIME_DESTAQUE"),
                        auditoria_odds_v4["odd_sem_gol_num"],
                    )
                )
                tem_odd_time = auditoria_odds_v4["odd_time_num"].gt(1)
                tem_odd_adversario = auditoria_odds_v4[
                    "odd_adversario_num"
                ].gt(1)
                tem_odd_sem_gol = auditoria_odds_v4["odd_sem_gol_num"].gt(1)
                tem_alguma_odd = (
                    tem_odd_time | tem_odd_adversario | tem_odd_sem_gol
                )
                mercado_completo = (
                    tem_odd_time & tem_odd_adversario & tem_odd_sem_gol
                )
                tem_odd_previsao = auditoria_odds_v4["odd_previsao"].gt(1)

                status_auditoria_v4 = (
                    auditoria_odds_v4["status_proximo_gol"]
                    .fillna("").astype(str).str.strip().str.upper()
                )
                resultado_auditoria_v4 = (
                    auditoria_odds_v4["resultado_proximo_gol_v4"]
                    .fillna("").astype(str).str.strip().str.upper()
                )
                concluido_auditoria_v4 = status_auditoria_v4.isin(
                    ["CONCLUÍDO_GOL", "CONCLUIDO_GOL",
                     "CONCLUÍDO_SEM_GOL", "CONCLUIDO_SEM_GOL"]
                )
                valido_financeiro_v4 = concluido_auditoria_v4 & tem_odd_previsao
                auditoria_odds_v4["retorno_unidade"] = None
                acerto_com_odd = valido_financeiro_v4 & resultado_auditoria_v4.eq(
                    "ACERTO"
                )
                erro_com_odd = valido_financeiro_v4 & resultado_auditoria_v4.eq(
                    "ERRO"
                )
                auditoria_odds_v4.loc[
                    acerto_com_odd, "retorno_unidade"
                ] = auditoria_odds_v4.loc[
                    acerto_com_odd, "odd_previsao"
                ] - 1
                auditoria_odds_v4.loc[
                    erro_com_odd, "retorno_unidade"
                ] = -1.0

                total_alertas_odds = len(auditoria_odds_v4)
                odds_validas = int(tem_alguma_odd.sum())
                mercados_completos = int(mercado_completo.sum())
                sem_odds = total_alertas_odds - odds_validas
                taxa_captura_odds = (
                    odds_validas / total_alertas_odds * 100
                    if total_alertas_odds else 0
                )
                retorno_series = pd.to_numeric(
                    auditoria_odds_v4.loc[
                        valido_financeiro_v4, "retorno_unidade"
                    ],
                    errors="coerce",
                ).dropna()
                lucro_unidades = float(retorno_series.sum()) if not retorno_series.empty else 0
                roi_odds = (
                    lucro_unidades / len(retorno_series) * 100
                    if len(retorno_series) else None
                )

                ao1, ao2, ao3, ao4, ao5 = st.columns(5)
                ao1.metric("Alertas verificados", total_alertas_odds)
                ao2.metric("Com alguma odd", odds_validas)
                ao3.metric("Mercado completo (3 odds)", mercados_completos)
                ao4.metric("Sem odd aberta", sem_odds)
                ao5.metric("Taxa de captura", f"{taxa_captura_odds:.1f}%")

                fo1, fo2, fo3 = st.columns(3)
                fo1.metric("Resultados com odd", len(retorno_series))
                fo2.metric("Lucro simulado", f"{lucro_unidades:+.2f} un.")
                fo3.metric(
                    "ROI com odds reais",
                    f"{roi_odds:+.1f}%" if roi_odds is not None else "—",
                )

                completos_odds_v4 = auditoria_odds_v4[mercado_completo].copy()
                if not completos_odds_v4.empty:
                    completos_odds_v4["prob_time_bruta"] = (
                        100 / completos_odds_v4["odd_time_num"]
                    )
                    completos_odds_v4["prob_adversario_bruta"] = (
                        100 / completos_odds_v4["odd_adversario_num"]
                    )
                    completos_odds_v4["prob_sem_gol_bruta"] = (
                        100 / completos_odds_v4["odd_sem_gol_num"]
                    )
                    completos_odds_v4["soma_probabilidades"] = (
                        completos_odds_v4["prob_time_bruta"]
                        + completos_odds_v4["prob_adversario_bruta"]
                        + completos_odds_v4["prob_sem_gol_bruta"]
                    )
                    completos_odds_v4["margem_casa"] = (
                        completos_odds_v4["soma_probabilidades"] - 100
                    )
                    completos_odds_v4["prob_justa_time"] = (
                        completos_odds_v4["prob_time_bruta"]
                        / completos_odds_v4["soma_probabilidades"] * 100
                    )
                    completos_odds_v4["prob_justa_adversario"] = (
                        completos_odds_v4["prob_adversario_bruta"]
                        / completos_odds_v4["soma_probabilidades"] * 100
                    )
                    completos_odds_v4["prob_justa_sem_gol"] = (
                        completos_odds_v4["prob_sem_gol_bruta"]
                        / completos_odds_v4["soma_probabilidades"] * 100
                    )
                    margem_media_v4 = completos_odds_v4["margem_casa"].mean()
                    st.write("**Leitura do mercado completo**")
                    mc1, mc2, mc3, mc4 = st.columns(4)
                    mc1.metric("Margem média da casa", f"{margem_media_v4:.1f}%")
                    mc2.metric(
                        "Prob. justa — destaque",
                        f"{completos_odds_v4['prob_justa_time'].mean():.1f}%",
                    )
                    mc3.metric(
                        "Prob. justa — adversário",
                        f"{completos_odds_v4['prob_justa_adversario'].mean():.1f}%",
                    )
                    mc4.metric(
                        "Prob. justa — sem gol",
                        f"{completos_odds_v4['prob_justa_sem_gol'].mean():.1f}%",
                    )

                auditoria_odds_v4["Situação da captura"] = "Sem odd aberta"
                auditoria_odds_v4.loc[
                    tem_alguma_odd, "Situação da captura"
                ] = "Captura parcial"
                auditoria_odds_v4.loc[
                    mercado_completo, "Situação da captura"
                ] = "Mercado completo"
                tabela_odds_v4 = auditoria_odds_v4[[
                    "data_hora", "jogo", "placar", "minuto",
                    "time_destaque", "previsao_v4_proximo_gol",
                    "odd_time_destaque", "odd_adversario", "odd_nenhum_gol",
                    "odd_previsao_v4", "status_captura_odds_v4",
                    "mercado_odds_v4", "data_hora_odds_v4",
                    "Situação da captura", "status_proximo_gol",
                    "resultado_proximo_gol_v4", "retorno_unidade",
                ]].rename(columns={
                    "data_hora": "Data/hora",
                    "jogo": "Jogo",
                    "placar": "Placar",
                    "minuto": "Minuto",
                    "time_destaque": "Time destacado",
                    "previsao_v4_proximo_gol": "Previsão V4",
                    "odd_time_destaque": "Odd time",
                    "odd_adversario": "Odd adversário",
                    "odd_nenhum_gol": "Odd sem gol",
                    "odd_previsao_v4": "Odd escolhida pelo V4",
                    "status_captura_odds_v4": "Diagnóstico técnico",
                    "mercado_odds_v4": "ID do mercado",
                    "data_hora_odds_v4": "Horário da consulta",
                    "status_proximo_gol": "Status",
                    "resultado_proximo_gol_v4": "Resultado",
                    "retorno_unidade": "Retorno (un.)",
                })
                tabela_odds_v4["Data para ordem"] = pd.to_datetime(
                    tabela_odds_v4["Data/hora"], errors="coerce"
                )
                tabela_odds_v4 = tabela_odds_v4.sort_values(
                    "Data para ordem", ascending=False
                ).drop(columns=["Data para ordem"])
                st.dataframe(tabela_odds_v4, width="stretch", hide_index=True)
                st.download_button(
                    "⬇️ Baixar auditoria geral do V4",
                    data=tabela_odds_v4.to_csv(index=False).encode("utf-8-sig"),
                    file_name="auditoria_odds_v4.csv",
                    mime="text/csv",
                )

                st.write("### 🧪 V4.1 silencioso — primeira calibração")
                st.caption(
                    "Compara a nova regra sem alterar o V4: uma simulação por "
                    "partida, time destacado até 75 minutos e nenhum gol após 75."
                )
                versao_v41 = (
                    auditoria_odds_v4["versao_filtro_v41"]
                    .fillna("").astype(str).str.strip()
                )
                base_v41 = auditoria_odds_v4[versao_v41.ne("")].copy()
                if base_v41.empty:
                    st.info(
                        "O V4.1 aguarda o primeiro alerta produzido após sua ativação."
                    )
                else:
                    elegivel_v41 = (
                        base_v41["elegivel_v41_sombra"]
                        .fillna("").astype(str).str.upper().eq("SIM")
                    )
                    resultado_v41 = (
                        base_v41["resultado_proximo_gol_v41"]
                        .fillna("").astype(str).str.upper()
                    )
                    previsao_v41 = (
                        base_v41["previsao_v41_proximo_gol"]
                        .fillna("").astype(str).str.upper()
                    )
                    odd_v41 = pd.to_numeric(
                        base_v41["odd_previsao_v41"], errors="coerce"
                    )
                    concluido_v41 = resultado_v41.isin(["ACERTO", "ERRO"])
                    concluido_elegivel_v41 = elegivel_v41 & concluido_v41
                    financeiro_v41 = concluido_elegivel_v41 & odd_v41.gt(1)
                    base_v41["retorno_v41"] = None
                    acerto_v41 = financeiro_v41 & resultado_v41.eq("ACERTO")
                    erro_v41 = financeiro_v41 & resultado_v41.eq("ERRO")
                    base_v41.loc[acerto_v41, "retorno_v41"] = (
                        odd_v41.loc[acerto_v41] - 1
                    )
                    base_v41.loc[erro_v41, "retorno_v41"] = -1.0
                    retornos_v41 = pd.to_numeric(
                        base_v41.loc[financeiro_v41, "retorno_v41"],
                        errors="coerce",
                    ).dropna()
                    lucro_v41 = (
                        float(retornos_v41.sum())
                        if not retornos_v41.empty else 0.0
                    )
                    roi_v41 = (
                        lucro_v41 / len(retornos_v41) * 100
                        if len(retornos_v41) else None
                    )
                    acertos_total_v41 = int(
                        (concluido_elegivel_v41 & resultado_v41.eq("ACERTO")).sum()
                    )
                    erros_total_v41 = int(
                        (concluido_elegivel_v41 & resultado_v41.eq("ERRO")).sum()
                    )
                    total_concluido_v41 = acertos_total_v41 + erros_total_v41
                    pendentes_v41 = int(elegivel_v41.sum()) - total_concluido_v41
                    taxa_acerto_v41 = (
                        acertos_total_v41 / total_concluido_v41 * 100
                        if total_concluido_v41 else None
                    )

                    # Acompanha separadamente o recorte TIME_DESTAQUE, que é a
                    # hipótese principal da calibração e não deve ser misturada
                    # com a previsão experimental NENHUM_GOL.
                    financeiro_time_v41 = financeiro_v41 & previsao_v41.eq(
                        "TIME_DESTAQUE"
                    )
                    retornos_time_v41 = pd.to_numeric(
                        base_v41.loc[financeiro_time_v41, "retorno_v41"],
                        errors="coerce",
                    ).dropna()
                    lucro_time_v41 = (
                        float(retornos_time_v41.sum())
                        if not retornos_time_v41.empty else 0.0
                    )
                    roi_time_v41 = (
                        lucro_time_v41 / len(retornos_time_v41) * 100
                        if len(retornos_time_v41) else None
                    )

                    v411, v412, v413, v414, v415 = st.columns(5)
                    v411.metric("Novos alertas", len(base_v41))
                    v412.metric("Simulações únicas", int(elegivel_v41.sum()))
                    v413.metric("Repetições bloqueadas", int((~elegivel_v41).sum()))
                    v414.metric("Concluídas", total_concluido_v41)
                    v415.metric("Pendentes", pendentes_v41)

                    v416, v417, v418, v419, v420 = st.columns(5)
                    v416.metric("Acertos", acertos_total_v41)
                    v417.metric("Erros", erros_total_v41)
                    v418.metric(
                        "Taxa de acerto",
                        f"{taxa_acerto_v41:.1f}%"
                        if taxa_acerto_v41 is not None else "—",
                    )
                    v419.metric("Resultados com odd", len(retornos_v41))
                    v420.metric(
                        "ROI geral V4.1",
                        f"{roi_v41:+.1f}%" if roi_v41 is not None else "—",
                    )

                    v421, v422, v423 = st.columns(3)
                    v421.metric("Lucro geral V4.1", f"{lucro_v41:+.2f} un.")
                    v422.metric(
                        "Lucro — time destacado", f"{lucro_time_v41:+.2f} un."
                    )
                    v423.metric(
                        "ROI — time destacado",
                        f"{roi_time_v41:+.1f}%"
                        if roi_time_v41 is not None else "—",
                    )

                    tabela_v41 = base_v41[[
                        "data_hora", "jogo", "placar", "minuto",
                        "time_destaque", "elegivel_v41_sombra",
                        "previsao_v41_proximo_gol", "motivo_v41_proximo_gol",
                        "odd_previsao_v41", "status_proximo_gol",
                        "resultado_proximo_gol_v41", "retorno_v41",
                    ]].rename(columns={
                        "data_hora": "Data/hora",
                        "jogo": "Jogo",
                        "placar": "Placar",
                        "minuto": "Minuto",
                        "time_destaque": "Time destacado",
                        "elegivel_v41_sombra": "Elegível V4.1",
                        "previsao_v41_proximo_gol": "Previsão V4.1",
                        "motivo_v41_proximo_gol": "Motivo",
                        "odd_previsao_v41": "Odd V4.1",
                        "status_proximo_gol": "Status",
                        "resultado_proximo_gol_v41": "Resultado V4.1",
                        "retorno_v41": "Retorno (un.)",
                    })
                    st.dataframe(
                        tabela_v41.sort_values("Data/hora", ascending=False),
                        width="stretch", hide_index=True,
                    )
                    st.download_button(
                        "⬇️ Baixar auditoria exclusiva da V4.1",
                        data=tabela_v41.to_csv(index=False).encode("utf-8-sig"),
                        file_name="auditoria_v41_sombra.csv",
                        mime="text/csv",
                    )

                st.write("### 🧪 V4.2 silencioso — filtro de integridade")
                st.caption(
                    "Acompanha somente a regra V4.2: até 60 minutos, índice "
                    "70 ou maior, time destacado sem estar perdendo e apenas "
                    "uma simulação por partida. O piloto real permanece pausado."
                )
                versao_v42 = (
                    auditoria_odds_v4["versao_filtro_v42"]
                    .fillna("").astype(str).str.strip()
                )
                base_v42 = auditoria_odds_v4[versao_v42.ne("")].copy()
                if base_v42.empty:
                    st.info(
                        "A V4.2 aguarda o primeiro alerta produzido após sua ativação."
                    )
                else:
                    elegivel_v42 = (
                        base_v42["elegivel_v42_sombra"]
                        .fillna("").astype(str).str.strip().str.upper().eq("SIM")
                    )
                    resultado_v42 = (
                        base_v42["resultado_proximo_gol_v42"]
                        .fillna("").astype(str).str.strip().str.upper()
                    )
                    odd_v42 = pd.to_numeric(
                        base_v42["odd_previsao_v42"], errors="coerce"
                    )
                    concluido_v42 = resultado_v42.isin(["ACERTO", "ERRO"])
                    concluido_elegivel_v42 = elegivel_v42 & concluido_v42
                    financeiro_v42 = concluido_elegivel_v42 & odd_v42.gt(1)

                    base_v42["retorno_v42"] = None
                    acerto_v42 = financeiro_v42 & resultado_v42.eq("ACERTO")
                    erro_v42 = financeiro_v42 & resultado_v42.eq("ERRO")
                    base_v42.loc[acerto_v42, "retorno_v42"] = (
                        odd_v42.loc[acerto_v42] - 1
                    )
                    base_v42.loc[erro_v42, "retorno_v42"] = -1.0
                    retornos_v42 = pd.to_numeric(
                        base_v42.loc[financeiro_v42, "retorno_v42"],
                        errors="coerce",
                    ).dropna()
                    lucro_v42 = (
                        float(retornos_v42.sum())
                        if not retornos_v42.empty else 0.0
                    )
                    roi_v42 = (
                        lucro_v42 / len(retornos_v42) * 100
                        if len(retornos_v42) else None
                    )
                    acertos_total_v42 = int(
                        (concluido_elegivel_v42 & resultado_v42.eq("ACERTO")).sum()
                    )
                    erros_total_v42 = int(
                        (concluido_elegivel_v42 & resultado_v42.eq("ERRO")).sum()
                    )
                    total_concluido_v42 = acertos_total_v42 + erros_total_v42
                    total_elegivel_v42 = int(elegivel_v42.sum())
                    pendentes_v42 = max(total_elegivel_v42 - total_concluido_v42, 0)
                    taxa_acerto_v42 = (
                        acertos_total_v42 / total_concluido_v42 * 100
                        if total_concluido_v42 else None
                    )
                    motivo_v42 = (
                        base_v42["motivo_v42_proximo_gol"]
                        .fillna("").astype(str).str.lower()
                    )
                    repeticoes_v42 = int(motivo_v42.str.contains("repeti").sum())
                    snapshots_v42 = (
                        base_v42["snapshot_alerta_original"]
                        .fillna("").astype(str).str.strip()
                    )
                    snapshots_integros_v42 = int(
                        (elegivel_v42 & snapshots_v42.ne("")).sum()
                    )

                    z1, z2, z3, z4, z5 = st.columns(5)
                    z1.metric("Registros V4.2", len(base_v42))
                    z2.metric("Simulações únicas", total_elegivel_v42)
                    z3.metric("Repetições bloqueadas", repeticoes_v42)
                    z4.metric("Concluídas", total_concluido_v42)
                    z5.metric("Pendentes", pendentes_v42)

                    z6, z7, z8, z9, z10 = st.columns(5)
                    z6.metric("Acertos", acertos_total_v42)
                    z7.metric("Erros", erros_total_v42)
                    z8.metric(
                        "Taxa de acerto",
                        f"{taxa_acerto_v42:.1f}%"
                        if taxa_acerto_v42 is not None else "—",
                    )
                    z9.metric("Resultados com odd", len(retornos_v42))
                    z10.metric(
                        "ROI V4.2",
                        f"{roi_v42:+.1f}%" if roi_v42 is not None else "—",
                    )

                    z11, z12, z13 = st.columns(3)
                    z11.metric("Lucro simulado", f"{lucro_v42:+.2f} un.")
                    z12.metric(
                        "Snapshots íntegros",
                        f"{snapshots_integros_v42}/{total_elegivel_v42}",
                    )
                    faltam_30 = max(30 - total_concluido_v42, 0)
                    faltam_50 = max(50 - total_concluido_v42, 0)
                    z13.metric("Faltam para 30", faltam_30)

                    st.progress(min(total_concluido_v42 / 50, 1.0))
                    st.caption(
                        f"Progresso da amostra: {total_concluido_v42}/50. "
                        f"Faltam {faltam_30} para a primeira análise e "
                        f"{faltam_50} para a amostra preferencial."
                    )

                    tabela_v42 = base_v42[[
                        "data_hora", "jogo", "placar", "minuto",
                        "time_destaque", "indice_destaque",
                        "elegivel_v42_sombra", "previsao_v42_proximo_gol",
                        "motivo_v42_proximo_gol", "odd_previsao_v42",
                        "status_proximo_gol", "resultado_proximo_gol_v42",
                        "retorno_v42", "snapshot_alerta_original",
                    ]].rename(columns={
                        "data_hora": "Data/hora",
                        "jogo": "Jogo",
                        "placar": "Placar",
                        "minuto": "Minuto",
                        "time_destaque": "Time destacado",
                        "indice_destaque": "Índice",
                        "elegivel_v42_sombra": "Elegível V4.2",
                        "previsao_v42_proximo_gol": "Previsão V4.2",
                        "motivo_v42_proximo_gol": "Motivo",
                        "odd_previsao_v42": "Odd V4.2",
                        "status_proximo_gol": "Status",
                        "resultado_proximo_gol_v42": "Resultado V4.2",
                        "retorno_v42": "Retorno (un.)",
                        "snapshot_alerta_original": "Snapshot original",
                    })
                    st.dataframe(
                        tabela_v42.sort_values("Data/hora", ascending=False),
                        width="stretch", hide_index=True,
                    )
                    st.download_button(
                        "⬇️ Baixar auditoria exclusiva da V4.2",
                        data=tabela_v42.to_csv(index=False).encode("utf-8-sig"),
                        file_name="auditoria_v42_sombra.csv",
                        mime="text/csv",
                    )

                st.write("### 🧪 V4.3 silencioso — time destacado vencendo")
                st.caption(
                    "Acompanha somente a regra V4.3: até 60 minutos, índice "
                    "70 ou maior, time destacado vencendo e apenas uma "
                    "simulação por partida. O piloto real permanece pausado."
                )
                versao_v43 = (
                    auditoria_odds_v4["versao_filtro_v43"]
                    .fillna("").astype(str).str.strip()
                )
                base_v43 = auditoria_odds_v4[versao_v43.ne("")].copy()
                if base_v43.empty:
                    st.info(
                        "A V4.3 aguarda o primeiro alerta produzido após sua ativação."
                    )
                else:
                    elegivel_v43 = (
                        base_v43["elegivel_v43_sombra"]
                        .fillna("").astype(str).str.strip().str.upper().eq("SIM")
                    )
                    resultado_v43 = (
                        base_v43["resultado_proximo_gol_v43"]
                        .fillna("").astype(str).str.strip().str.upper()
                    )
                    odd_v43 = pd.to_numeric(
                        base_v43["odd_previsao_v43"], errors="coerce"
                    )
                    concluido_v43 = resultado_v43.isin(["ACERTO", "ERRO"])
                    concluido_elegivel_v43 = elegivel_v43 & concluido_v43
                    financeiro_v43 = concluido_elegivel_v43 & odd_v43.gt(1)

                    base_v43["retorno_v43"] = None
                    acerto_v43 = financeiro_v43 & resultado_v43.eq("ACERTO")
                    erro_v43 = financeiro_v43 & resultado_v43.eq("ERRO")
                    base_v43.loc[acerto_v43, "retorno_v43"] = (
                        odd_v43.loc[acerto_v43] - 1
                    )
                    base_v43.loc[erro_v43, "retorno_v43"] = -1.0
                    retornos_v43 = pd.to_numeric(
                        base_v43.loc[financeiro_v43, "retorno_v43"],
                        errors="coerce",
                    ).dropna()
                    lucro_v43 = (
                        float(retornos_v43.sum())
                        if not retornos_v43.empty else 0.0
                    )
                    roi_v43 = (
                        lucro_v43 / len(retornos_v43) * 100
                        if len(retornos_v43) else None
                    )
                    acertos_total_v43 = int(
                        (concluido_elegivel_v43 & resultado_v43.eq("ACERTO")).sum()
                    )
                    erros_total_v43 = int(
                        (concluido_elegivel_v43 & resultado_v43.eq("ERRO")).sum()
                    )
                    total_concluido_v43 = acertos_total_v43 + erros_total_v43
                    total_elegivel_v43 = int(elegivel_v43.sum())
                    pendentes_v43 = max(total_elegivel_v43 - total_concluido_v43, 0)
                    taxa_acerto_v43 = (
                        acertos_total_v43 / total_concluido_v43 * 100
                        if total_concluido_v43 else None
                    )
                    motivo_v43 = (
                        base_v43["motivo_v43_proximo_gol"]
                        .fillna("").astype(str).str.lower()
                    )
                    repeticoes_v43 = int(motivo_v43.str.contains("repeti").sum())
                    snapshots_v43 = (
                        base_v43["snapshot_alerta_original"]
                        .fillna("").astype(str).str.strip()
                    )
                    snapshots_integros_v43 = int(
                        (elegivel_v43 & snapshots_v43.ne("")).sum()
                    )

                    y1, y2, y3, y4, y5 = st.columns(5)
                    y1.metric("Registros V4.3", len(base_v43))
                    y2.metric("Simulações únicas", total_elegivel_v43)
                    y3.metric("Repetições bloqueadas", repeticoes_v43)
                    y4.metric("Concluídas", total_concluido_v43)
                    y5.metric("Pendentes", pendentes_v43)

                    y6, y7, y8, y9, y10 = st.columns(5)
                    y6.metric("Acertos", acertos_total_v43)
                    y7.metric("Erros", erros_total_v43)
                    y8.metric(
                        "Taxa de acerto",
                        f"{taxa_acerto_v43:.1f}%"
                        if taxa_acerto_v43 is not None else "—",
                    )
                    y9.metric("Resultados com odd", len(retornos_v43))
                    y10.metric(
                        "ROI V4.3",
                        f"{roi_v43:+.1f}%" if roi_v43 is not None else "—",
                    )

                    y11, y12, y13 = st.columns(3)
                    y11.metric("Lucro simulado", f"{lucro_v43:+.2f} un.")
                    y12.metric(
                        "Snapshots íntegros",
                        f"{snapshots_integros_v43}/{total_elegivel_v43}",
                    )
                    faltam_30_v43 = max(30 - total_concluido_v43, 0)
                    faltam_50_v43 = max(50 - total_concluido_v43, 0)
                    y13.metric("Faltam para 30", faltam_30_v43)

                    st.progress(min(total_concluido_v43 / 50, 1.0))
                    st.caption(
                        f"Progresso da amostra: {total_concluido_v43}/50. "
                        f"Faltam {faltam_30_v43} para a primeira análise e "
                        f"{faltam_50_v43} para a amostra preferencial."
                    )

                    tabela_v43 = base_v43[[
                        "data_hora", "jogo", "placar", "minuto",
                        "time_destaque", "indice_destaque",
                        "elegivel_v43_sombra", "previsao_v43_proximo_gol",
                        "motivo_v43_proximo_gol", "odd_previsao_v43",
                        "status_proximo_gol", "resultado_proximo_gol_v43",
                        "retorno_v43", "snapshot_alerta_original",
                    ]].rename(columns={
                        "data_hora": "Data/hora",
                        "jogo": "Jogo",
                        "placar": "Placar",
                        "minuto": "Minuto",
                        "time_destaque": "Time destacado",
                        "indice_destaque": "Índice",
                        "elegivel_v43_sombra": "Elegível V4.3",
                        "previsao_v43_proximo_gol": "Previsão V4.3",
                        "motivo_v43_proximo_gol": "Motivo",
                        "odd_previsao_v43": "Odd V4.3",
                        "status_proximo_gol": "Status",
                        "resultado_proximo_gol_v43": "Resultado V4.3",
                        "retorno_v43": "Retorno (un.)",
                        "snapshot_alerta_original": "Snapshot original",
                    })
                    st.dataframe(
                        tabela_v43.sort_values("Data/hora", ascending=False),
                        width="stretch", hide_index=True,
                    )
                    st.download_button(
                        "⬇️ Baixar auditoria exclusiva da V4.3",
                        data=tabela_v43.to_csv(index=False).encode("utf-8-sig"),
                        file_name="auditoria_v43_sombra.csv",
                        mime="text/csv",
                    )

                st.write("### 🧪 V4.4 silencioso — V4.3 com odd abaixo de 2,00")
                st.caption(
                    "Acompanha somente a regra V4.4: até 60 minutos, índice "
                    "70 ou maior, time destacado vencendo, odd válida abaixo "
                    "de 2,00 e apenas uma simulação por partida. O piloto real "
                    "permanece pausado."
                )
                versao_v44 = (
                    auditoria_odds_v4["versao_filtro_v44"]
                    .fillna("").astype(str).str.strip()
                )
                base_v44 = auditoria_odds_v4[versao_v44.ne("")].copy()
                if base_v44.empty:
                    st.info(
                        "A V4.4 aguarda o primeiro alerta produzido após sua ativação."
                    )
                else:
                    elegivel_v44 = (
                        base_v44["elegivel_v44_sombra"]
                        .fillna("").astype(str).str.strip().str.upper().eq("SIM")
                    )
                    resultado_v44 = (
                        base_v44["resultado_proximo_gol_v44"]
                        .fillna("").astype(str).str.strip().str.upper()
                    )
                    odd_v44 = pd.to_numeric(
                        base_v44["odd_previsao_v44"], errors="coerce"
                    )
                    concluido_v44 = resultado_v44.isin(["ACERTO", "ERRO"])
                    concluido_elegivel_v44 = elegivel_v44 & concluido_v44
                    financeiro_v44 = concluido_elegivel_v44 & odd_v44.gt(1)

                    base_v44["retorno_v44"] = None
                    acerto_v44 = financeiro_v44 & resultado_v44.eq("ACERTO")
                    erro_v44 = financeiro_v44 & resultado_v44.eq("ERRO")
                    base_v44.loc[acerto_v44, "retorno_v44"] = (
                        odd_v44.loc[acerto_v44] - 1
                    )
                    base_v44.loc[erro_v44, "retorno_v44"] = -1.0
                    retornos_v44 = pd.to_numeric(
                        base_v44.loc[financeiro_v44, "retorno_v44"],
                        errors="coerce",
                    ).dropna()
                    lucro_v44 = (
                        float(retornos_v44.sum())
                        if not retornos_v44.empty else 0.0
                    )
                    roi_v44 = (
                        lucro_v44 / len(retornos_v44) * 100
                        if len(retornos_v44) else None
                    )
                    acertos_total_v44 = int(
                        (concluido_elegivel_v44 & resultado_v44.eq("ACERTO")).sum()
                    )
                    erros_total_v44 = int(
                        (concluido_elegivel_v44 & resultado_v44.eq("ERRO")).sum()
                    )
                    total_concluido_v44 = acertos_total_v44 + erros_total_v44
                    total_elegivel_v44 = int(elegivel_v44.sum())
                    pendentes_v44 = max(total_elegivel_v44 - total_concluido_v44, 0)
                    taxa_acerto_v44 = (
                        acertos_total_v44 / total_concluido_v44 * 100
                        if total_concluido_v44 else None
                    )
                    motivo_v44 = (
                        base_v44["motivo_v44_proximo_gol"]
                        .fillna("").astype(str).str.lower()
                    )
                    repeticoes_v44 = int(motivo_v44.str.contains("repeti").sum())
                    snapshots_v44 = (
                        base_v44["snapshot_alerta_original"]
                        .fillna("").astype(str).str.strip()
                    )
                    snapshots_integros_v44 = int(
                        (elegivel_v44 & snapshots_v44.ne("")).sum()
                    )

                    z1, z2, z3, z4, z5 = st.columns(5)
                    z1.metric("Registros V4.4", len(base_v44))
                    z2.metric("Simulações únicas", total_elegivel_v44)
                    z3.metric("Repetições bloqueadas", repeticoes_v44)
                    z4.metric("Concluídas", total_concluido_v44)
                    z5.metric("Pendentes", pendentes_v44)

                    z6, z7, z8, z9, z10 = st.columns(5)
                    z6.metric("Acertos", acertos_total_v44)
                    z7.metric("Erros", erros_total_v44)
                    z8.metric(
                        "Taxa de acerto",
                        f"{taxa_acerto_v44:.1f}%"
                        if taxa_acerto_v44 is not None else "—",
                    )
                    z9.metric("Resultados com odd", len(retornos_v44))
                    z10.metric(
                        "ROI V4.4",
                        f"{roi_v44:+.1f}%" if roi_v44 is not None else "—",
                    )

                    z11, z12, z13 = st.columns(3)
                    z11.metric("Lucro simulado", f"{lucro_v44:+.2f} un.")
                    z12.metric(
                        "Snapshots íntegros",
                        f"{snapshots_integros_v44}/{total_elegivel_v44}",
                    )
                    faltam_30_v44 = max(30 - total_concluido_v44, 0)
                    faltam_50_v44 = max(50 - total_concluido_v44, 0)
                    z13.metric("Faltam para 30", faltam_30_v44)

                    st.progress(min(total_concluido_v44 / 50, 1.0))
                    st.caption(
                        f"Progresso da amostra: {total_concluido_v44}/50. "
                        f"Faltam {faltam_30_v44} para a primeira análise e "
                        f"{faltam_50_v44} para a amostra preferencial."
                    )

                    tabela_v44 = base_v44[[
                        "data_hora", "jogo", "placar", "minuto",
                        "time_destaque", "indice_destaque",
                        "elegivel_v44_sombra", "previsao_v44_proximo_gol",
                        "motivo_v44_proximo_gol", "odd_previsao_v44",
                        "status_proximo_gol", "resultado_proximo_gol_v44",
                        "retorno_v44", "snapshot_alerta_original",
                    ]].rename(columns={
                        "data_hora": "Data/hora",
                        "jogo": "Jogo",
                        "placar": "Placar",
                        "minuto": "Minuto",
                        "time_destaque": "Time destacado",
                        "indice_destaque": "Índice",
                        "elegivel_v44_sombra": "Elegível V4.4",
                        "previsao_v44_proximo_gol": "Previsão V4.4",
                        "motivo_v44_proximo_gol": "Motivo",
                        "odd_previsao_v44": "Odd V4.4",
                        "status_proximo_gol": "Status",
                        "resultado_proximo_gol_v44": "Resultado V4.4",
                        "retorno_v44": "Retorno (un.)",
                        "snapshot_alerta_original": "Snapshot original",
                    })
                    st.dataframe(
                        tabela_v44.sort_values("Data/hora", ascending=False),
                        width="stretch", hide_index=True,
                    )
                    st.download_button(
                        "⬇️ Baixar auditoria exclusiva da V4.4",
                        data=tabela_v44.to_csv(index=False).encode("utf-8-sig"),
                        file_name="auditoria_v44_sombra.csv",
                        mime="text/csv",
                    )

            st.divider()
            st.write("## 🎯 Pré-Gol V2 — primeiro time a marcar")
            st.caption(
                "Validação silenciosa em partidas 0 × 0. Exige duas leituras "
                "consecutivas do mesmo time dominante e odd mínima de 1,60. "
                "Nenhuma aposta é executada automaticamente."
            )
            df_pre_gol_v2 = baixar_csv_github_caminho(
                "data/validacao_pregol_v2.csv"
            )
            if df_pre_gol_v2 is None or df_pre_gol_v2.empty:
                st.info(
                    "Aguardando o primeiro sinal confirmado do Pré-Gol V2. "
                    "O arquivo será criado automaticamente pelo worker."
                )
            else:
                colunas_pre_gol_v2 = [
                    "data_hora_alerta", "fixture_id", "jogo", "liga",
                    "minuto_alerta", "time_indicado", "indice_alerta",
                    "diferenca_indice", "dna_score", "novos_chutes_gol",
                    "novos_escanteios", "novas_finalizacoes",
                    "odd_time_indicado", "odd_adversario", "odd_nenhum_gol",
                    "probabilidade_implicita", "faixa_odd", "versao_filtro",
                    "time_primeiro_gol", "minuto_primeiro_gol", "resultado",
                    "lucro_prejuizo", "roi_sinal", "status", "motivo",
                ]
                for coluna in colunas_pre_gol_v2:
                    if coluna not in df_pre_gol_v2.columns:
                        df_pre_gol_v2[coluna] = ""

                versao_pre_gol_v2 = (
                    df_pre_gol_v2["versao_filtro"].fillna("").astype(str)
                    .str.strip()
                )
                base_pre_gol_v2 = df_pre_gol_v2[
                    versao_pre_gol_v2.str.startswith("PRE-GOL-V2-")
                ].copy()
                resultado_pre_gol_v2 = (
                    base_pre_gol_v2["resultado"].fillna("").astype(str)
                    .str.strip().str.upper()
                )
                status_pre_gol_v2 = (
                    base_pre_gol_v2["status"].fillna("").astype(str)
                    .str.strip().str.upper()
                )
                concluidos_pre_gol_v2 = resultado_pre_gol_v2.isin(
                    ["ACERTO", "ERRO"]
                )
                acertos_pre_gol_v2 = int(resultado_pre_gol_v2.eq("ACERTO").sum())
                erros_pre_gol_v2 = int(resultado_pre_gol_v2.eq("ERRO").sum())
                total_concluido_pre_gol_v2 = int(concluidos_pre_gol_v2.sum())
                pendentes_pre_gol_v2 = int(
                    status_pre_gol_v2.eq("ACOMPANHANDO").sum()
                )
                lucro_pre_gol_v2 = pd.to_numeric(
                    base_pre_gol_v2["lucro_prejuizo"], errors="coerce"
                ).dropna()
                lucro_total_pre_gol_v2 = (
                    float(lucro_pre_gol_v2.sum())
                    if not lucro_pre_gol_v2.empty else 0.0
                )
                taxa_pre_gol_v2 = (
                    acertos_pre_gol_v2 / total_concluido_pre_gol_v2 * 100
                    if total_concluido_pre_gol_v2 else None
                )
                roi_pre_gol_v2 = (
                    lucro_total_pre_gol_v2 / total_concluido_pre_gol_v2 * 100
                    if total_concluido_pre_gol_v2 else None
                )

                pg1, pg2, pg3, pg4, pg5, pg6 = st.columns(6)
                pg1.metric("Sinais", len(base_pre_gol_v2))
                pg2.metric("Concluídos", total_concluido_pre_gol_v2)
                pg3.metric("Pendentes", pendentes_pre_gol_v2)
                pg4.metric(
                    "Taxa de acerto",
                    f"{taxa_pre_gol_v2:.1f}%" if taxa_pre_gol_v2 is not None else "—",
                )
                pg5.metric("Lucro simulado", f"{lucro_total_pre_gol_v2:+.2f} un.")
                pg6.metric(
                    "ROI",
                    f"{roi_pre_gol_v2:+.1f}%" if roi_pre_gol_v2 is not None else "—",
                )
                st.progress(min(total_concluido_pre_gol_v2 / 100, 1.0))
                st.caption(
                    f"Amostra concluída: {total_concluido_pre_gol_v2}/100. "
                    "Com 50 resultados faremos uma leitura preliminar; "
                    "100 é a primeira amostra de validação."
                )

                st.write("### 🔎 Funil de diagnóstico")
                df_funil_pre_gol_v2 = baixar_csv_github_caminho(
                    "data/funil_pregol_v2.csv"
                )
                if df_funil_pre_gol_v2 is None or df_funil_pre_gol_v2.empty:
                    st.info(
                        "O funil começará a ser preenchido nas próximas "
                        "partidas analisadas pelo worker."
                    )
                else:
                    for coluna in [
                        "fixture_id", "jogo", "liga", "minuto_etapa",
                        "faixa_minuto", "etapa", "motivo",
                        "status_captura_odds", "odd_time_indicado",
                    ]:
                        if coluna not in df_funil_pre_gol_v2.columns:
                            df_funil_pre_gol_v2[coluna] = ""
                    etapas_funil = (
                        df_funil_pre_gol_v2["etapa"].fillna("").astype(str)
                        .str.strip().str.upper()
                    )
                    ordem_funil = {
                        "ANALISADO_0X0": 1, "CANDIDATO": 2,
                        "CONFIRMADO": 3, "ODD_NAO_CAPTURADA": 4,
                        "ODD_ABAIXO_MINIMO": 5, "ACEITO": 6,
                    }
                    nivel_funil = etapas_funil.map(ordem_funil).fillna(0)
                    total_analisados = int(len(df_funil_pre_gol_v2))
                    total_candidatos = int(nivel_funil.ge(2).sum())
                    total_confirmados = int(nivel_funil.ge(3).sum())
                    total_odds_capturadas = int(
                        etapas_funil.isin(["ODD_ABAIXO_MINIMO", "ACEITO"]).sum()
                    )
                    total_falhas_odds = int(
                        etapas_funil.eq("ODD_NAO_CAPTURADA").sum()
                    )
                    total_abaixo = int(
                        etapas_funil.eq("ODD_ABAIXO_MINIMO").sum()
                    )
                    total_aceitos = int(etapas_funil.eq("ACEITO").sum())
                    fun1, fun2, fun3, fun4 = st.columns(4)
                    fun1.metric("Jogos 0×0 analisados", total_analisados)
                    fun2.metric("Candidatos", total_candidatos)
                    fun3.metric("Confirmados 2×", total_confirmados)
                    fun4.metric("Odds capturadas", total_odds_capturadas)
                    fun5, fun6, fun7 = st.columns(3)
                    fun5.metric("Falhas de captura", total_falhas_odds)
                    fun6.metric("Odd abaixo de 1,60", total_abaixo)
                    fun7.metric("Sinais aceitos", total_aceitos)

                    motivos_funil = (
                        df_funil_pre_gol_v2.loc[
                            ~etapas_funil.eq("ACEITO"), "motivo"
                        ].fillna("").astype(str).str.strip()
                    )
                    motivos_funil = motivos_funil[motivos_funil.ne("")]
                    if not motivos_funil.empty:
                        resumo_motivos = (
                            motivos_funil.value_counts().rename_axis("Motivo")
                            .reset_index(name="Jogos")
                        )
                        st.caption("Principais motivos de retenção ou rejeição")
                        st.dataframe(
                            resumo_motivos.head(12),
                            width="stretch", hide_index=True,
                        )

                st.write("### 📊 Desempenho por faixa de odd")
                resumo_faixas = []
                for faixa in ["1.60-1.79", "1.80-1.99", "2.00-2.49", "2.50+"]:
                    mascara_faixa = (
                        concluidos_pre_gol_v2
                        & base_pre_gol_v2["faixa_odd"].fillna("").astype(str).eq(faixa)
                    )
                    quantidade = int(mascara_faixa.sum())
                    acertos_faixa = int(
                        (mascara_faixa & resultado_pre_gol_v2.eq("ACERTO")).sum()
                    )
                    lucro_faixa = pd.to_numeric(
                        base_pre_gol_v2.loc[mascara_faixa, "lucro_prejuizo"],
                        errors="coerce",
                    ).dropna().sum()
                    resumo_faixas.append({
                        "Faixa de odd": faixa,
                        "Sinais concluídos": quantidade,
                        "Acertos": acertos_faixa,
                        "Taxa de acerto (%)": round(
                            acertos_faixa / quantidade * 100, 1
                        ) if quantidade else None,
                        "Lucro (un.)": round(float(lucro_faixa), 2),
                        "ROI (%)": round(
                            float(lucro_faixa) / quantidade * 100, 1
                        ) if quantidade else None,
                    })
                st.dataframe(
                    pd.DataFrame(resumo_faixas), width="stretch", hide_index=True
                )

                st.write("### ⏱️ Desempenho por minuto do sinal")
                minutos_pre_gol_v2 = pd.to_numeric(
                    base_pre_gol_v2["minuto_alerta"], errors="coerce"
                )
                faixas_minuto = pd.cut(
                    minutos_pre_gol_v2,
                    bins=[-1, 29, 59, 74, float("inf")],
                    labels=["0-29", "30-59", "60-74", "75+"],
                )
                resumo_minutos = []
                for faixa_minuto in ["0-29", "30-59", "60-74", "75+"]:
                    mascara_minuto = (
                        concluidos_pre_gol_v2
                        & faixas_minuto.astype(str).eq(faixa_minuto)
                    )
                    quantidade = int(mascara_minuto.sum())
                    acertos_minuto = int(
                        (mascara_minuto & resultado_pre_gol_v2.eq("ACERTO")).sum()
                    )
                    lucro_minuto = pd.to_numeric(
                        base_pre_gol_v2.loc[mascara_minuto, "lucro_prejuizo"],
                        errors="coerce",
                    ).dropna().sum()
                    resumo_minutos.append({
                        "Minuto do sinal": faixa_minuto,
                        "Sinais concluídos": quantidade,
                        "Acertos": acertos_minuto,
                        "Taxa de acerto (%)": round(
                            acertos_minuto / quantidade * 100, 1
                        ) if quantidade else None,
                        "Lucro (un.)": round(float(lucro_minuto), 2),
                        "ROI (%)": round(
                            float(lucro_minuto) / quantidade * 100, 1
                        ) if quantidade else None,
                    })
                st.dataframe(
                    pd.DataFrame(resumo_minutos),
                    width="stretch", hide_index=True,
                )

                datas_pre_gol_v2 = pd.to_datetime(
                    base_pre_gol_v2["data_hora_alerta"], errors="coerce"
                )
                limite_pendente = pd.Timestamp.now() - pd.Timedelta(hours=4)
                pendentes_antigos = int(
                    (status_pre_gol_v2.eq("ACOMPANHANDO")
                     & datas_pre_gol_v2.lt(limite_pendente)).sum()
                )
                odds_validas = pd.to_numeric(
                    base_pre_gol_v2["odd_time_indicado"], errors="coerce"
                ).ge(1.60)
                if pendentes_antigos:
                    st.error(
                        f"Integridade: {pendentes_antigos} sinal(is) estão "
                        "pendentes há mais de 4 horas."
                    )
                elif not odds_validas.all():
                    st.warning(
                        "Integridade: existem registros sem odd válida de 1,60+."
                    )
                else:
                    st.success(
                        "Integridade normal: sem pendências antigas e todas "
                        "as entradas possuem odd válida."
                    )

                tabela_pre_gol_v2 = base_pre_gol_v2[
                    colunas_pre_gol_v2
                ].sort_values("data_hora_alerta", ascending=False)
                st.dataframe(
                    tabela_pre_gol_v2, width="stretch", hide_index=True
                )
                st.download_button(
                    "⬇️ Baixar auditoria do Pré-Gol V2",
                    data=tabela_pre_gol_v2.to_csv(index=False).encode("utf-8-sig"),
                    file_name="auditoria_pregol_v2.csv",
                    mime="text/csv",
                )

            st.write("### 💰 Laboratório financeiro do V4")
            st.caption(
                "Simulação educacional para medir valor estatístico. Não "
                "realiza apostas e não altera as regras nem os registros do V4."
            )
            f1, f2, f3 = st.columns(3)
            mercado_financeiro = f1.selectbox(
                "Mercado simulado",
                ["Time destacado", "Nenhum gol"],
                key="mercado_financeiro_v4",
            )
            odd_financeira = f2.number_input(
                "Odd decimal",
                min_value=1.01,
                max_value=100.0,
                value=2.00,
                step=0.01,
                key="odd_financeira_v4",
            )
            valor_entrada = f3.number_input(
                "Entrada simulada (R$)",
                min_value=0.01,
                max_value=100000.0,
                value=10.00,
                step=1.00,
                key="valor_entrada_v4",
            )

            probabilidade_estimada = st.slider(
                "Probabilidade estimada de acerto (%)",
                min_value=0.0,
                max_value=100.0,
                value=50.0,
                step=0.1,
                key="probabilidade_financeira_v4",
            )
            ponto_equilibrio = 100 / odd_financeira
            probabilidade_decimal = probabilidade_estimada / 100
            valor_esperado = valor_entrada * (
                probabilidade_decimal * odd_financeira - 1
            )
            vantagem_estimada = probabilidade_estimada - ponto_equilibrio

            lf1, lf2, lf3, lf4 = st.columns(4)
            lf1.metric("Taxa mínima de acerto", f"{ponto_equilibrio:.1f}%")
            lf2.metric("Probabilidade informada", f"{probabilidade_estimada:.1f}%")
            lf3.metric("Vantagem estimada", f"{vantagem_estimada:+.1f} p.p.")
            lf4.metric("Valor esperado/entrada", f"R$ {valor_esperado:+.2f}")

            if vantagem_estimada > 0:
                st.success(
                    f"Na simulação de {mercado_financeiro.lower()}, a odd "
                    "está acima do ponto de equilíbrio. Isso ainda não "
                    "garante lucro: precisamos confirmar a probabilidade "
                    "com uma amostra suficiente."
                )
            elif vantagem_estimada < 0:
                st.warning(
                    "Na probabilidade informada, esta odd não alcança o "
                    "ponto de equilíbrio e teria valor esperado negativo."
                )
            else:
                st.info(
                    "A probabilidade informada está exatamente no ponto de "
                    "equilíbrio, antes de eventuais margens da casa."
                )

            if not base_v4.empty:
                status_financeiro_v4 = (
                    base_v4["status_proximo_gol"].fillna("").astype(str)
                    .str.strip().str.upper()
                )
                resultado_financeiro_v4 = (
                    base_v4["resultado_proximo_gol_v4"].fillna("").astype(str)
                    .str.strip().str.upper()
                )
                concluidos_financeiros_v4 = status_financeiro_v4.isin(
                    ["CONCLUÍDO_GOL", "CONCLUIDO_GOL",
                     "CONCLUÍDO_SEM_GOL", "CONCLUIDO_SEM_GOL"]
                )
                amostra_financeira_v4 = base_v4[concluidos_financeiros_v4]
                acertos_financeiros_v4 = int(
                    (resultado_financeiro_v4.eq("ACERTO")
                     & concluidos_financeiros_v4).sum()
                )
                total_financeiro_v4 = len(amostra_financeira_v4)
                if total_financeiro_v4:
                    erros_financeiros_v4 = (
                        total_financeiro_v4 - acertos_financeiros_v4
                    )
                    lucro_simulado_v4 = (
                        acertos_financeiros_v4
                        * valor_entrada * (odd_financeira - 1)
                        - erros_financeiros_v4 * valor_entrada
                    )
                    total_investido_v4 = total_financeiro_v4 * valor_entrada
                    roi_simulado_v4 = (
                        lucro_simulado_v4 / total_investido_v4 * 100
                        if total_investido_v4 else 0
                    )
                    st.write("**Simulação sobre os resultados concluídos do V4**")
                    sf1, sf2, sf3, sf4 = st.columns(4)
                    sf1.metric("Entradas simuladas", total_financeiro_v4)
                    sf2.metric("Acertos", acertos_financeiros_v4)
                    sf3.metric("Lucro/prejuízo", f"R$ {lucro_simulado_v4:+.2f}")
                    sf4.metric("ROI simulado", f"{roi_simulado_v4:+.1f}%")
                    st.caption(
                        "Esta projeção aplica a mesma odd a todos os casos. "
                        "Ela é provisória até registrarmos a odd real de cada alerta."
                    )
                else:
                    st.info(
                        "O simulador está pronto. A projeção da amostra "
                        "aparecerá quando o V4 concluir o primeiro caso."
                    )
            else:
                st.info(
                    "O simulador está pronto. A projeção da amostra aparecerá "
                    "quando o V4 registrar e concluir o primeiro caso."
                )

            st.write("### 🧪 Comparador automático: filtro atual x V2")
            st.caption(
                "Compara apenas registros produzidos depois da ativação do "
                "V2. O V2 continua silencioso e nunca envia alertas."
            )
            v2_status = (
                df_auditoria["elegivel_v2_sombra"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.upper()
            )
            base_comparador = df_auditoria[
                v2_status.isin(["SIM", "NÃO", "NAO"])
            ].copy()
            base_comparador["v2_aprovado"] = (
                base_comparador["elegivel_v2_sombra"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.upper()
                .eq("SIM")
            )
            base_comparador["v1_aprovado"] = base_comparador[
                "decisao"
            ].eq("✅ ENVIADO")
            base_comparador["janela_10_concluida"] = ~base_comparador[
                "resultado_10_min"
            ].eq("⏳ SEM JANELA")
            base_comparador["gol_10"] = base_comparador[
                "resultado_10_min"
            ].eq("🟢 GOL")

            if base_comparador.empty:
                st.info(
                    "O V2 foi ativado, mas ainda aguarda o primeiro registro "
                    "comparável. A tabela será preenchida automaticamente."
                )
            else:
                resumo_filtros = []
                for nome_filtro, coluna_filtro in [
                    ("Filtro atual (V1)", "v1_aprovado"),
                    ("Filtro experimental V2", "v2_aprovado"),
                ]:
                    aprovados = base_comparador[
                        base_comparador[coluna_filtro]
                    ]
                    concluidos = aprovados[
                        aprovados["janela_10_concluida"]
                    ]
                    gols = int(concluidos["gol_10"].sum())
                    resumo_filtros.append({
                        "Filtro": nome_filtro,
                        "Sinais aprovados": len(aprovados),
                        "Janelas concluídas": len(concluidos),
                        "Gols em 10 min": gols,
                        "Gol em 10 min (%)": round(
                            gols / len(concluidos) * 100, 1
                        ) if len(concluidos) else None,
                    })
                st.dataframe(
                    pd.DataFrame(resumo_filtros),
                    width="stretch",
                    hide_index=True,
                )

                evitados_v2 = base_comparador[
                    base_comparador["v1_aprovado"]
                    & ~base_comparador["v2_aprovado"]
                ]
                evitados_concluidos = evitados_v2[
                    evitados_v2["janela_10_concluida"]
                ]
                gols_perdidos_v2 = int(
                    evitados_concluidos["gol_10"].sum()
                )
                c1, c2, c3 = st.columns(3)
                c1.metric("Alertas que o V2 evitaria", len(evitados_v2))
                c2.metric(
                    "Evitados já concluídos", len(evitados_concluidos)
                )
                c3.metric("Gols que o V2 perderia", gols_perdidos_v2)

            st.write("### 🧭 V3 Premium: comparação silenciosa")
            st.caption(
                "O V3 aprova, entre os alertas do V1, casos até o minuto 60 "
                "com índice 80+ ou com pelo menos 2 novos escanteios. A "
                "comparação considera somente registros produzidos depois "
                "da ativação do V3; ele não envia alertas."
            )
            v3_status = (
                df_auditoria["elegivel_v3_sombra"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.upper()
            )
            base_comparador_v3 = df_auditoria[
                v3_status.isin(["SIM", "NÃO", "NAO"])
            ].copy()
            if base_comparador_v3.empty:
                st.info(
                    "O V3 Premium aguarda o primeiro registro comparável. "
                    "Esta seção será preenchida automaticamente."
                )
            else:
                base_comparador_v3["v3_aprovado"] = (
                    base_comparador_v3["elegivel_v3_sombra"]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .str.upper()
                    .eq("SIM")
                )
                base_comparador_v3["v1_aprovado"] = base_comparador_v3[
                    "decisao"
                ].eq("✅ ENVIADO")
                base_comparador_v3["janela_10_concluida"] = (
                    ~base_comparador_v3["resultado_10_min"].eq(
                        "⏳ SEM JANELA"
                    )
                )
                base_comparador_v3["gol_10"] = base_comparador_v3[
                    "resultado_10_min"
                ].eq("🟢 GOL")

                resumo_v3 = []
                for nome_filtro, coluna_filtro in [
                    ("Filtro atual (V1)", "v1_aprovado"),
                    ("Filtro Premium V3", "v3_aprovado"),
                ]:
                    aprovados = base_comparador_v3[
                        base_comparador_v3[coluna_filtro]
                    ]
                    concluidos = aprovados[
                        aprovados["janela_10_concluida"]
                    ]
                    gols = int(concluidos["gol_10"].sum())
                    resumo_v3.append({
                        "Filtro": nome_filtro,
                        "Sinais aprovados": len(aprovados),
                        "Janelas concluídas": len(concluidos),
                        "Gols em 10 min": gols,
                        "Gol em 10 min (%)": round(
                            gols / len(concluidos) * 100, 1
                        ) if len(concluidos) else None,
                    })
                st.dataframe(
                    pd.DataFrame(resumo_v3),
                    width="stretch",
                    hide_index=True,
                )

                evitados_v3 = base_comparador_v3[
                    base_comparador_v3["v1_aprovado"]
                    & ~base_comparador_v3["v3_aprovado"]
                ]
                evitados_v3_concluidos = evitados_v3[
                    evitados_v3["janela_10_concluida"]
                ]
                gols_perdidos_v3 = int(
                    evitados_v3_concluidos["gol_10"].sum()
                )
                v31, v32, v33 = st.columns(3)
                v31.metric("Alertas que o V3 evitaria", len(evitados_v3))
                v32.metric(
                    "Evitados já concluídos", len(evitados_v3_concluidos)
                )
                v33.metric("Gols que o V3 perderia", gols_perdidos_v3)

            enviados_concluidos_10 = int((
                df_auditoria["decisao"].eq("✅ ENVIADO")
                & concluidos_10
            ).sum())
            meta_validacao = 50
            faltam_validacao = max(
                0, meta_validacao - enviados_concluidos_10
            )
            progresso_validacao = min(
                1.0, enviados_concluidos_10 / meta_validacao
            )
            if enviados_concluidos_10 < 25:
                maturidade = "AMOSTRA INICIAL"
            elif enviados_concluidos_10 < meta_validacao:
                maturidade = "EM VALIDAÇÃO"
            else:
                maturidade = "AMOSTRA MÍNIMA ATINGIDA"
            st.write("#### Maturidade da validação")
            st.progress(progresso_validacao)
            st.caption(
                f"{maturidade}: {enviados_concluidos_10} de "
                f"{meta_validacao} alertas enviados concluíram a janela de "
                f"10 minutos. Faltam {faltam_validacao}."
            )

            st.write("### ⏱️ Desempenho por faixa de minuto")
            st.caption(
                "Mostra em quais momentos da partida os alertas enviados "
                "tiveram gol nos 10 minutos seguintes. O V2 aparece apenas "
                "como comparação silenciosa."
            )
            auditoria_minutos = df_auditoria.copy()
            auditoria_minutos["minuto_num"] = pd.to_numeric(
                auditoria_minutos["minuto"], errors="coerce"
            )
            auditoria_minutos["Faixa"] = pd.cut(
                auditoria_minutos["minuto_num"],
                bins=[0, 30, 45, 60, 75, 90, 200],
                labels=[
                    "1–30", "31–45", "46–60",
                    "61–75", "76–90", "90+",
                ],
                include_lowest=True,
            )
            resumo_minutos = []
            for faixa in auditoria_minutos["Faixa"].cat.categories:
                grupo_faixa = auditoria_minutos[
                    auditoria_minutos["Faixa"].eq(faixa)
                ]
                enviados_faixa = grupo_faixa[
                    grupo_faixa["decisao"].eq("✅ ENVIADO")
                ]
                concluidos_faixa = enviados_faixa[
                    ~enviados_faixa["resultado_10_min"].eq("⏳ SEM JANELA")
                ]
                gols_faixa = int(
                    concluidos_faixa["resultado_10_min"].eq("🟢 GOL").sum()
                )
                v2_faixa = int(
                    grupo_faixa["elegivel_v2_sombra"]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .str.upper()
                    .eq("SIM")
                    .sum()
                )
                resumo_minutos.append({
                    "Faixa de minuto": str(faixa),
                    "Casos auditados": len(grupo_faixa),
                    "Enviados V1": len(enviados_faixa),
                    "Janelas concluídas": len(concluidos_faixa),
                    "Gols em 10 min": gols_faixa,
                    "Gol em 10 min (%)": round(
                        gols_faixa / len(concluidos_faixa) * 100, 1
                    ) if len(concluidos_faixa) else None,
                    "Aprovados V2": v2_faixa,
                })
            df_resumo_minutos = pd.DataFrame(resumo_minutos)
            st.dataframe(
                df_resumo_minutos,
                width="stretch",
                hide_index=True,
            )

            faixas_maduras = df_resumo_minutos[
                df_resumo_minutos["Janelas concluídas"].ge(5)
                & df_resumo_minutos["Gol em 10 min (%)"].notna()
            ]
            if faixas_maduras.empty:
                st.info(
                    "Ainda não há uma faixa com pelo menos 5 alertas "
                    "concluídos. O painel evitará apontar um melhor período "
                    "antes de existir uma amostra mínima."
                )
            else:
                melhor_faixa = faixas_maduras.sort_values(
                    ["Gol em 10 min (%)", "Janelas concluídas"],
                    ascending=False,
                ).iloc[0]
                st.info(
                    f"Melhor faixa provisória: {melhor_faixa['Faixa de minuto']} "
                    f"com {melhor_faixa['Gol em 10 min (%)']:.1f}% de gols "
                    f"em {int(melhor_faixa['Janelas concluídas'])} janelas "
                    "concluídas. Resultado ainda experimental."
                )

            st.write("### 🏟️ Desempenho dos alertas por liga")
            st.caption(
                "Este quadro mede gols após os alertas enviados. Ele é "
                "diferente do ranking técnico, que avalia somente a qualidade "
                "e a continuidade dos dados fornecidos pela API."
            )
            enviados_por_liga = df_auditoria[
                df_auditoria["decisao"].eq("✅ ENVIADO")
            ].copy()
            enviados_por_liga["liga_analise"] = (
                enviados_por_liga["liga"]
                .fillna("")
                .astype(str)
                .str.strip()
                .replace({"": "SEM LIGA", "nan": "SEM LIGA"})
            )
            resumo_ligas_resultado = []
            for liga_nome, grupo_liga in enviados_por_liga.groupby(
                "liga_analise"
            ):
                concluidos_liga = grupo_liga[
                    ~grupo_liga["resultado_10_min"].eq("⏳ SEM JANELA")
                ]
                gols_liga = int(
                    concluidos_liga["resultado_10_min"].eq("🟢 GOL").sum()
                )
                quantidade_concluida = len(concluidos_liga)
                if quantidade_concluida < 5:
                    status_amostra = "AMOSTRA INICIAL"
                elif quantidade_concluida < 10:
                    status_amostra = "EM VALIDAÇÃO"
                else:
                    status_amostra = "AMOSTRA COMPARÁVEL"
                resumo_ligas_resultado.append({
                    "Liga": liga_nome,
                    "Enviados V1": len(grupo_liga),
                    "Janelas concluídas": quantidade_concluida,
                    "Gols em 10 min": gols_liga,
                    "Gol em 10 min (%)": round(
                        gols_liga / quantidade_concluida * 100, 1
                    ) if quantidade_concluida else None,
                    "Maturidade": status_amostra,
                })

            if not resumo_ligas_resultado:
                st.info(
                    "Ainda não existem alertas enviados com liga identificada."
                )
            else:
                df_resultado_ligas = pd.DataFrame(
                    resumo_ligas_resultado
                ).sort_values(
                    ["Janelas concluídas", "Gol em 10 min (%)", "Enviados V1"],
                    ascending=[False, False, False],
                    na_position="last",
                )
                st.dataframe(
                    df_resultado_ligas,
                    width="stretch",
                    hide_index=True,
                )
                ligas_maduras_resultado = df_resultado_ligas[
                    df_resultado_ligas["Janelas concluídas"].ge(5)
                    & df_resultado_ligas["Gol em 10 min (%)"].notna()
                ]
                if ligas_maduras_resultado.empty:
                    st.info(
                        "Nenhuma liga possui ainda 5 alertas concluídos. "
                        "O sistema aguardará essa amostra antes de destacar "
                        "um campeonato."
                    )
                else:
                    melhor_liga_resultado = ligas_maduras_resultado.sort_values(
                        ["Gol em 10 min (%)", "Janelas concluídas"],
                        ascending=False,
                    ).iloc[0]
                    st.info(
                        f"Melhor liga provisória: "
                        f"{melhor_liga_resultado['Liga']} com "
                        f"{melhor_liga_resultado['Gol em 10 min (%)']:.1f}% "
                        f"de gols em "
                        f"{int(melhor_liga_resultado['Janelas concluídas'])} "
                        "janelas concluídas. Resultado ainda experimental."
                    )

            st.write("### ⚽ Quem marcou depois do alerta?")
            st.caption(
                "Considera somente alertas realmente enviados e cuja "
                "janela de 10 minutos já possui identificação do resultado. "
                "Assim, um gol do adversário não é contado como acerto do "
                "time destacado pelo sistema."
            )
            enviados_atribuicao = df_auditoria[
                df_auditoria["decisao"].eq("✅ ENVIADO")
            ].copy()
            enviados_atribuicao["resultado_atribuido"] = (
                enviados_atribuicao["resultado_gol"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.upper()
            )
            resultados_concluidos = enviados_atribuicao[
                enviados_atribuicao["resultado_atribuido"].isin([
                    "TIME_DESTAQUE", "ADVERSARIO", "SEM_GOL",
                ])
            ].copy()

            gols_destaque = int(
                resultados_concluidos["resultado_atribuido"]
                .eq("TIME_DESTAQUE")
                .sum()
            )
            gols_adversario = int(
                resultados_concluidos["resultado_atribuido"]
                .eq("ADVERSARIO")
                .sum()
            )
            sem_gol_atribuido = int(
                resultados_concluidos["resultado_atribuido"]
                .eq("SEM_GOL")
                .sum()
            )
            total_atribuido = len(resultados_concluidos)
            total_gols_atribuidos = gols_destaque + gols_adversario

            q1, q2, q3, q4 = st.columns(4)
            q1.metric("Janelas identificadas", total_atribuido)
            q2.metric("Gol do time destacado", gols_destaque)
            q3.metric("Gol do adversário", gols_adversario)
            q4.metric("Nenhum gol", sem_gol_atribuido)

            resumo_autoria_gol = pd.DataFrame([
                {
                    "Resultado em até 10 min": "🟢 TIME DESTACADO",
                    "Casos": gols_destaque,
                    "Percentual das janelas (%)": round(
                        gols_destaque / total_atribuido * 100, 1
                    ) if total_atribuido else None,
                },
                {
                    "Resultado em até 10 min": "🔴 ADVERSÁRIO",
                    "Casos": gols_adversario,
                    "Percentual das janelas (%)": round(
                        gols_adversario / total_atribuido * 100, 1
                    ) if total_atribuido else None,
                },
                {
                    "Resultado em até 10 min": "⚪ NENHUM GOL",
                    "Casos": sem_gol_atribuido,
                    "Percentual das janelas (%)": round(
                        sem_gol_atribuido / total_atribuido * 100, 1
                    ) if total_atribuido else None,
                },
            ])
            st.dataframe(
                resumo_autoria_gol,
                width="stretch",
                hide_index=True,
            )

            if total_atribuido == 0:
                st.info(
                    "Ainda não existem alertas enviados com autoria do gol "
                    "concluída. Os novos registros preencherão este quadro "
                    "automaticamente."
                )
            elif total_gols_atribuidos:
                acerto_autoria = round(
                    gols_destaque / total_gols_atribuidos * 100, 1
                )
                st.info(
                    f"Quando houve gol, o time destacado marcou em "
                    f"{acerto_autoria:.1f}% dos casos "
                    f"({gols_destaque} de {total_gols_atribuidos}). "
                    "Esse indicador mede a direção do sinal, não lucro nem "
                    "garantia de aposta."
                )
            else:
                st.info(
                    "As janelas identificadas ainda não tiveram gol. "
                    "Continue a coleta antes de avaliar a direção dos sinais."
                )

            st.write("### 🔬 Acertos x alertas sem gol")
            st.caption(
                "Compara os dados existentes no momento do alerta. As "
                "diferenças são apenas pistas provisórias e não mudam o "
                "filtro automaticamente."
            )
            base_comparacao_resultado = resultados_concluidos[
                resultados_concluidos["resultado_atribuido"].isin([
                    "TIME_DESTAQUE", "SEM_GOL",
                ])
            ].copy()

            indicadores_comparacao = [
                ("Minuto do alerta", "minuto"),
                ("Índice de destaque", "indice_destaque"),
                ("DNA score", "dna_score"),
                ("Novos chutes no gol", "novos_chutes_gol"),
                ("Novos escanteios", "novos_escanteios"),
                ("Novas finalizações", "novas_finalizacoes"),
            ]
            linhas_comparacao = []
            grupo_acerto = base_comparacao_resultado[
                base_comparacao_resultado["resultado_atribuido"]
                .eq("TIME_DESTAQUE")
            ]
            grupo_sem_gol = base_comparacao_resultado[
                base_comparacao_resultado["resultado_atribuido"]
                .eq("SEM_GOL")
            ]
            for nome_indicador, coluna_indicador in indicadores_comparacao:
                valores_acerto = pd.to_numeric(
                    grupo_acerto[coluna_indicador], errors="coerce"
                ).dropna()
                valores_sem_gol = pd.to_numeric(
                    grupo_sem_gol[coluna_indicador], errors="coerce"
                ).dropna()
                media_acerto = (
                    round(float(valores_acerto.mean()), 1)
                    if not valores_acerto.empty else None
                )
                media_sem_gol = (
                    round(float(valores_sem_gol.mean()), 1)
                    if not valores_sem_gol.empty else None
                )
                diferenca_media = (
                    round(media_acerto - media_sem_gol, 1)
                    if media_acerto is not None
                    and media_sem_gol is not None
                    else None
                )
                linhas_comparacao.append({
                    "Indicador no alerta": nome_indicador,
                    "Média com gol do destaque": media_acerto,
                    "Casos válidos com gol": len(valores_acerto),
                    "Média sem gol": media_sem_gol,
                    "Casos válidos sem gol": len(valores_sem_gol),
                    "Diferença": diferenca_media,
                })

            st.dataframe(
                pd.DataFrame(linhas_comparacao),
                width="stretch",
                hide_index=True,
            )
            if len(grupo_acerto) < 5:
                st.warning(
                    f"Há somente {len(grupo_acerto)} acerto(s) com autoria "
                    "identificada. Ainda é cedo para transformar qualquer "
                    "diferença desta tabela em uma nova regra."
                )
            else:
                st.info(
                    "A amostra já permite observar padrões preliminares, mas "
                    "a decisão sobre novos limites deve aguardar a meta geral "
                    "de validação."
                )
            if int(concluidos_10.sum()) < 10:
                st.warning(
                    "A amostra concluída ainda é pequena. Os percentuais são "
                    "experimentais e não devem ser interpretados como garantia."
                )

            st.write("### 🧬 Resultado por tipo de DNA")
            resumo_dna_auditoria = []
            for dna_nome, grupo in df_auditoria.groupby(
                df_auditoria["dna_pressao"].fillna("SEM CLASSIFICAÇÃO")
            ):
                validos = ~grupo["resultado_10_min"].eq("⏳ SEM JANELA")
                gols_dna = grupo["resultado_10_min"].eq("🟢 GOL").sum()
                resumo_dna_auditoria.append({
                    "DNA": dna_nome,
                    "Sinais": len(grupo),
                    "Janelas concluídas": int(validos.sum()),
                    "Gols em 10 min": int(gols_dna),
                    "Gol em 10 min (%)": round(
                        gols_dna / validos.sum() * 100, 1
                    ) if validos.any() else None,
                })
            st.dataframe(
                pd.DataFrame(resumo_dna_auditoria).sort_values(
                    ["Janelas concluídas", "Gol em 10 min (%)"],
                    ascending=False,
                ),
                width="stretch",
                hide_index=True,
            )

            curvas_validas = df_auditoria[
                ~df_auditoria["curva_pressao"].fillna("").astype(str).str.lower().isin(
                    ["", "nan", "none", "iniciada"]
                )
            ]
            st.write("### 📈 Curva de Pressão")
            if curvas_validas.empty:
                st.info(
                    "As curvas aparecerão quando o rastreador concluir a "
                    "primeira releitura de 5 minutos."
                )
            else:
                resumo_curvas = (
                    curvas_validas["curva_pressao"]
                    .value_counts()
                    .rename_axis("Evolução")
                    .reset_index(name="Casos")
                )
                st.dataframe(resumo_curvas, width="stretch", hide_index=True)

            filtro_decisao = st.selectbox(
                "Mostrar decisões",
                ["TODAS", "✅ ENVIADO", "🛡️ BLOQUEADO", "👻 MODO SOMBRA"],
                key="filtro_decisao_auditoria",
            )
            tabela_auditoria = df_auditoria.copy()
            if filtro_decisao != "TODAS":
                tabela_auditoria = tabela_auditoria[
                    tabela_auditoria["decisao"].eq(filtro_decisao)
                ]
            tabela_auditoria["data_ordem"] = pd.to_datetime(
                tabela_auditoria["data_hora"], errors="coerce"
            )
            tabela_auditoria = tabela_auditoria.sort_values(
                "data_ordem", ascending=False
            )
            colunas_auditoria = [
                "data_hora", "jogo", "liga", "minuto", "placar",
                "time_destaque", "indice_destaque", "dna_pressao",
                "dna_score", "novos_chutes_gol", "novos_escanteios",
                "novas_finalizacoes", "elegivel_v2_sombra",
                "motivo_v2_sombra", "elegivel_v3_sombra",
                "motivo_v3_sombra", "decisao", "explicacao",
                "etapa_confirmacao", "curva_pressao", "variacao_indice",
                "resultado_5_min", "resultado_10_min",
                "resultado_gol", "time_gol",
                "gol_time_destaque_5_min", "gol_time_destaque_10_min",
                "origem_registro",
            ]
            st.dataframe(
                tabela_auditoria[colunas_auditoria],
                width="stretch",
                hide_index=True,
            )
            st.download_button(
                "⬇️ Baixar auditoria completa",
                data=df_auditoria.to_csv(index=False).encode("utf-8-sig"),
                file_name="auditoria_sinais.csv",
                mime="text/csv",
            )
