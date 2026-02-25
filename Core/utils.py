"""Utility functions for QR code generation and power consumption calculations."""

from io import BytesIO
import base64
import qrcode
from django.conf import settings
import requests


def generate_qr_code_base64(data: str) -> str:
    """Generate a QR code for the given data and return it as a base64-encoded PNG string."""
    qr = qrcode.make(data)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()
