import base64
import email
import re
from email.message import EmailMessage
from datetime import datetime
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import (
    OAUTH_CLIENT_FILE, OAUTH_TOKEN_FILE, EMAIL_TO,
    GMAIL_SCOPES, EMAIL_SIMULADO, OUTPUT_DIR,
)
from app.logger_setup import getLogger

log = getLogger(__name__)

CAIXA_SIM = OUTPUT_DIR / "caixa_postal_simulada"
CAIXA_SIM.mkdir(exist_ok=True)
ENVIADOS_SIM = OUTPUT_DIR / "emails_enviados_simulados"
ENVIADOS_SIM.mkdir(exist_ok=True)


def sanitizar(texto):
    return re.sub(r'[\\/:*?"<>|]', "_", texto).replace(" ", "_")


def modoSimulado():
    return EMAIL_SIMULADO or not Path(OAUTH_CLIENT_FILE).exists()


def carregarCredenciais():
    tokenPath = Path(OAUTH_TOKEN_FILE)
    creds = None
    if tokenPath.exists():
        creds = Credentials.from_authorized_user_file(str(tokenPath), GMAIL_SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tokenPath.write_text(creds.to_json(), encoding="utf-8")
        return creds
    if not Path(OAUTH_CLIENT_FILE).exists():
        raise FileNotFoundError(f"OAuth client nao encontrado: {OAUTH_CLIENT_FILE}")
    flow = InstalledAppFlow.from_client_secrets_file(OAUTH_CLIENT_FILE, GMAIL_SCOPES)
    creds = flow.run_local_server(port=0)
    tokenPath.write_text(creds.to_json(), encoding="utf-8")
    log.info("Token OAuth salvo em %s", tokenPath)
    return creds


def obterServicoGmail():
    creds = carregarCredenciais()
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def criarMensagem(destino, assunto, corpo, anexos=None):
    msg = EmailMessage()
    msg["From"] = "me"
    msg["To"] = destino
    msg["Subject"] = assunto
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg.set_content(corpo)
    for a in anexos or []:
        a = Path(a)
        if not a.exists():
            log.warning("Anexo inexistente: %s", a)
            continue
        msg.add_attachment(
            a.read_bytes(),
            maintype="application",
            subtype="octet-stream",
            filename=a.name,
        )
    return msg


def enviarEmail(assunto, corpo, anexos=None, destino=None):
    destino = destino or EMAIL_TO
    msg = criarMensagem(destino, assunto, corpo, anexos)

    if modoSimulado():
        nome = f"{datetime.now():%Y%m%d_%H%M%S}_{sanitizar(assunto[:30])}.eml"
        path = ENVIADOS_SIM / nome
        path.write_bytes(bytes(msg))
        log.info("[SIMULADO] E-mail gravado em %s", path)
        return True

    try:
        service = obterServicoGmail()
        raw = base64.urlsafe_b64encode(bytes(msg)).decode()
        service.users().messages().send(
            userId="me", body={"raw": raw}
        ).execute()
        log.info("E-mail enviado via Gmail API para %s — %s", destino, assunto)
        return True
    except HttpError as e:
        log.exception("Falha Gmail API: %s", e)
        return False
    except Exception as e:
        log.exception("Falha envio: %s", e)
        return False


def lerEmails(limite=5):
    if modoSimulado():
        msgs = []
        for f in sorted(CAIXA_SIM.glob("*.eml"))[-limite:]:
            try:
                m = email.message_from_bytes(f.read_bytes())
                payload = m.get_payload()
                preview = payload[:200] if isinstance(payload, str) else ""
                msgs.append({
                    "de": m.get("From", ""),
                    "assunto": m.get("Subject", ""),
                    "data": m.get("Date", ""),
                    "preview": preview,
                })
            except Exception as e:
                log.warning("Falha lendo %s: %s", f, e)
        log.info("[SIMULADO] %d e-mails lidos de %s", len(msgs), CAIXA_SIM)
        return msgs

    msgs = []
    try:
        service = obterServicoGmail()
        resp = service.users().messages().list(
            userId="me", maxResults=limite, labelIds=["INBOX"]
        ).execute()
        for ref in resp.get("messages", []):
            msg = service.users().messages().get(
                userId="me", id=ref["id"], format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            ).execute()
            headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
            msgs.append({
                "de": headers.get("From", ""),
                "assunto": headers.get("Subject", ""),
                "data": headers.get("Date", ""),
                "preview": msg.get("snippet", "")[:200],
            })
        log.info("%d e-mails lidos via Gmail API", len(msgs))
    except Exception as e:
        log.exception("Falha leitura Gmail API: %s", e)
    return msgs


def seedCaixaSimulada():
    if list(CAIXA_SIM.glob("*.eml")):
        return
    exemplos = [
        ("estacao-norte@ccm.local", "Telemetria 00h00 UTC",
         "Telemetria recebida sem anomalias."),
        ("oncall@ccm.local", "ALERTA bateria SAT-07",
         "Bateria do SAT-07 abaixo de 25%. Verificar."),
    ]
    for de, assunto, corpo in exemplos:
        m = EmailMessage()
        m["From"] = de
        m["To"] = EMAIL_TO or "rpa@ccm.local"
        m["Subject"] = assunto
        m["Date"] = email.utils.formatdate(localtime=True)
        m.set_content(corpo)
        path = CAIXA_SIM / f"{sanitizar(assunto)}.eml"
        path.write_bytes(bytes(m))


def executar(assunto, corpo, anexos=None):
    seedCaixaSimulada()
    try:
        recebidos = lerEmails(5)
        enviado = enviarEmail(assunto, corpo, anexos)
        return {
            "ok": enviado,
            "recebidos": len(recebidos),
            "assuntos": [r["assunto"] for r in recebidos],
            "simulado": modoSimulado(),
        }
    except Exception as e:
        log.exception("Falha api_gmail: %s", e)
        return {"ok": False, "erro": str(e)}
