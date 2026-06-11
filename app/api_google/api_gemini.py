import json
from datetime import datetime

from google import genai

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.logger_setup import getLogger

log = getLogger(__name__)


def disponivel():
    return bool(GEMINI_API_KEY)


def obterCliente():
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY nao configurada no .env")
    return genai.Client(api_key=GEMINI_API_KEY)


def montarPrompt(resultados):
    return f"""
    Você é um analista do Centro de Controle de Missão de uma frota de satélites aeroespaciais.
    Recebeu os resultados de um pipeline RPA executado em `{datetime.now().isoformat(timespec='seconds')}`.
    Analise os dados abaixo e produza um relatório executivo em português do Brasil para enviar por e-mail aos gestores.
    
    ### Dados do Pipeline:
    
    **[1] Monitoramento de processos do sistema operacional:**
    `{json.dumps(resultados.get('tasks', {}), indent=2, ensure_ascii=False)}`
    
    **[2] Processamento de telemetria dos satélites:**
    `{json.dumps(resultados.get('telemetria', {}), indent=2, ensure_ascii=False)}`
    
    **[3] Indicadores consolidados da planilha Excel:**
    `{json.dumps(resultados.get('excel', {}), indent=2, ensure_ascii=False)}`
    
    ---
    
    ### Estruture sua resposta nas seguintes seções:
    * **Sumário Executivo** (3 a 5 linhas)
    * **Estado da Frota** (destaque satélites críticos e KPIs principais)
    * **Anomalias e Riscos** (interpretação das anomalias térmicas e energéticas)
    * **Recomendações Operacionais** (ações priorizadas)
    * **Observações do RPA** (saúde do pipeline e do SO)
    
    > **Diretrizes:** Use linguagem técnica, porém clara. Não invente números que não estejam nos dados. Máximo de 500 palavras. Não utilize markdown na resposta.
"""


def analisar(resultados):
    if not disponivel():
        log.warning("Gemini indisponivel (sem API key) — usando fallback")
        return None
    try:
        cliente = obterCliente()
        prompt = montarPrompt(resultados)
        resp = cliente.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        texto = resp.text or ""
        log.info("Analise Gemini gerada (%d chars, modelo=%s)", len(texto), GEMINI_MODEL)
        return texto
    except Exception as e:
        log.exception("Falha Gemini: %s", e)
        return None


def gerarAssunto(resultados):
    if not disponivel():
        return f"[RPA-CCM] Relatorio {datetime.now():%Y-%m-%d %H:%M}"
    try:
        cliente = obterCliente()
        prompt = (
            "Gere um assunto de e-mail curto (max 80 chars) em portugues do Brasil "
            "para um relatorio do Centro de Controle de Missao com estes dados:\n"
            f"{json.dumps(resultados, indent=2, ensure_ascii=False, default=str)}\n\n"
            "Responda APENAS com o assunto, sem aspas, sem prefixos, sem explicacoes."
        )
        resp = cliente.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        assunto = (resp.text or "").strip().replace("\n", " ")[:120]
        if not assunto:
            return f"[RPA-CCM] Relatorio {datetime.now():%Y-%m-%d %H:%M}"
        return assunto
    except Exception as e:
        log.exception("Falha Gemini ao gerar assunto: %s", e)
        return f"[RPA-CCM] Relatorio {datetime.now():%Y-%m-%d %H:%M}"
