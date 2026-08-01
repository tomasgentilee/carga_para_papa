from sistema_carga.core.steps import (
    normalize_decimal_like,
    format_value,
    extract_placeholders,
    resolver_placeholders,
)


def test_normalize_decimal_like_convierte_coma_en_punto():
    assert normalize_decimal_like("1.234,56") == 1234.56


def test_normalize_decimal_like_ignora_texto():
    assert normalize_decimal_like("ACME") == "ACME"


def test_normalize_decimal_like_nan_es_string_vacio():
    assert normalize_decimal_like(float("nan")) == ""


def test_normalize_decimal_like_numero_ya_numerico_no_cambia():
    assert normalize_decimal_like(42) == 42


def test_format_value_aplica_formato():
    assert format_value(5.0, ".2f") == "5.00"


def test_format_value_sin_formato_devuelve_str():
    assert format_value(5, None) == "5"


def test_format_value_vacio_para_nan():
    assert format_value(float("nan"), None) == ""


def test_extract_placeholders_encuentra_nombre_y_formato():
    pasos = [
        {"action": "type", "value": "{{FOB:.2f}}"},
        {"action": "key", "value": "tab"},
        {"action": "type", "value": "{{Marca}}"},
    ]
    assert extract_placeholders(pasos) == [("FOB", ".2f"), ("Marca", None)]


def test_extract_placeholders_no_duplica_repetidos():
    pasos = [{"action": "type", "value": "{{FOB:.2f}} {{FOB:.2f}}"}]
    assert extract_placeholders(pasos) == [("FOB", ".2f")]


def test_resolver_placeholders_reemplaza_con_formato():
    texto = resolver_placeholders("{{FOB:.2f}}", {"FOB": "1.234,56"})
    assert texto == "1234.56"


def test_resolver_placeholders_columna_faltante_queda_vacia():
    assert resolver_placeholders("{{Marca}}", {}) == ""
