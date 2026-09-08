"""
Purpose: Send the account-verification e-mail over real SMTP. The HTML body
         carries the 6-digit code and a one-click verification link, styled in
         the Bloom Watch palette (inline CSS -- e-mail clients strip <style>).
Inputs:  recipient address, first name, code, verification URL; SMTP_* settings.
Outputs: send_verification_email(...) -> None. Raises EmailSendError when SMTP is
         not configured, unreachable, or rejects the message -- the router turns
         it into a clean 503 with an actionable hint, never a stack trace.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger("bloomwatch.access.email")


class EmailSendError(RuntimeError):
    """SMTP is not configured, unreachable, or rejected the message."""


# Backwards-compatible alias (the service still imports this name).
SmtpNotConfigured = EmailSendError


_INK = "#12303f"
_ACCENT = "#2f6d5b"
_BG = "#eef3f2"
_CARD = "#ffffff"


def _html(nombre: str, code: str, link: str) -> str:
    return f"""\
<div style="margin:0;padding:24px;background:{_BG};font-family:Arial,Helvetica,sans-serif;color:{_INK}">
  <div style="max-width:520px;margin:0 auto;background:{_CARD};border:1px solid #d5e0dd;border-radius:14px;overflow:hidden">
    <div style="padding:20px 28px;border-bottom:1px solid #e4ecea">
      <span style="font-size:13px;letter-spacing:2px;color:{_ACCENT};font-weight:bold">BLOOM WATCH RD</span>
      <div style="font-size:12px;color:#6b7f7a;margin-top:2px">Módulo de visibilidad de cultivos</div>
    </div>
    <div style="padding:28px">
      <p style="margin:0 0 12px">Hola {nombre},</p>
      <p style="margin:0 0 20px;line-height:1.5">
        Gracias por registrarte. Confirmá tu correo para activar la cuenta.
      </p>
      <div style="text-align:center;margin:24px 0">
        <div style="font-size:12px;letter-spacing:2px;color:#6b7f7a">TU CÓDIGO</div>
        <div style="font-size:34px;letter-spacing:10px;font-weight:bold;color:{_INK};margin-top:6px">{code}</div>
      </div>
      <div style="text-align:center;margin:28px 0 8px">
        <a href="{link}" style="background:{_ACCENT};color:#fff;text-decoration:none;padding:12px 26px;border-radius:9px;font-weight:bold;display:inline-block">
          Confirmar mi correo
        </a>
      </div>
      <p style="margin:18px 0 0;font-size:12px;color:#6b7f7a;line-height:1.5">
        El código vence en unos minutos. Si no fuiste vos, ignorá este mensaje.
      </p>
    </div>
  </div>
</div>
"""


def _text(nombre: str, code: str, link: str) -> str:
    return (
        f"Hola {nombre},\n\n"
        f"Tu código de verificación de Bloom Watch RD es: {code}\n\n"
        f"O confirmá con este enlace:\n{link}\n\n"
        "El código vence en unos minutos.\n"
    )


def send_verification_email(*, to: str, nombre: str, code: str, link: str) -> None:
    s = get_settings()
    host = (s.SMTP_HOST or "").strip()
    user = (s.SMTP_USER or "").strip()
    password = s.SMTP_PASSWORD or ""
    sender = (s.SMTP_FROM or "").strip() or user

    if not host:
        raise EmailSendError(
            "SMTP no configurado: completá SMTP_HOST (y SMTP_USER / SMTP_PASSWORD) "
            "en el .env para enviar el correo de verificación."
        )
    if not sender:
        raise EmailSendError(
            "Falta SMTP_FROM o SMTP_USER en el .env: no hay remitente para el correo."
        )

    msg = EmailMessage()
    msg["Subject"] = "Confirmá tu correo — Bloom Watch RD"
    msg["From"] = sender
    msg["To"] = to
    msg.set_content(_text(nombre, code, link))
    msg.add_alternative(_html(nombre, code, link), subtype="html")

    try:
        if s.SMTP_PORT == 465:
            with smtplib.SMTP_SSL(
                host, s.SMTP_PORT, context=ssl.create_default_context(), timeout=20
            ) as server:
                if user:
                    server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, s.SMTP_PORT, timeout=20) as server:
                if s.SMTP_STARTTLS:
                    server.starttls(context=ssl.create_default_context())
                if user:
                    server.login(user, password)
                server.send_message(msg)
    except smtplib.SMTPAuthenticationError as exc:
        raise EmailSendError(
            f"El servidor SMTP rechazó las credenciales ({exc.smtp_code}). "
            "Revisá SMTP_USER / SMTP_PASSWORD (para Gmail usá una 'app password')."
        ) from exc
    except smtplib.SMTPException as exc:
        raise EmailSendError(
            f"El servidor SMTP rechazó el envío: {exc}. "
            "Verificá SMTP_USER / SMTP_PASSWORD y que el remitente esté autorizado."
        ) from exc
    except OSError as exc:
        raise EmailSendError(
            f"No se pudo conectar a {host}:{s.SMTP_PORT} ({exc}). "
            "Revisá SMTP_HOST / SMTP_PORT y la conexión."
        ) from exc

    logger.info("correo de verificación enviado a %s", to)
