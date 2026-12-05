"""Encode and decode a one-time setup payload for manual transfer."""

import base64
import binascii
import json
from ipaddress import IPv4Address

PREFIX = "INKBIRD1-"


def encode_setup_code(host: str, device_id: str, local_key: str) -> str:
    data = json.dumps([host, device_id, local_key], separators=(",", ":")).encode()
    return PREFIX + base64.urlsafe_b64encode(data).decode()


def decode_setup_code(code: str) -> tuple[str, str, str]:
    code = code.strip()
    if not code.startswith(PREFIX) or len(code) > 1024:
        raise ValueError("Invalid setup code")
    try:
        fields = json.loads(
            base64.b64decode(code[len(PREFIX):], altchars=b"-_", validate=True)
        )
        if not isinstance(fields, list) or len(fields) != 3:
            raise ValueError
        host, device_id, local_key = fields
        if not all(isinstance(field, str) for field in fields):
            raise ValueError
        if not device_id or len(local_key.encode()) != 16:
            raise ValueError
        return str(IPv4Address(host)), device_id, local_key
    except (ValueError, binascii.Error):
        raise ValueError("Invalid setup code") from None
