import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"
CRED_DIR = BASE_DIR / "credenciais"

if not CRED_DIR.exists():
    CRED_DIR = BASE_DIR.parent / "credenciais"

for d in (DATA_DIR, OUTPUT_DIR, LOG_DIR):
    d.mkdir(exist_ok=True)

TELEMETRY_INPUT = DATA_DIR / "telemetria_satelites.csv"
TELEMETRY_OUTPUT = OUTPUT_DIR / "telemetria_consolidada.csv"
EXCEL_INPUT = DATA_DIR / "satelites.xlsx"
EXCEL_OUTPUT = OUTPUT_DIR / "indicadores_satelites.xlsx"
TASKS_REPORT = OUTPUT_DIR / "tasks_sistema.csv"

TEMP_MAX = 75.0
TEMP_MIN = -40.0
ENERGIA_MIN = 20.0
CHUNK_SIZE = 50_000

OAUTH_CLIENT_FILE = os.getenv(
    "OAUTH_CLIENT_FILE",
    str(CRED_DIR / "oauth_client.json"),
)

OAUTH_TOKEN_FILE = os.getenv(
    "OAUTH_TOKEN_FILE",
    str(CRED_DIR / "token.json"),
)

EMAIL_TO = os.getenv("EMAIL_TO", "")

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
]

EMAIL_SIMULADO = os.getenv("EMAIL_SIMULADO", "1") == "1"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
