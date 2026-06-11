import pandas as pd

from app.config import CHUNK_SIZE, TEMP_MAX, TEMP_MIN, ENERGIA_MIN
from app.logger_setup import getLogger

log = getLogger(__name__)


def processar(entrada, saida):
    if not entrada.exists():
        raise FileNotFoundError(f"Arquivo de telemetria não encontrado: {entrada}")

    agregados = {}
    totalLinhas = 0
    totalAnomalias = 0

    log.info("Processando %s em chunks de %d", entrada, CHUNK_SIZE)

    for chunk in pd.read_csv(entrada, chunksize=CHUNK_SIZE):
        totalLinhas += len(chunk)

        # Anomalias
        chunk["anomaliaTemp"] = (
            (chunk["temperatura_c"] > TEMP_MAX) | (chunk["temperatura_c"] < TEMP_MIN)
        )
        chunk["anomaliaEnergia"] = chunk["energia_pct"] < ENERGIA_MIN
        chunk["anomalia"] = chunk["anomaliaTemp"] | chunk["anomaliaEnergia"]
        totalAnomalias += int(chunk["anomalia"].sum())

        # Por Satélite
        grouped = chunk.groupby("satelite_id").agg(
            registros=("timestamp", "count"),
            tempMedia=("temperatura_c", "mean"),
            tempMax=("temperatura_c", "max"),
            tempMin=("temperatura_c", "min"),
            energiaMedia=("energia_pct", "mean"),
            energiaMin=("energia_pct", "min"),
            anomalias=("anomalia", "sum"),
        )

        # Incremental
        for satId, row in grouped.iterrows():
            a = agregados.setdefault(satId, {
                "registros": 0, "somaTemp": 0.0, "tempMax": -1e9,
                "tempMin": 1e9, "somaEnergia": 0.0, "energiaMin": 1e9,
                "anomalias": 0,
            })
            n = int(row["registros"])
            a["somaTemp"] += float(row["tempMedia"]) * n
            a["somaEnergia"] += float(row["energiaMedia"]) * n
            a["registros"] += n
            a["tempMax"] = max(a["tempMax"], float(row["tempMax"]))
            a["tempMin"] = min(a["tempMin"], float(row["tempMin"]))
            a["energiaMin"] = min(a["energiaMin"], float(row["energiaMin"]))
            a["anomalias"] += int(row["anomalias"])

    linhas = []
    for sat, a in sorted(agregados.items()):
        linhas.append({
            "satelite_id": sat,
            "registros": a["registros"],
            "temp_media_c": round(a["somaTemp"] / a["registros"], 2),
            "temp_max_c": round(a["tempMax"], 2),
            "temp_min_c": round(a["tempMin"], 2),
            "energia_media_pct": round(a["somaEnergia"] / a["registros"], 2),
            "energia_min_pct": round(a["energiaMin"], 2),
            "anomalias": a["anomalias"],
            "criticidade": "CRITICO" if a["anomalias"] > 50 else
                           "ATENCAO" if a["anomalias"] > 0 else "OK",
        })

    pd.DataFrame(linhas).to_csv(saida, index=False, encoding="utf-8")
    log.info("Consolidado gerado: %s (%d sats, %d anomalias, %d linhas)",
             saida, len(linhas), totalAnomalias, totalLinhas)

    return {
        "ok": True,
        "linhasProcessadas": totalLinhas,
        "satelites": len(linhas),
        "anomalias": totalAnomalias,
        "arquivo": str(saida),
    }


def executar(entrada, saida):
    try:
        return processar(entrada, saida)
    except Exception as e:
        log.exception("Falha telemetryProcessor: %s", e)
        return {"ok": False, "erro": str(e)}
