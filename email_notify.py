"""
Notification e-mail des commandes Cutterlab.

À la confirmation d'une commande, on envoie un e-mail récapitulatif au gérant
avec les fichiers (model.stl, source.svg, preview.png, preview.html, config.json) en pièces
jointes. Indispensable sur Streamlit Cloud où le disque est éphémère : c'est le
seul moyen fiable de récupérer les commandes passées en ligne.

Configuration via les secrets Streamlit (Manage app → Settings → Secrets) :

    [smtp]
    host = "smtp.gmail.com"
    port = 587
    user = "ton-adresse@gmail.com"
    password = "mot-de-passe-application"   # PAS le mot de passe du compte
    recipient = "ou-recevoir-les-commandes@exemple.com"
    sender = "ton-adresse@gmail.com"         # optionnel (défaut : user)
    use_tls = true                            # STARTTLS (port 587). Port 465 → SSL

Repli possible par variables d'environnement : SMTP_HOST, SMTP_PORT, SMTP_USER,
SMTP_PASSWORD, SMTP_RECIPIENT, SMTP_SENDER, SMTP_USE_TLS.
"""

from __future__ import annotations

import mimetypes
import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path
from typing import Any

# Pièces jointes connues d'un dossier commande, dans l'ordre d'envoi.
_ATTACHMENT_FILES = (
    "config.json",
    "model.stl",
    "source.svg",
    "preview.png",
    "preview.html",
)


def _coerce_bool(value: Any, default: bool = True) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on", "oui"}


def _load_smtp_config() -> dict | None:
    """Charge la config SMTP depuis st.secrets, repli sur les variables d'env.

    Retourne None si aucune configuration exploitable n'est trouvée.
    """
    raw: dict[str, Any] = {}

    try:
        import streamlit as st

        if "smtp" in st.secrets:
            raw = dict(st.secrets["smtp"])
    except Exception:
        raw = {}

    def _pick(key: str, env: str) -> Any:
        if raw.get(key) not in (None, ""):
            return raw.get(key)
        return os.environ.get(env)

    host = _pick("host", "SMTP_HOST")
    user = _pick("user", "SMTP_USER")
    password = _pick("password", "SMTP_PASSWORD")
    recipient = _pick("recipient", "SMTP_RECIPIENT")

    if not host or not recipient:
        return None

    port_raw = _pick("port", "SMTP_PORT") or 587
    try:
        port = int(port_raw)
    except (TypeError, ValueError):
        port = 587

    sender = _pick("sender", "SMTP_SENDER") or user
    if not sender:
        return None

    use_tls = _coerce_bool(_pick("use_tls", "SMTP_USE_TLS"), default=True)

    return {
        "host": str(host),
        "port": port,
        "user": str(user) if user else "",
        "password": str(password) if password else "",
        "recipient": str(recipient),
        "sender": str(sender),
        "use_tls": use_tls,
    }


def _format_body(config: dict) -> str:
    """Récapitulatif lisible de la commande pour le corps de l'e-mail."""
    customer = config.get("customer", {}) or {}
    settings = config.get("tool_settings", {}) or {}
    lines = [
        "Nouvelle commande Cutterlab",
        "=" * 32,
        f"Référence       : {config.get('order_id', '—')}",
        f"Créée le        : {config.get('created_at', '—')}",
        f"Statut          : {config.get('status', '—')}",
        "",
        "Client",
        "-" * 32,
        f"Prénom          : {customer.get('prenom', '') or '—'}",
        f"E-mail          : {customer.get('email', '') or '—'}",
    ]
    customer_message = (customer.get("message") or "").strip()
    if customer_message:
        lines.extend(
            [
                "",
                "Message client",
                "-" * 32,
                customer_message,
            ]
        )
    lines.extend(
        [
        "",
        "Produit",
        "-" * 32,
        f"Type            : {config.get('mode_label', config.get('product_type', '—'))}",
        f"Source          : {config.get('source_type', '—')} ({config.get('file_name', '—')})",
        f"Largeur         : {config.get('width_mm', '—')} mm",
        f"Hauteur         : {config.get('height_mm', '—')} mm",
        f"Détails fins    : {'oui' if config.get('fine_details') else 'non'}",
        f"Réglage         : {config.get('strength_label', '—')}",
        f"Formes détectées: {config.get('shape_count', '—')}",
        f"Étanche (3D)    : {'oui' if config.get('watertight') else 'non'}",
        "",
        "Estimation",
        "-" * 32,
        f"Prix estimé     : {config.get('estimated_price_eur', '—')} €",
        f"Temps impression: {config.get('estimated_print_minutes', '—')} min",
        "",
        "Réglages techniques",
        "-" * 32,
        ]
    )
    for key, value in settings.items():
        lines.append(f"{key:<16}: {value}")
    lines.append("")
    lines.append("Fichiers joints : " + ", ".join(_ATTACHMENT_FILES))
    return "\n".join(lines)


def _attach_files(message: EmailMessage, order_dir: Path) -> None:
    for name in _ATTACHMENT_FILES:
        path = order_dir / name
        if not path.is_file():
            print(f"[email_notify] Pièce jointe absente : {name}")
            continue
        guessed, _ = mimetypes.guess_type(str(path))
        maintype, subtype = (guessed or "application/octet-stream").split("/", 1)
        try:
            message.add_attachment(
                path.read_bytes(),
                maintype=maintype,
                subtype=subtype,
                filename=name,
            )
        except Exception as err:
            print(f"[email_notify] Pièce jointe ignorée ({name}) : {err}")
            continue


def send_order_email(order_dir: Path, config: dict) -> tuple[bool, str]:
    """Envoie l'e-mail de commande. Ne lève jamais ; retourne (succès, message)."""
    smtp = _load_smtp_config()
    if smtp is None:
        msg = "Configuration SMTP absente (secrets [smtp] non renseignés)."
        print(f"[email_notify] {msg}")
        return False, msg

    try:
        order_id = config.get("order_id", "commande")
        message = EmailMessage()
        message["Subject"] = f"Cutterlab — nouvelle commande {order_id}"
        message["From"] = smtp["sender"]
        message["To"] = smtp["recipient"]

        customer_email = (config.get("customer", {}) or {}).get("email", "").strip()
        if customer_email and "@" in customer_email:
            message["Reply-To"] = customer_email

        message.set_content(_format_body(config))
        _attach_files(message, Path(order_dir))

        if smtp["port"] == 465:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(smtp["host"], smtp["port"], context=context) as server:
                if smtp["user"]:
                    server.login(smtp["user"], smtp["password"])
                server.send_message(message)
        else:
            with smtplib.SMTP(smtp["host"], smtp["port"], timeout=30) as server:
                server.ehlo()
                if smtp["use_tls"]:
                    server.starttls(context=ssl.create_default_context())
                    server.ehlo()
                if smtp["user"]:
                    server.login(smtp["user"], smtp["password"])
                server.send_message(message)

        print(f"[email_notify] Commande {order_id} envoyée à {smtp['recipient']}.")
        return True, "E-mail de commande envoyé."
    except Exception as err:  # noqa: BLE001 — on ne veut jamais casser la commande
        msg = f"Échec de l'envoi de l'e-mail : {err}"
        print(f"[email_notify] {msg}")
        return False, msg
