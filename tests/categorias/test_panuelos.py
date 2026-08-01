from pathlib import Path

from sistema_carga.core.categories import cargar_categoria
from sistema_carga.core.steps import run_action

CATEGORIAS_DIR = Path(__file__).resolve().parents[2] / "sistema_carga" / "categorias"


def test_categoria_panuelos_reproduce_la_misma_secuencia_que_el_script_original(monkeypatch):
    llamadas = []
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.write", lambda t: llamadas.append(("write", t)))
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.press", lambda k: llamadas.append(("press", k)))
    monkeypatch.setattr(
        "sistema_carga.core.steps.pyautogui.click",
        lambda x, y, button, clicks: llamadas.append(("click", x, y, button, clicks)),
    )
    monkeypatch.setattr("sistema_carga.core.steps.time.sleep", lambda s: None)

    categoria = cargar_categoria("Panuelos", directorio=CATEGORIAS_DIR)
    row_values = {
        "Quantity": 5,
        "FOB": "1.234,56",
        "C.Estadistica": "2,50",
        "porcentaje": 7,
        "Marca": "ACME",
        "Item no.": "IT-1",
    }
    for paso in categoria.pasos:
        run_action(paso, row_values, dry=False)

    esperado = [
        ("write", "5"), ("press", "tab"),
        ("write", "1234.56"), ("press", "tab"),
        ("write", "2.50"),
        ("press", "tab"), ("press", "tab"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "7"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "ACME"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "IT-1"),
        ("press", "enter"), ("press", "enter"),
        ("click", 617, 691, "left", 1),
        ("press", "down"), ("press", "down"), ("press", "down"),
        ("press", "tab"), ("press", "enter"),
        ("click", 617, 691, "left", 1),
        ("press", "down"), ("press", "tab"), ("press", "enter"),
        ("press", "tab"), ("press", "enter"),
        ("press", "tab"), ("press", "enter"),
        ("press", "enter"), ("press", "enter"),
    ]
    assert llamadas == esperado
