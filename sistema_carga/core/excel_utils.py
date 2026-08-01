"""Lectura de Excel: columnas disponibles, chequeo de columnas faltantes,
y resolución de una fila para la vista previa."""
from typing import Dict, List

import pandas as pd

from .steps import resolver_placeholders


def leer_dataframe(excel_path, sheet=0) -> pd.DataFrame:
    return pd.read_excel(excel_path, sheet_name=sheet)


def columnas_disponibles(excel_path, sheet=0) -> List[str]:
    df = pd.read_excel(excel_path, sheet_name=sheet, nrows=0)
    return list(df.columns)


def columnas_faltantes(columnas_usadas: List[str], columnas_excel: List[str]) -> List[str]:
    disponibles = set(columnas_excel)
    return [c for c in columnas_usadas if c not in disponibles]


def previsualizar_fila(pasos: List[Dict], row_values: Dict) -> List[str]:
    return [
        resolver_placeholders(paso["value"], row_values)
        for paso in pasos
        if paso.get("action") == "type"
    ]
