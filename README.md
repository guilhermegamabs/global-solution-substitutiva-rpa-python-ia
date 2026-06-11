# RPA - Centro de Controle de Missao

```
sub-gs-rpa/
├── main.py
├── requirements.txt
├── .env.example
├── credenciais/
│   └── ti-automacoes-193051b927d3.json
└── app/
    ├── config.py
    ├── logger_setup.py
    ├── gerar_dados_exemplo.py
    ├── tasks_monitor.py
    ├── telemetry_processor.py
    ├── excel_handler.py
    └── api_google/
        └── api_gmail.py
```

## Funcoes (PascalCase, sem underscore, sem type hints)

| Modulo | Funcoes |
|--------|---------|
| `app/tasks_monitor.py` | `ColetarProcessos`, `GravarRelatorio`, `Executar` |
| `app/telemetry_processor.py` | `Processar`, `Executar` |
| `app/excel_handler.py` | `LerPlanilha`, `GerarIndicadores`, `GravarPlanilha`, `FormatarPlanilha`, `Executar` |
| `app/api_google/api_gmail.py` | `Sanitizar`, `ModoSimulado`, `ObterServicoGmail`, `CriarMensagem`, `EnviarEmail`, `LerEmails`, `SeedCaixaSimulada`, `Executar` |
| `app/gerar_dados_exemplo.py` | `GerarTelemetria`, `GerarExcel` |
| `app/logger_setup.py` | `GetLogger` |
| `main.py` | `MontarCorpo`, `Main` |

## Gmail API com Service Account

- Credencial: `credenciais/ti-automacoes-193051b927d3.json`
- Domain-wide Delegation habilitada no Workspace Admin
- Escopos: `gmail.send`, `gmail.readonly`
- Subject delegado: `DELEGATED_USER` no `.env`
- Sem credencial OU `EMAIL_SIMULADO=1` -> grava `.eml` em `output/emails_enviados_simulados/`

## Execucao

```powershell
pip install -r requirements.txt
copy .env.example .env
python main.py
```

## Saidas

- `output/tasks_sistema.csv`
- `output/telemetria_consolidada.csv`
- `output/indicadores_satelites.xlsx`
- `logs/rpa.log`

## Criterios

| Criterio | Pts | Arquivo |
|----------|-----|---------|
| Tasks SO | 2,0 | `app/tasks_monitor.py` |
| E-mails (Gmail API + SA) | 2,0 | `app/api_google/api_gmail.py` |
| Arquivos grandes | 2,0 | `app/telemetry_processor.py` |
| Excel | 2,0 | `app/excel_handler.py` |
| Organizacao/erros/docs | 2,0 | estrutura modular + logger + README |
