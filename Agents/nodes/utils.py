from typing import List

# ─────────────────────────────────────────────
# USER INPUT HELPERS
# ─────────────────────────────────────────────

def prompt_text(prompt: str, default: str | None = None) -> str:
    try:
        raw = input(prompt)
    except EOFError:
        return default or ""
    value = raw.strip()
    if not value and default is not None:
        return default
    return value

def prompt_yes_no(prompt: str, default: bool = False) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    value = prompt_text(f"{prompt} {suffix}: ", default="y" if default else "n").lower()
    if value in {"y", "yes"}:
        return True
    if value in {"n", "no"}:
        return False
    return default

def prompt_int(prompt: str, default: int, min_value: int = 1, max_value: int = 100) -> int:
    while True:
        value = prompt_text(f"{prompt} [{default}]: ", default=str(default))
        try:
            parsed = int(value)
            if min_value <= parsed <= max_value: return parsed
            print(f"Please enter a number between {min_value} and {max_value}.")
        except ValueError:
            print(f"Please enter a number between {min_value} and {max_value}.")

def parse_selection(selection: str, total_items: int) -> List[int]:
    raw = (selection or "").strip().lower()
    if not raw or raw == "all":
        return list(range(total_items))
    if raw in {"none", "n", "0"}:
        return []

    selected: set[int] = set()
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        if "-" in token:
            parts = token.split("-", 1)
            if len(parts) == 2 and parts[0].strip().isdigit() and parts[1].strip().isdigit():
                a, b = int(parts[0]), int(parts[1])
                for idx in range(min(a, b), max(a, b) + 1):
                    if 1 <= idx <= total_items:
                        selected.add(idx - 1)
            continue
        if token.isdigit():
            idx = int(token)
            if 1 <= idx <= total_items:
                selected.add(idx - 1)
    return sorted(selected)
