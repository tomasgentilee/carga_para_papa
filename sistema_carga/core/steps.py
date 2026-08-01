"""Utilidades para interpretar los pasos de una categoría: placeholders
{{Columna:formato}}, normalización de valores decimales tipo "1.234,56",
y formateo final del texto a tipear."""
import re
from typing import Dict, List, Optional, Tuple

import pandas as pd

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
        valor = normalize_decimal_like(row_values.get(nombre, ""))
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
