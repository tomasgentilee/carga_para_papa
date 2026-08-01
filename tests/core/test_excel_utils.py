import pandas as pd

from sistema_carga.core.excel_utils import (
    leer_dataframe,
    columnas_disponibles,
    columnas_faltantes,
    previsualizar_fila,
)


def _crear_excel(tmp_path, filas):
    path = tmp_path / "datos.xlsx"
    pd.DataFrame(filas).to_excel(path, index=False)
    return path


def test_leer_dataframe_no_mangla_codigos_alfanumericos_o_con_ceros_a_la_izquierda(tmp_path):
    path = _crear_excel(tmp_path, [
        {"Item no.": "007"},
        {"Item no.": "ACME-X"},
        {"Item no.": "0123"},
    ])
    df = leer_dataframe(path)
    assert list(df["Item no."]) == ["007", "ACME-X", "0123"]


def test_leer_dataframe_no_normaliza_texto_deja_la_normalizacion_para_resolver_placeholders(tmp_path):
    path = _crear_excel(tmp_path, [{"FOB": "1.234,56", "Marca": "ACME"}])
    df = leer_dataframe(path)
    assert df.loc[0, "FOB"] == "1.234,56"


def test_columnas_disponibles_devuelve_encabezados(tmp_path):
    path = _crear_excel(tmp_path, [{"FOB": "1,00", "Marca": "ACME"}])
    assert columnas_disponibles(path) == ["FOB", "Marca"]


def test_columnas_faltantes_detecta_las_que_no_estan():
    faltantes = columnas_faltantes(["FOB", "Marca", "Item no."], ["FOB", "Marca"])
    assert faltantes == ["Item no."]


def test_columnas_faltantes_vacio_si_estan_todas():
    assert columnas_faltantes(["FOB"], ["FOB", "Marca"]) == []


def test_previsualizar_fila_resuelve_placeholders_de_pasos_type():
    pasos = [
        {"action": "type", "value": "{{FOB:.2f}}"},
        {"action": "key", "value": "tab"},
        {"action": "type", "value": "{{Marca}}"},
    ]
    textos = previsualizar_fila(pasos, {"FOB": "1.234,56", "Marca": "ACME"})
    assert textos == ["1234.56", "ACME"]


def test_previsualizar_fila_columna_faltante_queda_vacia():
    assert previsualizar_fila([{"action": "type", "value": "{{Marca}}"}], {}) == [""]
