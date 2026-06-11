import csv
import random
from datetime import datetime, timedelta

import pandas as pd

from app.config import DATA_DIR, TELEMETRY_INPUT, EXCEL_INPUT
from app.logger_setup import getLogger

log = getLogger(__name__)

SATELITES = [f"SAT-{i:02d}" for i in range(1, 13)]
STATUS_EQUIP = ["NOMINAL", "DEGRADADO", "FALHA"]

def gerarTelemetria(nLinhas=200_000):
    if TELEMETRY_INPUT.exists():
        log.info("Telemetria ja existe: %s", TELEMETRY_INPUT)
        return

    log.info("Gerando telemetria")

    rng = random.Random(42)

    inicio = datetime(2026, 1, 1)

    with open(TELEMETRY_INPUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["timestamp", "satelite_id", "temperatura_c",
                    "energia_pct", "lat", "lon", "alt_km", "status_equip"])

        for i in range(nLinhas):
            sat = rng.choice(SATELITES)
            ts = inicio + timedelta(seconds=i * 3)

            # Média / Desvio
            temp = rng.gauss(25, 20)

            # Anomalia Térmica
            if rng.random() < 0.01:
                temp = rng.choice([rng.uniform(80, 120), rng.uniform(-80, -50)])

            energia = rng.gauss(70, 15)

            # Anomalia Energética
            if rng.random() < 0.02:
                energia = rng.uniform(5, 19)

            energia = max(0, min(100, energia))

            w.writerow([
                ts.isoformat(),
                sat,
                round(temp, 2),
                round(energia, 2),
                round(rng.uniform(-90, 90), 4),
                round(rng.uniform(-180, 180), 4),
                round(rng.uniform(400, 36000), 1),
                rng.choices(STATUS_EQUIP, weights=[90, 8, 2])[0],
            ])

    log.info("Telemetria gerada: %s", TELEMETRY_INPUT)

def gerarExcel():
    if EXCEL_INPUT.exists():
        log.info("Planilha ja existe: %s", EXCEL_INPUT)
        return

    log.info("Gerando planilha de satelites")
    rng = random.Random(7)
    linhas = []

    for sat in SATELITES:
        linhas.append({
            "id": sat,
            "nome": f"Satélite {sat[-2:]}",
            "missao": rng.choice(["Climática", "Comunicação", "Observação"]),
            "lancamento": rng.choice(["2018-05-12", "2020-09-03", "2022-11-21", "2024-02-08"]),
            "status": rng.choices(
                ["OPERACIONAL", "MANUTENÇÃO", "INATIVO"], weights=[80, 15, 5]
            )[0],
            "orbita_km": rng.choice([550, 800, 1200, 35786]),
        })

    pd.DataFrame(linhas).to_excel(EXCEL_INPUT, index=False, sheet_name="Satelites")
    log.info("Planilha gerada: %s", EXCEL_INPUT)

if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    gerarTelemetria()
    gerarExcel()
