"""Utilidades para interpretar los pasos de una categoría: placeholders
{{Columna:formato}}, normalización de valores decimales tipo "1.234,56",
y formateo final del texto a tipear."""
import re
import time
from typing import Callable, Dict, List, Optional, Tuple

import pandas as pd
import pyautogui

PLACEHOLDER_RE = re.compile(r"\{\{([^}:]+)(?::([^}]+))?\}\}")


def normalize_decimal_like(x):
    if pd.isna(x):
        return ""
    if isinstance(x, (int, float)):
        return x
    s = str(x).strip()
    raw = s.replace("$", "").replace(" ", "")
    if re.fullmatch(r"[0-9\.\,\-]+", raw):
        raw = raw.replace(".", "").replace(",", ".")
        try:
            return float(raw)
        except Exception:
            return s
    return s


def format_value(value, fmt_spec: Optional[str]):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    if fmt_spec:
        try:
            return format(value, fmt_spec)
        except Exception:
            return str(value)
    return str(value)


def resolver_placeholders(texto: str, row_values: Dict) -> str:
    def repl(m):
        nombre, fmt = m.group(1), m.group(2)
        valor = row_values.get(nombre, "")
        if fmt:
            valor = normalize_decimal_like(valor)
        return format_value(valor, fmt)

    return PLACEHOLDER_RE.sub(repl, texto)


def extract_placeholders(pasos: List[Dict]) -> List[Tuple[str, Optional[str]]]:
    seen = []
    for paso in pasos:
        if paso.get("action") == "type":
            for nombre, fmt in PLACEHOLDER_RE.findall(paso.get("value", "")):
                clave = (nombre, fmt or None)
                if clave not in seen:
                    seen.append(clave)
    return seen


def run_action(action: Dict, row_values: Dict, dry: bool = False, log: Callable[[str], None] = print):
    kind = action["action"]

    if kind == "sleep":
        secs = float(action.get("seconds", 0.2))
        if dry:
            log(f"[sleep {secs}s]")
        else:
            time.sleep(secs)
        return

    if kind == "key":
        tecla = action["value"]
        if dry:
            log(f"[key {tecla}]")
        else:
            pyautogui.press(tecla)
        return

    if kind == "hotkey":
        teclas = action["keys"]
        if dry:
            log(f"[hotkey {'+'.join(teclas)}]")
        else:
            pyautogui.hotkey(*teclas)
        return

    if kind == "type":
        texto = resolver_placeholders(action["value"], row_values)
        if dry:
            log(f"[type] {texto!r}")
        elif texto:
            pyautogui.write(texto)
        return

    if kind == "click":
        x = int(action.get("x", 0))
        y = int(action.get("y", 0))
        boton = action.get("button", "left")
        clicks = int(action.get("clicks", 1))
        if dry:
            log(f"[click {boton} @{x},{y} x{clicks}]")
        else:
            pyautogui.click(x=x, y=y, button=boton, clicks=clicks)
        return

    raise ValueError(f"Acción desconocida: {kind}")
