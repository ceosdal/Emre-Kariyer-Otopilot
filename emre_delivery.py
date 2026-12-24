from emre_delivery_core import build_application_email as _build_application_email_core
from emre_delivery_core import build_report_email, main


def build_application_email(packet, profile, resume=None):
    """Backward-compatible helper returning subject/body for tests and callers.

    The core implementation also produces attachments, but the public wrapper
    keeps the legacy two-value contract expected by existing tests.
    """

    subject, body, _attachments = _build_application_email_core(packet, profile, resume)
    return subject, body


if __name__ == "__main__":
    main()
