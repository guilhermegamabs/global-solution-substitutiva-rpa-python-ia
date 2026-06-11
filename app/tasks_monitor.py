import csv
from datetime import datetime

import psutil

from app.logger_setup import getLogger

log = getLogger(__name__)

def coletarProcessos(topN=30):
    for p in psutil.process_iter(["pid", "name", "username"]):
        try:
            p.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    psutil.cpu_percent(interval=0.5)

    procs = []
    for p in psutil.process_iter(["pid", "name", "username"]):
        try:
            info = p.info
            cpu = p.cpu_percent(None)
            memMb = p.memory_info().rss / (1024 * 1024)
            procs.append({
                "pid": info["pid"],
                "nome": info["name"] or "desconhecido",
                "usuario": info["username"] or "n/a",
                "cpuPct": round(cpu, 2),
                "memoriaMb": round(memMb, 2),
                "status": p.status(),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    procs.sort(key=lambda x: x["memoriaMb"], reverse=True)
    return procs[:topN]


def gravarRelatorio(saida, processos):
    timestamp = datetime.now().isoformat(timespec="seconds")
    cpuTotal = psutil.cpu_percent(interval=0.3)
    mem = psutil.virtual_memory()

    with open(saida, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Relatório de Tasks", timestamp])
        writer.writerow(["CPU global %", cpuTotal])
        writer.writerow(["Memoria total MB", round(mem.total / 1024 / 1024, 2)])
        writer.writerow(["Memoria usada %", mem.percent])
        writer.writerow([])
        writer.writerow(["pid", "nome", "usuario", "cpuPct", "memoriaMb", "status"])
        for p in processos:
            writer.writerow([p["pid"], p["nome"], p["usuario"],
                             p["cpuPct"], p["memoriaMb"], p["status"]])
    log.info("Relatório de tasks gravado em %s", saida)
    return saida


def executar(saida):
    try:
        procs = coletarProcessos()
        gravarRelatorio(saida, procs)
        return {
            "ok": True,
            "totalProcessos": len(procs),
            "topProcesso": procs[0]["nome"] if procs else None,
            "arquivo": str(saida),
        }
    except Exception as e:
        log.exception("Falha em tasksMonitor: %s", e)
        return {"ok": False, "erro": str(e)}
