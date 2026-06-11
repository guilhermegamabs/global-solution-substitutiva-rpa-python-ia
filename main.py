import json
from datetime import datetime

from app import gerar_dados_exemplo, tasks_monitor, telemetry_processor, excel_handler
from app.api_google import api_gmail, api_gemini
from app.config import (TASKS_REPORT, TELEMETRY_INPUT, TELEMETRY_OUTPUT, EXCEL_INPUT, EXCEL_OUTPUT,)
from app.logger_setup import getLogger

log = getLogger("main")


def montarCorpoFallback(resultados):
    linhas = [
        "Relatorio RPA - Centro de Controle de Missao",
        f"Execucao: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "1) Monitoramento do SO:",
        json.dumps(resultados["tasks"], indent=2, ensure_ascii=False),
        "",
        "2) Processamento de telemetria:",
        json.dumps(resultados["telemetria"], indent=2, ensure_ascii=False),
        "",
        "3) Indicadores Excel:",
        json.dumps(resultados["excel"], indent=2, ensure_ascii=False),
    ]
    return "\n".join(linhas)


def montarCorpo(resultados):
    analise = api_gemini.analisar(resultados)
    rodape = (
        "\n\n---\n"
        f"Relatorio gerado automaticamente em {datetime.now().isoformat(timespec='seconds')}\n"
        "Anexos: tasks_sistema.csv, telemetria_consolidada.csv, indicadores_satelites.xlsx\n"
        "Pipeline RPA + analise por Gemini"
    )
    if analise:
        return analise + rodape
    return montarCorpoFallback(resultados) + rodape


def main():
    log.info("INICIO")

    gerar_dados_exemplo.gerarTelemetria()
    gerar_dados_exemplo.gerarExcel()

    resultados = {}

    log.info("[1/5] Tasks do SO")
    resultados["tasks"] = tasks_monitor.executar(TASKS_REPORT)

    log.info("[2/5] Processando telemetria")
    resultados["telemetria"] = telemetry_processor.executar(
        TELEMETRY_INPUT, TELEMETRY_OUTPUT
    )

    log.info("[3/5] Gerando planilha de indicadores")
    resultados["excel"] = excel_handler.executar(
        EXCEL_INPUT, EXCEL_OUTPUT,
        consolidadoCsv=TELEMETRY_OUTPUT if resultados["telemetria"].get("ok") else None,
    )

    log.info("[4/5] Gerando analise com Gemini")
    corpo = montarCorpo(resultados)
    assunto = api_gemini.gerarAssunto(resultados)

    log.info("[5/5] Enviando relatorio por e-mail")
    anexos = [p for p in (TASKS_REPORT, TELEMETRY_OUTPUT, EXCEL_OUTPUT) if p.exists()]
    resultados["email"] = api_gmail.executar(
        assunto=assunto,
        corpo=corpo,
        anexos=anexos,
    )

    log.info("=== Fim do pipeline ===")
    print("\n========= RESUMO =========")
    print(json.dumps(resultados, indent=2, ensure_ascii=False, default=str))
    print("\n========= ASSUNTO =========")
    print(assunto)
    print("\n========= CORPO =========")
    print(corpo)
    return 0 if all(r.get("ok") for r in resultados.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
