"""Pure helpers for user-maintained radio and paging recipient options."""

def parse_recipients(value: str) -> list[tuple[str, str]]:
    """Parse one `display name|identifier` recipient per line."""
    result = []
    seen = set()
    for line in value.splitlines():
        if "|" not in line:
            continue
        name, target = (part.strip() for part in line.rsplit("|", 1))
        if name and target and f"{name} — {target}" not in seen:
            result.append((name, target))
            seen.add(f"{name} — {target}")
    return result


def require_recipients(value: str, *, kind: str) -> list[str]:
    """Validate a non-empty list of radio destinations before any send request."""
    parsed = parse_recipients(value)
    if not parsed:
        raise ValueError(f"Keine gültigen Empfänger für {kind} gepflegt")
    return [target for _, target in parsed]


def resolve_recipient(value: str, option: str) -> str:
    """Resolve a displayed select option back to its opaque radio identifier."""
    for name, target in parse_recipients(value):
        if f"{name} — {target}" == option:
            return target
    raise ValueError("Empfänger nicht in der gepflegten Liste gefunden")
