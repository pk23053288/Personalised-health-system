from __future__ import annotations

from app.config import get_settings


def send_whatsapp_alert(to_number: str | None, user_name: str, final_decision: str, final_risk_score: float, base_risk_state: str) -> tuple[bool, str]:
    settings = get_settings()

    if not settings.enable_twilio_whatsapp:
        return False, "Twilio WhatsApp disabled in .env"

    if not to_number:
        return False, "User WhatsApp number missing"

    if not to_number.startswith("whatsapp:"):
        return False, "User WhatsApp number must start with whatsapp:+countrycode"

    if not settings.twilio_account_sid or not settings.twilio_auth_token:
        return False, "Twilio credentials missing"

    try:
        from twilio.rest import Client

        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)

        body = (
            f"Health Alert for {user_name}: "
            f"status={final_decision.upper()}, "
            f"risk_score={final_risk_score:.2f}, "
            f"base_state={base_risk_state}. "
            f"Please review your readings and seek medical help if you feel unwell. "
            f"This is a research prototype, not a medical diagnosis."
        )

        msg = client.messages.create(
            from_=settings.twilio_whatsapp_from,
            to=to_number,
            body=body,
        )

        return True, f"WhatsApp sent. SID={msg.sid}"

    except Exception as e:
        return False, f"Twilio error: {repr(e)}"
