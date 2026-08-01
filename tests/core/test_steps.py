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


def test_resolver_placeholders_sin_formato_no_normaliza_numeros():
    assert resolver_placeholders("{{Item no.}}", {"Item no.": "007"}) == "007"
    assert resolver_placeholders("{{Marca}}", {"Marca": "12345"}) == "12345"


import pytest

from sistema_carga.core.steps import run_action


def test_run_action_type_dry_registra_log():
    mensajes = []
    run_action(
        {"action": "type", "value": "{{FOB:.2f}}"},
        {"FOB": "1.234,56"},
        dry=True,
        log=mensajes.append,
    )
    assert mensajes == ["[type] '1234.56'"]


def test_run_action_type_real_llama_pyautogui_write(monkeypatch):
    llamadas = []
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.write", lambda texto: llamadas.append(texto))
    run_action({"action": "type", "value": "{{Marca}}"}, {"Marca": "ACME"}, dry=False)
    assert llamadas == ["ACME"]


def test_run_action_key_real_llama_pyautogui_press(monkeypatch):
    llamadas = []
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.press", lambda tecla: llamadas.append(tecla))
    run_action({"action": "key", "value": "tab"}, {}, dry=False)
    assert llamadas == ["tab"]


def test_run_action_hotkey_real_llama_pyautogui_hotkey(monkeypatch):
    llamadas = []
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.hotkey", lambda *teclas: llamadas.append(teclas))
    run_action({"action": "hotkey", "keys": ["ctrl", "s"]}, {}, dry=False)
    assert llamadas == [("ctrl", "s")]


def test_run_action_click_real_llama_pyautogui_click(monkeypatch):
    llamadas = []
    monkeypatch.setattr(
        "sistema_carga.core.steps.pyautogui.click",
        lambda x, y, button, clicks: llamadas.append((x, y, button, clicks)),
    )
    run_action({"action": "click", "x": 10, "y": 20, "button": "right", "clicks": 2}, {}, dry=False)
    assert llamadas == [(10, 20, "right", 2)]


def test_run_action_sleep_real_duerme(monkeypatch):
    dormidos = []
    monkeypatch.setattr("sistema_carga.core.steps.time.sleep", lambda segundos: dormidos.append(segundos))
    run_action({"action": "sleep", "seconds": 0.5}, {}, dry=False)
    assert dormidos == [0.5]


def test_run_action_accion_desconocida_lanza_error():
    with pytest.raises(ValueError):
        run_action({"action": "volar"}, {}, dry=False)
