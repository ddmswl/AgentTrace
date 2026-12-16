"""Best-effort redaction; never a guarantee that a trace is safe to publish."""
import re


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if not isinstance(value, str):
        return value
    value = re.sub(r'-----BEGIN (?:[A-Z ]*PRIVATE KEY)-----[\s\S]*?-----END (?:[A-Z ]*PRIVATE KEY)-----', '[REDACTED:private_key]', value)
    value = re.sub(r'\b(?:sk-|ghp_|github_pat_)[A-Za-z0-9_-]{10,}', '[REDACTED:api_key]', value)
    value = re.sub(r'\bAKIA[A-Z0-9]{16}\b', '[REDACTED:aws_key]', value)
    value = re.sub(r'(Bearer\s+)\S+', r'\1[REDACTED:token]', value, flags=re.I)
    value = re.sub(r'''((?:password|secret|token|api[_-]?key)["']?\s*[:=]\s*["']?)[^\s"'&,;]+''', r'\1[REDACTED:secret]', value, flags=re.I)
    return re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', '[REDACTED:email]', value)
