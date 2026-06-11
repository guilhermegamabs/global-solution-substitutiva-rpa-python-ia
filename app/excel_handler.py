import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from app.logger_setup import getLogger

log = getLogger(__name__)

def lerPlanilha(entrada):
    if not entrada.exists():
        raise FileNotFoundError(f"Planilha nao encontrada: {entrada}")

    df = pd.read_excel(entrada, sheet_name=0)
    log.info("Planilha lida: %d linhas, colunas=%s", len(df), list(df.columns))
    
    return df

def gerarIndicadores(df, consolidadoCsv):
    kpis = {
        "totalSatelites": int(len(df)),
        "operacionais": int((df["status"] == "OPERACIONAL").sum()) if "status" in df else 0,
        "manutencao": int((df["status"] == "MANUTENCAO").sum()) if "status" in df else 0,
        "inativos": int((df["status"] == "INATIVO").sum()) if "status" in df else 0,
    }

    if consolidadoCsv and consolidadoCsv.exists():
        consolidado = pd.read_csv(consolidadoCsv)
        merged = df.merge(consolidado, left_on="id", right_on="satelite_id", how="left")
        kpis["totalAnomalias"] = int(merged["anomalias"].fillna(0).sum())
        kpis["satelitesCriticos"] = int((merged["criticidade"] == "CRITICO").sum())
    else:
        merged = df.copy()
        kpis["totalAnomalias"] = 0
        kpis["satelitesCriticos"] = 0

    return {"kpis": kpis, "detalhe": merged}

def gravarPlanilha(saida, dados):
    kpis = dados["kpis"]
    detalhe = dados["detalhe"]

    with pd.ExcelWriter(saida, engine="openpyxl") as writer:
        pd.DataFrame(
            [{"indicador": k, "valor": v} for k, v in kpis.items()]
        ).to_excel(writer, sheet_name="KPIs", index=False)
        detalhe.to_excel(writer, sheet_name="Detalhe", index=False)

    formatarPlanilha(saida)
    log.info("Planilha de indicadores gerada: %s", saida)

    return saida

def formatarPlanilha(path):
    wb = load_workbook(path)
    headerFill = PatternFill("solid", fgColor="1F4E78")
    headerFont = Font(bold=True, color="FFFFFF")

    for ws in wb.worksheets:
        for cell in ws[1]:
            cell.fill = headerFill
            cell.font = headerFont
            cell.alignment = Alignment(horizontal="center")

        for colIdx, colCells in enumerate(ws.columns, start=1):
            largura = max(
                (len(str(c.value)) for c in colCells if c.value is not None),
                default=10,
            )

            ws.column_dimensions[get_column_letter(colIdx)].width = min(largura + 2, 40)

        cabecalho = [c.value for c in ws[1]]

        if "criticidade" in cabecalho:
            colCrit = cabecalho.index("criticidade") + 1
            for row in ws.iter_rows(min_row=2, min_col=colCrit, max_col=colCrit):
                for c in row:
                    if c.value == "CRITICO":
                        c.fill = PatternFill("solid", fgColor="E06666")
                        c.font = Font(bold=True, color="FFFFFF")
                    elif c.value == "ATENCAO":
                        c.fill = PatternFill("solid", fgColor="FFD966")

    wb.save(path)

def executar(entrada, saida, consolidadoCsv=None):
    try:
        df = lerPlanilha(entrada)
        dados = gerarIndicadores(df, consolidadoCsv)
        gravarPlanilha(saida, dados)

        return {"ok": True, "kpis": dados["kpis"], "arquivo": str(saida)}

    except Exception as e:
        log.exception("Falha excelHandler: %s", e)
        return {"ok": False, "erro": str(e)}
