"""
Purpose: Send the account-verification e-mail over real SMTP. The HTML body
         carries the 6-digit code and a one-click verification link, styled in
         the Bloom Watch palette (inline CSS -- e-mail clients strip <style>).
Inputs:  recipient address, first name, code, verification URL; SMTP_* settings.
Outputs: send_verification_email(...) -> None. Raises SmtpNotConfigured when
         SMTP_HOST is empty, and smtplib errors on a genuine send failure.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger("bloomwatch.access.email")


class SmtpNotConfigured(RuntimeError):
    pass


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
    if not s.SMTP_HOST:
        raise SmtpNotConfigured(
            "SMTP_HOST no configurado: no se puede enviar el correo de verificación."
        )

    msg = EmailMessage()
    msg["Subject"] = "Confirmá tu correo — Bloom Watch RD"
    msg["From"] = s.SMTP_FROM or s.SMTP_USER
    msg["To"] = to
    msg.set_content(_text(nombre, code, link))
    msg.add_alternative(_html(nombre, code, link), subtype="html")

    if s.SMTP_PORT == 465:
        # Implicit TLS.
        with smtplib.SMTP_SSL(
            s.SMTP_HOST, s.SMTP_PORT, context=ssl.create_default_context(), timeout=20
        ) as server:
            if s.SMTP_USER:
                server.login(s.SMTP_USER, s.SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP(s.SMTP_HOST, s.SMTP_PORT, timeout=20) as server:
            if s.SMTP_STARTTLS:
                server.starttls(context=ssl.create_default_context())
            if s.SMTP_USER:
                server.login(s.SMTP_USER, s.SMTP_PASSWORD)
            server.send_message(msg)

    logger.info("correo de verificación enviado a %s", to)
