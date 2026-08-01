# Sistema de Carga con UI para pasos nuevos — Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reemplazar el mini-GUI actual y los 5 scripts sueltos de `cargas_individuales/` por una única app de escritorio en Tkinter, con categorías de carga en JSON, un grabador de pasos con botones (sin consola ni edición manual de JSON), y una ejecución con vista previa obligatoria antes de tipear en el sistema real.

**Architecture:** Un solo proceso Python/Tkinter. Lógica pura y testeable en `sistema_carga/core/` (pasos, categorías, Excel, reproducción, grabación). Pantallas Tkinter en `sistema_carga/ui/` que solo orquestan esas piezas. Las 5 categorías viejas se migran a JSON preservando exactamente su secuencia original, verificado con tests que comparan la secuencia de llamadas a `pyautogui` contra la transcripción manual del script original.

**Tech Stack:** Python 3.12, Tkinter (stdlib), pandas + openpyxl (Excel), pyautogui (automatización), pynput (clicks de mouse durante grabación), pytest (tests).

**Spec:** `docs/superpowers/specs/2026-08-01-sistema-carga-ui-design.md`

---

## Task 1: Estructura del proyecto y herramientas de testing

**Files:**
- Modify: `Pipfile`
- Create: `sistema_carga/__init__.py`
- Create: `sistema_carga/core/__init__.py`
- Create: `sistema_carga/ui/__init__.py`
- Create: `tests/test_smoke.py`

- [ ] **Step 1: Agregar pytest como dependencia de desarrollo**

Editar `Pipfile`:

```toml
[[source]]
url = "https://pypi.org/simple"
verify_ssl = true
name = "pypi"

[packages]
pyautogui = "*"
pynput = "*"
pandas = "*"
openpyxl = "*"

[dev-packages]
pytest = "*"

[requires]
python_version = "3.12"
```

- [ ] **Step 2: Instalar dependencias**

Run: `pipenv install --dev`
Expected: termina sin errores, `Pipfile.lock` se actualiza.

- [ ] **Step 3: Crear los paquetes vacíos**

Crear `sistema_carga/__init__.py`, `sistema_carga/core/__init__.py` y `sistema_carga/ui/__init__.py`, los tres vacíos.

- [ ] **Step 4: Escribir un test de humo**

`tests/test_smoke.py`:

```python
def test_pytest_funciona():
    assert True
```

- [ ] **Step 5: Correr los tests**

Run: `pipenv run python -m pytest tests/ -v`
Expected: `1 passed`

- [ ] **Step 6: Commit**

```bash
git add Pipfile Pipfile.lock sistema_carga/__init__.py sistema_carga/core/__init__.py sistema_carga/ui/__init__.py tests/test_smoke.py
git commit -m "chore: set up package structure and pytest"
```

---

## Task 2: core/steps.py — placeholders y formato de valores

**Files:**
- Create: `sistema_carga/core/steps.py`
- Test: `tests/core/test_steps.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/core/test_steps.py`:

```python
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
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/core/test_steps.py -v`
Expected: FAIL con `ModuleNotFoundError: No module named 'sistema_carga.core.steps'`

- [ ] **Step 3: Crear `sistema_carga/core` como paquete de tests también**

Crear `tests/core/__init__.py` vacío si hiciera falta (no es necesario para pytest, se puede omitir).

- [ ] **Step 4: Implementar `sistema_carga/core/steps.py`**

```python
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
```

- [ ] **Step 5: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/core/test_steps.py -v`
Expected: `11 passed`

- [ ] **Step 6: Commit**

```bash
git add sistema_carga/core/steps.py tests/core/test_steps.py
git commit -m "feat: add placeholder resolution helpers for step values"
```

---

## Task 3: core/steps.py — run_action (ejecutar un paso contra la pantalla)

**Files:**
- Modify: `sistema_carga/core/steps.py`
- Modify: `tests/core/test_steps.py`

- [ ] **Step 1: Agregar los tests que fallan**

Agregar al final de `tests/core/test_steps.py`:

```python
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
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/core/test_steps.py -v`
Expected: FAIL con `ImportError: cannot import name 'run_action'`

- [ ] **Step 3: Implementar `run_action`**

Modificar el encabezado de imports de `sistema_carga/core/steps.py`:

```python
import re
import time
from typing import Callable, Dict, List, Optional, Tuple

import pandas as pd
import pyautogui
```

Agregar al final del archivo:

```python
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
```

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/core/test_steps.py -v`
Expected: `18 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/core/steps.py tests/core/test_steps.py
git commit -m "feat: execute individual steps against pyautogui with dry-run support"
```

---

## Task 4: core/categories.py — persistencia de categorías

**Files:**
- Create: `sistema_carga/core/categories.py`
- Test: `tests/core/test_categories.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/core/test_categories.py`:

```python
from sistema_carga.core.categories import (
    Categoria,
    guardar_categoria,
    cargar_categoria,
    listar_categorias,
    eliminar_categoria,
)


def test_columnas_usadas_se_derivan_de_los_pasos():
    categoria = Categoria(
        nombre="Dorados",
        pasos=[
            {"action": "type", "value": "{{FOB:.2f}}"},
            {"action": "key", "value": "tab"},
            {"action": "type", "value": "{{Marca}}"},
        ],
    )
    assert categoria.columnas_usadas == ["FOB", "Marca"]


def test_guardar_y_cargar_categoria(tmp_path):
    categoria = Categoria(nombre="Dorados", pasos=[{"action": "key", "value": "tab"}])
    guardar_categoria(categoria, directorio=tmp_path)

    cargada = cargar_categoria("Dorados", directorio=tmp_path)

    assert cargada.nombre == "Dorados"
    assert cargada.pasos == [{"action": "key", "value": "tab"}]


def test_guardar_categoria_usa_nombre_de_archivo_en_minusculas(tmp_path):
    categoria = Categoria(nombre="Marca Modelo", pasos=[])
    path = guardar_categoria(categoria, directorio=tmp_path)
    assert path.name == "marca_modelo.json"


def test_listar_categorias_vacio_sin_carpeta(tmp_path):
    assert listar_categorias(directorio=tmp_path / "no_existe") == []


def test_listar_categorias_devuelve_todas_las_guardadas(tmp_path):
    guardar_categoria(Categoria(nombre="Dorados", pasos=[]), directorio=tmp_path)
    guardar_categoria(Categoria(nombre="Panuelos", pasos=[]), directorio=tmp_path)

    nombres = sorted(c.nombre for c in listar_categorias(directorio=tmp_path))

    assert nombres == ["Dorados", "Panuelos"]


def test_eliminar_categoria_borra_el_archivo(tmp_path):
    guardar_categoria(Categoria(nombre="Dorados", pasos=[]), directorio=tmp_path)
    eliminar_categoria("Dorados", directorio=tmp_path)
    assert listar_categorias(directorio=tmp_path) == []


def test_eliminar_categoria_inexistente_no_lanza_error(tmp_path):
    eliminar_categoria("NoExiste", directorio=tmp_path)
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/core/test_categories.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/core/categories.py`**

```python
"""Persistencia de categorías (nombre + pasos) como archivos JSON en
sistema_carga/categorias/."""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from .steps import extract_placeholders

CATEGORIAS_DIR = Path(__file__).resolve().parent.parent / "categorias"


@dataclass
class Categoria:
    nombre: str
    pasos: List[Dict] = field(default_factory=list)

    @property
    def columnas_usadas(self) -> List[str]:
        return [nombre for nombre, _fmt in extract_placeholders(self.pasos)]

    def to_dict(self) -> Dict:
        return {
            "nombre": self.nombre,
            "columnas_usadas": self.columnas_usadas,
            "pasos": self.pasos,
        }

    @staticmethod
    def from_dict(data: Dict) -> "Categoria":
        return Categoria(nombre=data["nombre"], pasos=data.get("pasos", []))


def _slug(nombre: str) -> str:
    return "_".join(nombre.strip().lower().split())


def _path_for(nombre: str, directorio: Path) -> Path:
    return directorio / f"{_slug(nombre)}.json"


def guardar_categoria(categoria: Categoria, directorio: Path = CATEGORIAS_DIR) -> Path:
    directorio.mkdir(parents=True, exist_ok=True)
    path = _path_for(categoria.nombre, directorio)
    path.write_text(json.dumps(categoria.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def cargar_categoria(nombre: str, directorio: Path = CATEGORIAS_DIR) -> Categoria:
    path = _path_for(nombre, directorio)
    data = json.loads(path.read_text(encoding="utf-8"))
    return Categoria.from_dict(data)


def listar_categorias(directorio: Path = CATEGORIAS_DIR) -> List[Categoria]:
    if not directorio.exists():
        return []
    return [Categoria.from_dict(json.loads(p.read_text(encoding="utf-8"))) for p in sorted(directorio.glob("*.json"))]


def eliminar_categoria(nombre: str, directorio: Path = CATEGORIAS_DIR) -> None:
    path = _path_for(nombre, directorio)
    if path.exists():
        path.unlink()
```

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/core/test_categories.py -v`
Expected: `7 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/core/categories.py tests/core/test_categories.py
git commit -m "feat: persist categories as JSON files"
```

---

## Task 5: core/excel_utils.py — lectura de Excel y vista previa

**Files:**
- Create: `sistema_carga/core/excel_utils.py`
- Test: `tests/core/test_excel_utils.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/core/test_excel_utils.py`:

```python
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


def test_leer_dataframe_normaliza_decimales_con_coma(tmp_path):
    path = _crear_excel(tmp_path, [{"FOB": "1.234,56", "Marca": "ACME"}])
    df = leer_dataframe(path)
    assert df.loc[0, "FOB"] == 1234.56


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
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/core/test_excel_utils.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/core/excel_utils.py`**

```python
"""Lectura de Excel: columnas disponibles, chequeo de columnas faltantes,
y resolución de una fila para la vista previa."""
from typing import Dict, List

import pandas as pd

from .steps import normalize_decimal_like, resolver_placeholders


def leer_dataframe(excel_path, sheet=0) -> pd.DataFrame:
    df = pd.read_excel(excel_path, sheet_name=sheet)
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].apply(normalize_decimal_like)
    return df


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
```

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/core/test_excel_utils.py -v`
Expected: `6 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/core/excel_utils.py tests/core/test_excel_utils.py
git commit -m "feat: read excel columns and preview resolved row values"
```

---

## Task 6: core/player.py — reproducir una categoría fila por fila

**Files:**
- Create: `sistema_carga/core/player.py`
- Test: `tests/core/test_player.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/core/test_player.py`:

```python
import pandas as pd
import pytest

from sistema_carga.core.player import Player

PASOS_SIMPLES = [{"action": "type", "value": "{{Marca}}"}, {"action": "key", "value": "tab"}]


def _crear_excel(tmp_path, filas, nombre="datos.xlsx"):
    path = tmp_path / nombre
    pd.DataFrame(filas).to_excel(path, index=False)
    return path


def test_player_lanza_error_si_no_hay_filas(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "ACME"}])
    with pytest.raises(ValueError):
        Player(PASOS_SIMPLES, path, limite=0, countdown=0)


def test_player_reproduce_todas_las_filas_en_dry_run(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "ACME"}, {"Marca": "Globex"}])
    mensajes = []
    player = Player(PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0, log=mensajes.append)

    player.reproducir()

    assert any("Fila 1/2" in m for m in mensajes)
    assert any("Fila 2/2" in m for m in mensajes)
    assert any("Carga automática completada" in m for m in mensajes)


def test_player_respeta_fila_inicio_y_limite(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "A"}, {"Marca": "B"}, {"Marca": "C"}])
    mensajes = []
    player = Player(
        PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0,
        fila_inicio=1, limite=1, log=mensajes.append,
    )

    player.reproducir()

    assert any("'B'" in m for m in mensajes)
    assert not any("'A'" in m for m in mensajes)
    assert not any("'C'" in m for m in mensajes)


def test_player_avisa_columnas_faltantes(tmp_path):
    path = _crear_excel(tmp_path, [{"OtraColumna": "X"}])
    mensajes = []
    player = Player(PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0, log=mensajes.append)

    player.reproducir()

    assert any("Columnas faltantes" in m for m in mensajes)


def test_detener_antes_de_reproducir_corta_de_inmediato(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "A"}, {"Marca": "B"}])
    mensajes = []
    player = Player(PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0, log=mensajes.append)

    player.detener()
    player.reproducir()

    assert not any("Fila 1/2" in m for m in mensajes)
    assert any("interrumpido" in m for m in mensajes)


def test_pausar_y_reanudar_cambian_el_estado(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "A"}])
    player = Player(PASOS_SIMPLES, path, dry=True, countdown=0, log=lambda m: None)

    player.pausar()
    assert player.pausado is True

    player.reanudar()
    assert player.pausado is False
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/core/test_player.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/core/player.py`**

```python
"""Reproduce los pasos de una categoría fila por fila contra un Excel."""
import time
from typing import Callable, Dict, List, Optional

from .excel_utils import leer_dataframe
from .steps import extract_placeholders, run_action

COUNTDOWN_SEGUNDOS = 3


class Player:
    def __init__(
        self,
        pasos: List[Dict],
        excel_path,
        sheet=0,
        delay_entre_filas: float = 1.2,
        fila_inicio: int = 0,
        limite: Optional[int] = None,
        dry: bool = False,
        log: Callable[[str], None] = print,
        countdown: float = COUNTDOWN_SEGUNDOS,
    ):
        self.pasos = pasos
        self.delay_entre_filas = delay_entre_filas
        self.dry = dry
        self.log = log
        self.countdown = countdown

        self.pausado = False
        self.abortado = False

        self.df = leer_dataframe(excel_path, sheet=sheet)
        if fila_inicio > 0:
            self.df = self.df.iloc[fila_inicio:].reset_index(drop=True)
        if limite is not None:
            self.df = self.df.iloc[:limite].reset_index(drop=True)

        if len(self.df) == 0:
            raise ValueError("No hay filas para procesar con los filtros actuales.")

    def pausar(self):
        self.pausado = True
        self.log("⏸️  Pausa")

    def reanudar(self):
        self.pausado = False
        self.log("▶️  Reanudar")

    def detener(self):
        self.abortado = True
        self.log("🛑  Detenido.")

    def _esperar_si_pausado(self):
        while self.pausado and not self.abortado:
            time.sleep(0.1)

    def reproducir(self):
        total = len(self.df)
        self.log(f"Filas a procesar: {total}")

        placeholders = extract_placeholders(self.pasos)
        if placeholders:
            nombres = [n for n, _ in placeholders]
            faltantes = [n for n in nombres if n not in self.df.columns]
            if faltantes:
                self.log(f"⚠️  Columnas faltantes en Excel: {faltantes}")

        if self.countdown:
            self.log(f"Comenzamos en {self.countdown} segundos…")
            time.sleep(self.countdown)

        for i, row in self.df.iterrows():
            if self.abortado:
                break
            self._esperar_si_pausado()
            idx = i + 1
            row_values = {col: row[col] for col in self.df.columns}

            self.log(f"→ Fila {idx}/{total}")
            for paso in self.pasos:
                self._esperar_si_pausado()
                if self.abortado:
                    break
                run_action(paso, row_values, dry=self.dry, log=self.log)
            if self.abortado:
                break
            if idx < total:
                time.sleep(self.delay_entre_filas)

        if self.abortado:
            self.log("❌ Proceso interrumpido.")
        else:
            self.log("✅ Carga automática completada.")
```

Nota de diseño: a diferencia del `sistema_carga.py` original, `Player` ya no arranca su propio listener global de teclado para pausa/abort ni soporta una columna de "macro por fila" (no forman parte del diseño nuevo — cada ejecución usa una única categoría elegida de antemano). Pausar/detener se exponen como métodos simples; la ventana de ejecución (Task 16) los conecta a F6/Esc con el binding propio de Tkinter.

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/core/test_player.py -v`
Expected: `6 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/core/player.py tests/core/test_player.py
git commit -m "feat: add Player to replay steps row by row with pause/abort"
```

---

## Task 7: core/recorder.py — grabar pasos nuevos

**Files:**
- Create: `sistema_carga/core/recorder.py`
- Test: `tests/core/test_recorder.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/core/test_recorder.py`:

```python
from pynput import mouse

from sistema_carga.core.recorder import GuiRecorder, descripcion_paso


def test_agregar_paso_campo_sin_formato():
    recorder = GuiRecorder()
    recorder.agregar_paso_campo("Marca")
    assert recorder.obtener_pasos() == [{"action": "type", "value": "{{Marca}}"}]


def test_agregar_paso_campo_con_formato():
    recorder = GuiRecorder()
    recorder.agregar_paso_campo("FOB", ".2f")
    assert recorder.obtener_pasos() == [{"action": "type", "value": "{{FOB:.2f}}"}]


def test_agregar_paso_tecla():
    recorder = GuiRecorder()
    recorder.agregar_paso_tecla("tab")
    assert recorder.obtener_pasos() == [{"action": "key", "value": "tab"}]


def test_eliminar_paso():
    recorder = GuiRecorder()
    recorder.agregar_paso_tecla("tab")
    recorder.agregar_paso_tecla("enter")
    recorder.eliminar_paso(0)
    assert recorder.obtener_pasos() == [{"action": "key", "value": "enter"}]


def test_mover_paso_respeta_limites():
    recorder = GuiRecorder()
    recorder.agregar_paso_tecla("tab")
    recorder.agregar_paso_tecla("enter")

    recorder.mover_paso(0, -1)
    assert recorder.obtener_pasos() == [
        {"action": "key", "value": "tab"},
        {"action": "key", "value": "enter"},
    ]

    recorder.mover_paso(0, 1)
    assert recorder.obtener_pasos() == [
        {"action": "key", "value": "enter"},
        {"action": "key", "value": "tab"},
    ]


def test_on_click_agrega_paso_de_click_izquierdo():
    recorder = GuiRecorder()
    recorder._on_click(100, 200, mouse.Button.left, True)
    assert recorder.obtener_pasos() == [{"action": "click", "x": 100, "y": 200, "button": "left", "clicks": 1}]


def test_on_click_ignora_el_evento_de_soltar():
    recorder = GuiRecorder()
    recorder._on_click(100, 200, mouse.Button.left, False)
    assert recorder.obtener_pasos() == []


def test_on_click_detecta_boton_derecho():
    recorder = GuiRecorder()
    recorder._on_click(1, 2, mouse.Button.right, True)
    assert recorder.obtener_pasos()[0]["button"] == "right"


def test_descripcion_paso_para_cada_accion():
    assert descripcion_paso({"action": "type", "value": "{{FOB}}"}) == "Escribe: {{FOB}}"
    assert descripcion_paso({"action": "key", "value": "tab"}) == "Tecla: tab"
    assert descripcion_paso({"action": "click", "x": 1, "y": 2, "button": "left"}) == "Clic left en (1, 2)"
    assert descripcion_paso({"action": "sleep", "seconds": 1}) == "Espera 1s"
    assert descripcion_paso({"action": "hotkey", "keys": ["ctrl", "s"]}) == "Combinación: ctrl+s"
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/core/test_recorder.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/core/recorder.py`**

```python
"""Graba los pasos de una categoría nueva: clicks de mouse automáticos +
pasos insertados manualmente desde los botones de la toolbar."""
from typing import Dict, List, Optional

from pynput import mouse


class GuiRecorder:
    def __init__(self):
        self.pasos: List[Dict] = []
        self._mouse_listener: Optional[mouse.Listener] = None

    def iniciar(self):
        self._mouse_listener = mouse.Listener(on_click=self._on_click)
        self._mouse_listener.start()

    def detener(self):
        if self._mouse_listener is not None:
            self._mouse_listener.stop()
            self._mouse_listener = None

    def _on_click(self, x, y, button, pressed):
        if not pressed:
            return
        boton = "left"
        if button == mouse.Button.right:
            boton = "right"
        elif button == mouse.Button.middle:
            boton = "middle"
        self.pasos.append({"action": "click", "x": int(x), "y": int(y), "button": boton, "clicks": 1})

    def agregar_paso_campo(self, columna: str, formato: Optional[str] = None):
        valor = "{{" + columna + (f":{formato}" if formato else "") + "}}"
        self.pasos.append({"action": "type", "value": valor})

    def agregar_paso_tecla(self, tecla: str):
        self.pasos.append({"action": "key", "value": tecla})

    def eliminar_paso(self, indice: int):
        del self.pasos[indice]

    def mover_paso(self, indice: int, direccion: int):
        nuevo = indice + direccion
        if 0 <= nuevo < len(self.pasos):
            self.pasos[indice], self.pasos[nuevo] = self.pasos[nuevo], self.pasos[indice]

    def obtener_pasos(self) -> List[Dict]:
        return list(self.pasos)


def descripcion_paso(paso: Dict) -> str:
    accion = paso.get("action")
    if accion == "type":
        return f"Escribe: {paso['value']}"
    if accion == "key":
        return f"Tecla: {paso['value']}"
    if accion == "click":
        return f"Clic {paso.get('button', 'left')} en ({paso['x']}, {paso['y']})"
    if accion == "sleep":
        return f"Espera {paso.get('seconds', 0.2)}s"
    if accion == "hotkey":
        return f"Combinación: {'+'.join(paso['keys'])}"
    return f"Acción desconocida: {accion}"
```

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/core/test_recorder.py -v`
Expected: `9 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/core/recorder.py tests/core/test_recorder.py
git commit -m "feat: add step recorder with manual field/key insertion"
```

---

## Task 8: Migrar categoría "Dorados"

**Files:**
- Create: `sistema_carga/categorias/dorados.json`
- Test: `tests/categorias/test_dorados.py`

Referencia: `cargas_individuales/carga_automatica_dorados.py`.

- [ ] **Step 1: Escribir el test que compara contra el script original**

`tests/categorias/test_dorados.py`:

```python
from pathlib import Path

from sistema_carga.core.categories import cargar_categoria
from sistema_carga.core.steps import run_action

CATEGORIAS_DIR = Path(__file__).resolve().parents[2] / "sistema_carga" / "categorias"


def test_categoria_dorados_reproduce_la_misma_secuencia_que_el_script_original(monkeypatch):
    llamadas = []
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.write", lambda t: llamadas.append(("write", t)))
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.press", lambda k: llamadas.append(("press", k)))
    monkeypatch.setattr(
        "sistema_carga.core.steps.pyautogui.click",
        lambda x, y, button, clicks: llamadas.append(("click", x, y, button, clicks)),
    )
    monkeypatch.setattr("sistema_carga.core.steps.time.sleep", lambda s: None)

    categoria = cargar_categoria("Dorados", directorio=CATEGORIAS_DIR)
    row_values = {
        "Quantity": 5,
        "FOB": "1.234,56",
        "PESO NETO": "10,5",
        "Marca": "ACME",
        "Item no.": "IT-1",
    }
    for paso in categoria.pasos:
        run_action(paso, row_values, dry=False)

    esperado = [
        ("write", "5"), ("press", "tab"),
        ("write", "1234.56"), ("press", "tab"),
        ("write", "10.50"),
        ("press", "tab"), ("press", "tab"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "1"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "ACME"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "IT-1"),
        ("press", "enter"), ("press", "enter"),
        ("click", 617, 691, "left", 1),
        ("press", "tab"), ("press", "enter"), ("press", "enter"), ("press", "enter"),
    ]
    assert llamadas == esperado
```

- [ ] **Step 2: Correr el test y verificar que falla**

Run: `pipenv run python -m pytest tests/categorias/test_dorados.py -v`
Expected: FAIL (no existe `dorados.json`)

- [ ] **Step 3: Crear `sistema_carga/categorias/dorados.json`**

```json
{
  "nombre": "Dorados",
  "columnas_usadas": ["Quantity", "FOB", "PESO NETO", "Marca", "Item no."],
  "pasos": [
    {"action": "type", "value": "{{Quantity:.0f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{FOB:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{PESO NETO:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "1"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Marca}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Item no.}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "sleep", "seconds": 1},
    {"action": "click", "x": 617, "y": 691, "button": "left", "clicks": 1},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "sleep", "seconds": 1},
    {"action": "key", "value": "enter"}
  ]
}
```

- [ ] **Step 4: Correr el test de nuevo**

Run: `pipenv run python -m pytest tests/categorias/test_dorados.py -v`
Expected: `1 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/categorias/dorados.json tests/categorias/test_dorados.py
git commit -m "feat: migrate Dorados category to the new JSON step format"
```

---

## Task 9: Migrar categoría "Panuelos"

**Files:**
- Create: `sistema_carga/categorias/panuelos.json`
- Test: `tests/categorias/test_panuelos.py`

Referencia: `cargas_individuales/carga_automatica_panuelos.py`.

- [ ] **Step 1: Escribir el test que compara contra el script original**

`tests/categorias/test_panuelos.py`:

```python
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
```

- [ ] **Step 2: Correr el test y verificar que falla**

Run: `pipenv run python -m pytest tests/categorias/test_panuelos.py -v`
Expected: FAIL (no existe `panuelos.json`)

- [ ] **Step 3: Crear `sistema_carga/categorias/panuelos.json`**

```json
{
  "nombre": "Panuelos",
  "columnas_usadas": ["Quantity", "FOB", "C.Estadistica", "porcentaje", "Marca", "Item no."],
  "pasos": [
    {"action": "type", "value": "{{Quantity:.0f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{FOB:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{C.Estadistica:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{porcentaje:.0f}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Marca}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Item no.}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "sleep", "seconds": 1},
    {"action": "click", "x": 617, "y": 691, "button": "left", "clicks": 1},
    {"action": "key", "value": "down"},
    {"action": "key", "value": "down"},
    {"action": "key", "value": "down"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "click", "x": 617, "y": 691, "button": "left", "clicks": 1},
    {"action": "key", "value": "down"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "sleep", "seconds": 1},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"}
  ]
}
```

- [ ] **Step 4: Correr el test de nuevo**

Run: `pipenv run python -m pytest tests/categorias/test_panuelos.py -v`
Expected: `1 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/categorias/panuelos.json tests/categorias/test_panuelos.py
git commit -m "feat: migrate Panuelos category to the new JSON step format"
```

---

## Task 10: Migrar categoría "Marca Modelo"

**Files:**
- Create: `sistema_carga/categorias/marca_modelo.json`
- Test: `tests/categorias/test_marca_modelo.py`

Referencia: `cargas_individuales/carga_automatica_marca_modelo.py`.

- [ ] **Step 1: Escribir el test que compara contra el script original**

`tests/categorias/test_marca_modelo.py`:

```python
from pathlib import Path

from sistema_carga.core.categories import cargar_categoria
from sistema_carga.core.steps import run_action

CATEGORIAS_DIR = Path(__file__).resolve().parents[2] / "sistema_carga" / "categorias"


def test_categoria_marca_modelo_reproduce_la_misma_secuencia_que_el_script_original(monkeypatch):
    llamadas = []
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.write", lambda t: llamadas.append(("write", t)))
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.press", lambda k: llamadas.append(("press", k)))
    monkeypatch.setattr("sistema_carga.core.steps.time.sleep", lambda s: None)

    categoria = cargar_categoria("Marca Modelo", directorio=CATEGORIAS_DIR)
    row_values = {
        "Quantity": 5,
        "FOB": "1.234,56",
        "PESO NETO": "10,5",
        "Marca": "ACME",
        "Item no.": "IT-1",
    }
    for paso in categoria.pasos:
        run_action(paso, row_values, dry=False)

    esperado = [
        ("write", "5"), ("press", "tab"),
        ("write", "1234.56"), ("press", "tab"),
        ("write", "10.50"),
        ("press", "tab"), ("press", "tab"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "ACME"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "IT-1"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"), ("press", "enter"),
    ]
    assert llamadas == esperado
```

- [ ] **Step 2: Correr el test y verificar que falla**

Run: `pipenv run python -m pytest tests/categorias/test_marca_modelo.py -v`
Expected: FAIL (no existe `marca_modelo.json`)

- [ ] **Step 3: Crear `sistema_carga/categorias/marca_modelo.json`**

```json
{
  "nombre": "Marca Modelo",
  "columnas_usadas": ["Quantity", "FOB", "PESO NETO", "Marca", "Item no."],
  "pasos": [
    {"action": "type", "value": "{{Quantity:.0f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{FOB:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{PESO NETO:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Marca}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Item no.}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "sleep", "seconds": 1},
    {"action": "key", "value": "enter"}
  ]
}
```

- [ ] **Step 4: Correr el test de nuevo**

Run: `pipenv run python -m pytest tests/categorias/test_marca_modelo.py -v`
Expected: `1 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/categorias/marca_modelo.json tests/categorias/test_marca_modelo.py
git commit -m "feat: migrate Marca Modelo category to the new JSON step format"
```

---

## Task 11: Migrar categoría "Plasticos"

**Files:**
- Create: `sistema_carga/categorias/plasticos.json`
- Test: `tests/categorias/test_plasticos.py`

Referencia: `cargas_individuales/carga_automatica_plasticos.py`.

- [ ] **Step 1: Escribir el test que compara contra el script original**

`tests/categorias/test_plasticos.py`:

```python
from pathlib import Path

from sistema_carga.core.categories import cargar_categoria
from sistema_carga.core.steps import run_action

CATEGORIAS_DIR = Path(__file__).resolve().parents[2] / "sistema_carga" / "categorias"


def test_categoria_plasticos_reproduce_la_misma_secuencia_que_el_script_original(monkeypatch):
    llamadas = []
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.write", lambda t: llamadas.append(("write", t)))
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.press", lambda k: llamadas.append(("press", k)))
    monkeypatch.setattr("sistema_carga.core.steps.time.sleep", lambda s: None)

    categoria = cargar_categoria("Plasticos", directorio=CATEGORIAS_DIR)
    row_values = {
        "Quantity": 5,
        "FOB": "1.234,56",
        "PESO NETO": "10,5",
        "Marca": "ACME",
        "Item no.": "IT-1",
    }
    for paso in categoria.pasos:
        run_action(paso, row_values, dry=False)

    esperado = [
        ("write", "5"), ("press", "tab"),
        ("write", "1234.56"), ("press", "tab"),
        ("write", "10.50"),
        ("press", "tab"), ("press", "tab"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "ACME"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "IT-1"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("press", "tab"), ("press", "enter"), ("press", "enter"), ("press", "enter"),
    ]
    assert llamadas == esperado
```

- [ ] **Step 2: Correr el test y verificar que falla**

Run: `pipenv run python -m pytest tests/categorias/test_plasticos.py -v`
Expected: FAIL (no existe `plasticos.json`)

- [ ] **Step 3: Crear `sistema_carga/categorias/plasticos.json`**

```json
{
  "nombre": "Plasticos",
  "columnas_usadas": ["Quantity", "FOB", "PESO NETO", "Marca", "Item no."],
  "pasos": [
    {"action": "type", "value": "{{Quantity:.0f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{FOB:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{PESO NETO:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Marca}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Item no.}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"}
  ]
}
```

- [ ] **Step 4: Correr el test de nuevo**

Run: `pipenv run python -m pytest tests/categorias/test_plasticos.py -v`
Expected: `1 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/categorias/plasticos.json tests/categorias/test_plasticos.py
git commit -m "feat: migrate Plasticos category to the new JSON step format"
```

---

## Task 12: Migrar categoría "Plateados"

**Files:**
- Create: `sistema_carga/categorias/plateados.json`
- Test: `tests/categorias/test_plateados.py`

Referencia: `cargas_individuales/carga_automatica_plateados.py`.

- [ ] **Step 1: Escribir el test que compara contra el script original**

`tests/categorias/test_plateados.py`:

```python
from pathlib import Path

from sistema_carga.core.categories import cargar_categoria
from sistema_carga.core.steps import run_action

CATEGORIAS_DIR = Path(__file__).resolve().parents[2] / "sistema_carga" / "categorias"


def test_categoria_plateados_reproduce_la_misma_secuencia_que_el_script_original(monkeypatch):
    llamadas = []
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.write", lambda t: llamadas.append(("write", t)))
    monkeypatch.setattr("sistema_carga.core.steps.pyautogui.press", lambda k: llamadas.append(("press", k)))
    monkeypatch.setattr("sistema_carga.core.steps.time.sleep", lambda s: None)

    categoria = cargar_categoria("Plateados", directorio=CATEGORIAS_DIR)
    row_values = {
        "Quantity": 5,
        "FOB": "1.234,56",
        "PESO NETO": "10,5",
        "Marca": "ACME",
        "Item no.": "IT-1",
    }
    for paso in categoria.pasos:
        run_action(paso, row_values, dry=False)

    esperado = [
        ("write", "5"), ("press", "tab"),
        ("write", "1234.56"), ("press", "tab"),
        ("write", "10.50"),
        ("press", "tab"), ("press", "tab"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "1"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "ACME"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("write", "IT-1"),
        ("press", "enter"), ("press", "enter"), ("press", "enter"), ("press", "enter"),
        ("press", "enter"),
    ]
    assert llamadas == esperado
```

- [ ] **Step 2: Correr el test y verificar que falla**

Run: `pipenv run python -m pytest tests/categorias/test_plateados.py -v`
Expected: FAIL (no existe `plateados.json`)

- [ ] **Step 3: Crear `sistema_carga/categorias/plateados.json`**

```json
{
  "nombre": "Plateados",
  "columnas_usadas": ["Quantity", "FOB", "PESO NETO", "Marca", "Item no."],
  "pasos": [
    {"action": "type", "value": "{{Quantity:.0f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{FOB:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "type", "value": "{{PESO NETO:.2f}}"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "tab"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "1"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Marca}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "type", "value": "{{Item no.}}"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "key", "value": "enter"},
    {"action": "sleep", "seconds": 1},
    {"action": "key", "value": "enter"}
  ]
}
```

- [ ] **Step 4: Correr el test de nuevo**

Run: `pipenv run python -m pytest tests/categorias/test_plateados.py -v`
Expected: `1 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/categorias/plateados.json tests/categorias/test_plateados.py
git commit -m "feat: migrate Plateados category to the new JSON step format"
```

---

## Task 13: ui/widgets.py — estilos compartidos

**Files:**
- Create: `sistema_carga/ui/widgets.py`
- Test: `tests/ui/test_widgets.py`

- [ ] **Step 1: Escribir el test que falla**

`tests/ui/test_widgets.py`:

```python
import tkinter as tk

from sistema_carga.ui.widgets import boton_grande


def test_boton_grande_crea_un_boton_con_el_texto_dado():
    root = tk.Tk()
    root.withdraw()
    try:
        boton = boton_grande(root, "Reproducir", lambda: None)
        assert boton.cget("text") == "Reproducir"
    finally:
        root.destroy()
```

- [ ] **Step 2: Correr el test y verificar que falla**

Run: `pipenv run python -m pytest tests/ui/test_widgets.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/ui/widgets.py`**

```python
"""Estilos compartidos: fuente grande y botones grandes para accesibilidad."""
from tkinter import ttk

FUENTE_NORMAL = ("Segoe UI", 12)
FUENTE_BOTON = ("Segoe UI", 12, "bold")
FUENTE_TITULO = ("Segoe UI", 16, "bold")


def boton_grande(parent, texto, comando, **kwargs) -> ttk.Button:
    estilo = ttk.Style()
    estilo.configure("Grande.TButton", font=FUENTE_BOTON, padding=10)
    return ttk.Button(parent, text=texto, command=comando, style="Grande.TButton", **kwargs)
```

- [ ] **Step 4: Correr el test de nuevo**

Run: `pipenv run python -m pytest tests/ui/test_widgets.py -v`
Expected: `1 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/ui/widgets.py tests/ui/test_widgets.py
git commit -m "feat: add shared large-font button style"
```

---

## Task 14: ui/main_window.py — Pantalla de Inicio

**Files:**
- Create: `sistema_carga/ui/main_window.py`
- Test: `tests/ui/test_main_window.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/ui/test_main_window.py`:

```python
import tkinter as tk

import sistema_carga.ui.main_window as main_window
from sistema_carga.core.categories import Categoria


def test_recargar_lista_las_categorias_existentes(monkeypatch):
    categorias = [Categoria(nombre="Dorados", pasos=[{"action": "key", "value": "tab"}])]
    monkeypatch.setattr(main_window, "listar_categorias", lambda: categorias)

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = main_window.VentanaInicio(root)
        assert ventana.lista.get(0) == "Dorados (1 pasos)"
    finally:
        root.destroy()


def test_botones_de_accion_deshabilitados_sin_seleccion(monkeypatch):
    monkeypatch.setattr(main_window, "listar_categorias", lambda: [Categoria(nombre="Dorados", pasos=[])])

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = main_window.VentanaInicio(root)
        assert str(ventana.boton_usar.cget("state")) == "disabled"
    finally:
        root.destroy()


def test_usar_invoca_callback_con_la_categoria_seleccionada(monkeypatch):
    categoria = Categoria(nombre="Dorados", pasos=[])
    monkeypatch.setattr(main_window, "listar_categorias", lambda: [categoria])

    recibidas = []
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = main_window.VentanaInicio(root, on_usar=recibidas.append)
        ventana.lista.selection_set(0)
        ventana._usar()
        assert recibidas == [categoria]
    finally:
        root.destroy()


def test_eliminar_pide_confirmacion_y_borra_si_se_acepta(monkeypatch):
    categoria = Categoria(nombre="Dorados", pasos=[])
    monkeypatch.setattr(main_window, "listar_categorias", lambda: [categoria])
    eliminadas = []
    monkeypatch.setattr(main_window, "eliminar_categoria", lambda nombre: eliminadas.append(nombre))
    monkeypatch.setattr(main_window.messagebox, "askyesno", lambda *a, **k: True)

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = main_window.VentanaInicio(root)
        ventana.lista.selection_set(0)
        ventana._eliminar()
        assert eliminadas == ["Dorados"]
    finally:
        root.destroy()
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/ui/test_main_window.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/ui/main_window.py`**

```python
"""Pantalla de Inicio: lista de categorías y acciones principales."""
import tkinter as tk
from tkinter import messagebox

from ..core.categories import eliminar_categoria, listar_categorias
from .widgets import FUENTE_NORMAL, FUENTE_TITULO, boton_grande


class VentanaInicio(tk.Frame):
    def __init__(self, parent, on_nueva=None, on_usar=None, on_editar=None):
        super().__init__(parent, padx=16, pady=16)
        self.on_nueva = on_nueva or (lambda: None)
        self.on_usar = on_usar or (lambda categoria: None)
        self.on_editar = on_editar or (lambda categoria: None)

        tk.Label(self, text="Categorías de carga", font=FUENTE_TITULO).pack(anchor="w")

        self.lista = tk.Listbox(self, font=FUENTE_NORMAL, height=12, exportselection=False)
        self.lista.pack(fill="both", expand=True, pady=(8, 8))
        self.lista.bind("<<ListboxSelect>>", lambda _e: self._actualizar_botones())

        botones = tk.Frame(self)
        botones.pack(fill="x")

        self.boton_nueva = boton_grande(botones, "➕ Nueva categoría", self._nueva)
        self.boton_nueva.pack(side="left", padx=4)
        self.boton_usar = boton_grande(botones, "▶ Usar", self._usar)
        self.boton_usar.pack(side="left", padx=4)
        self.boton_editar = boton_grande(botones, "✏️ Editar pasos", self._editar)
        self.boton_editar.pack(side="left", padx=4)
        self.boton_eliminar = boton_grande(botones, "🗑️ Eliminar", self._eliminar)
        self.boton_eliminar.pack(side="left", padx=4)

        self.categorias = []
        self.recargar()

    def recargar(self):
        self.categorias = listar_categorias()
        self.lista.delete(0, "end")
        for categoria in self.categorias:
            self.lista.insert("end", f"{categoria.nombre} ({len(categoria.pasos)} pasos)")
        self._actualizar_botones()

    def _seleccionada(self):
        seleccion = self.lista.curselection()
        if not seleccion:
            return None
        return self.categorias[seleccion[0]]

    def _actualizar_botones(self):
        estado = "normal" if self._seleccionada() else "disabled"
        self.boton_usar.config(state=estado)
        self.boton_editar.config(state=estado)
        self.boton_eliminar.config(state=estado)

    def _nueva(self):
        self.on_nueva()

    def _usar(self):
        categoria = self._seleccionada()
        if categoria:
            self.on_usar(categoria)

    def _editar(self):
        categoria = self._seleccionada()
        if categoria:
            self.on_editar(categoria)

    def _eliminar(self):
        categoria = self._seleccionada()
        if not categoria:
            return
        if messagebox.askyesno("Confirmar", f"¿Eliminar la categoría '{categoria.nombre}'?"):
            eliminar_categoria(categoria.nombre)
            self.recargar()
```

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/ui/test_main_window.py -v`
Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/ui/main_window.py tests/ui/test_main_window.py
git commit -m "feat: add home screen with category list and actions"
```

---

## Task 15: ui/recorder_toolbar.py — grabador con botones

**Files:**
- Create: `sistema_carga/ui/recorder_toolbar.py`
- Test: `tests/ui/test_recorder_toolbar.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/ui/test_recorder_toolbar.py`:

```python
import tkinter as tk

from sistema_carga.ui.recorder_toolbar import VentanaGrabador


def test_pasos_iniciales_se_muestran_en_la_lista():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}]
        ventana = VentanaGrabador(root, columnas_excel=["Marca"], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        assert ventana.lista_pasos.get(0) == "Tecla: tab"
    finally:
        root.destroy()


def test_elegir_tecla_agrega_paso_y_refresca_lista():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=[], iniciar_grabacion_mouse=False)
        ventanita = tk.Toplevel(root)
        ventana._elegir_tecla("enter", ventanita)
        assert ventana.recorder.obtener_pasos() == [{"action": "key", "value": "enter"}]
        assert ventana.lista_pasos.get(0) == "Tecla: enter"
    finally:
        root.destroy()


def test_borrar_seleccionado_elimina_el_paso():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}, {"action": "key", "value": "enter"}]
        ventana = VentanaGrabador(root, columnas_excel=[], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        ventana.lista_pasos.selection_set(0)
        ventana._borrar_seleccionado()
        assert ventana.recorder.obtener_pasos() == [{"action": "key", "value": "enter"}]
    finally:
        root.destroy()


def test_subir_seleccionado_mueve_el_paso_una_posicion_arriba():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}, {"action": "key", "value": "enter"}]
        ventana = VentanaGrabador(root, columnas_excel=[], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        ventana.lista_pasos.selection_set(1)
        ventana._subir_seleccionado()
        assert ventana.recorder.obtener_pasos() == [
            {"action": "key", "value": "enter"},
            {"action": "key", "value": "tab"},
        ]
        assert ventana.lista_pasos.curselection() == (0,)
    finally:
        root.destroy()


def test_bajar_seleccionado_mueve_el_paso_una_posicion_abajo():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}, {"action": "key", "value": "enter"}]
        ventana = VentanaGrabador(root, columnas_excel=[], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        ventana.lista_pasos.selection_set(0)
        ventana._bajar_seleccionado()
        assert ventana.recorder.obtener_pasos() == [
            {"action": "key", "value": "enter"},
            {"action": "key", "value": "tab"},
        ]
        assert ventana.lista_pasos.curselection() == (1,)
    finally:
        root.destroy()


def test_terminar_llama_al_callback_con_los_pasos_finales():
    recibidos = []
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}]
        ventana = VentanaGrabador(
            root, columnas_excel=[], pasos_iniciales=pasos,
            on_terminar=recibidos.append, iniciar_grabacion_mouse=False,
        )
        ventana._terminar()
        assert recibidos == [[{"action": "key", "value": "tab"}]]
    finally:
        root.destroy()
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/ui/test_recorder_toolbar.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/ui/recorder_toolbar.py`**

```python
"""Ventana flotante para grabar los pasos de una categoría nueva o existente,
más el panel con la lista de pasos grabados en vivo."""
import tkinter as tk
from tkinter import ttk

from ..core.recorder import GuiRecorder, descripcion_paso
from .widgets import FUENTE_NORMAL, boton_grande

FORMATOS = {
    "Texto": None,
    "Entero": ".0f",
    "Decimal (2 lugares)": ".2f",
}

TECLAS_COMUNES = ["tab", "enter", "esc", "up", "down", "left", "right", "backspace", "delete"]


class VentanaGrabador(tk.Toplevel):
    def __init__(self, parent, columnas_excel, pasos_iniciales=None, on_terminar=None, iniciar_grabacion_mouse=True):
        super().__init__(parent)
        self.title("Grabando pasos")
        self.attributes("-topmost", True)
        self.on_terminar = on_terminar or (lambda pasos: None)
        self.columnas_excel = columnas_excel

        self.recorder = GuiRecorder()
        for paso in pasos_iniciales or []:
            self.recorder.pasos.append(paso)

        tk.Label(self, text="Grabando pasos…", font=FUENTE_NORMAL).pack(padx=12, pady=(12, 4))
        botones = tk.Frame(self)
        botones.pack(padx=12, pady=4)
        boton_grande(botones, "📋 Marcar campo del Excel", self._marcar_campo).pack(side="left", padx=4)
        boton_grande(botones, "⌨️ Marcar tecla", self._marcar_tecla).pack(side="left", padx=4)
        boton_grande(botones, "✅ Terminar de grabar", self._terminar).pack(side="left", padx=4)

        self.lista_pasos = tk.Listbox(self, font=FUENTE_NORMAL, width=50, height=12)
        self.lista_pasos.pack(padx=12, pady=(8, 4), fill="both", expand=True)

        botones_paso = tk.Frame(self)
        botones_paso.pack(pady=(0, 12))
        boton_grande(botones_paso, "⬆️ Subir", self._subir_seleccionado).pack(side="left", padx=4)
        boton_grande(botones_paso, "⬇️ Bajar", self._bajar_seleccionado).pack(side="left", padx=4)
        boton_grande(botones_paso, "🗑️ Borrar paso seleccionado", self._borrar_seleccionado).pack(side="left", padx=4)

        self._refrescar_lista()
        if iniciar_grabacion_mouse:
            self.recorder.iniciar()
        self.protocol("WM_DELETE_WINDOW", self._terminar)

    def _refrescar_lista(self):
        self.lista_pasos.delete(0, "end")
        for paso in self.recorder.obtener_pasos():
            self.lista_pasos.insert("end", descripcion_paso(paso))

    def _marcar_campo(self):
        ventana = tk.Toplevel(self)
        ventana.title("Marcar campo del Excel")
        ventana.attributes("-topmost", True)

        tk.Label(ventana, text="Columna:").grid(row=0, column=0, padx=8, pady=8, sticky="w")
        combo_columna = ttk.Combobox(ventana, values=self.columnas_excel, state="readonly")
        combo_columna.grid(row=0, column=1, padx=8, pady=8)

        tk.Label(ventana, text="Formato:").grid(row=1, column=0, padx=8, pady=8, sticky="w")
        combo_formato = ttk.Combobox(ventana, values=list(FORMATOS.keys()), state="readonly")
        combo_formato.set("Texto")
        combo_formato.grid(row=1, column=1, padx=8, pady=8)

        def confirmar():
            columna = combo_columna.get()
            if columna:
                self.recorder.agregar_paso_campo(columna, FORMATOS[combo_formato.get()])
                self._refrescar_lista()
            ventana.destroy()

        boton_grande(ventana, "Agregar", confirmar).grid(row=2, column=0, columnspan=2, pady=8)

    def _marcar_tecla(self):
        ventana = tk.Toplevel(self)
        ventana.title("Marcar tecla")
        ventana.attributes("-topmost", True)
        for tecla in TECLAS_COMUNES:
            boton_grande(ventana, tecla, lambda t=tecla, v=ventana: self._elegir_tecla(t, v)).pack(
                fill="x", padx=8, pady=2
            )

    def _elegir_tecla(self, tecla, ventana):
        self.recorder.agregar_paso_tecla(tecla)
        self._refrescar_lista()
        ventana.destroy()

    def _borrar_seleccionado(self):
        seleccion = self.lista_pasos.curselection()
        if seleccion:
            self.recorder.eliminar_paso(seleccion[0])
            self._refrescar_lista()

    def _mover_seleccionado(self, direccion):
        seleccion = self.lista_pasos.curselection()
        if not seleccion:
            return
        indice = seleccion[0]
        self.recorder.mover_paso(indice, direccion)
        self._refrescar_lista()
        self.lista_pasos.selection_set(indice + direccion)

    def _subir_seleccionado(self):
        self._mover_seleccionado(-1)

    def _bajar_seleccionado(self):
        self._mover_seleccionado(1)

    def _terminar(self):
        self.recorder.detener()
        self.on_terminar(self.recorder.obtener_pasos())
        self.destroy()
```

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/ui/test_recorder_toolbar.py -v`
Expected: `6 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/ui/recorder_toolbar.py tests/ui/test_recorder_toolbar.py
git commit -m "feat: add button-driven step recorder window"
```

---

## Task 16: ui/run_dialog.py — Ejecutar categoría

**Files:**
- Create: `sistema_carga/ui/run_dialog.py`
- Test: `tests/ui/test_run_dialog.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/ui/test_run_dialog.py`:

```python
import tkinter as tk

import pandas as pd

import sistema_carga.ui.run_dialog as run_dialog
from sistema_carga.core.categories import Categoria


def _categoria():
    return Categoria(nombre="Dorados", pasos=[{"action": "type", "value": "{{Marca}}"}])


def test_elegir_excel_con_columnas_faltantes_deshabilita_previsualizar(monkeypatch):
    monkeypatch.setattr(run_dialog.filedialog, "askopenfilename", lambda **k: "datos.xlsx")
    monkeypatch.setattr(run_dialog, "columnas_disponibles", lambda path: ["OtraColumna"])
    monkeypatch.setattr(run_dialog, "columnas_faltantes", lambda usadas, excel: ["Marca"])
    monkeypatch.setattr(run_dialog.messagebox, "showwarning", lambda *a, **k: None)

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana._elegir_excel()
        assert str(ventana.boton_previsualizar.cget("state")) == "disabled"
    finally:
        root.destroy()


def test_elegir_excel_sin_columnas_faltantes_habilita_previsualizar(monkeypatch):
    monkeypatch.setattr(run_dialog.filedialog, "askopenfilename", lambda **k: "datos.xlsx")
    monkeypatch.setattr(run_dialog, "columnas_disponibles", lambda path: ["Marca"])
    monkeypatch.setattr(run_dialog, "columnas_faltantes", lambda usadas, excel: [])

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana._elegir_excel()
        assert str(ventana.boton_previsualizar.cget("state")) == "normal"
    finally:
        root.destroy()


def test_previsualizar_muestra_texto_y_habilita_reproducir(monkeypatch):
    df = pd.DataFrame([{"Marca": "ACME"}])
    monkeypatch.setattr(run_dialog, "leer_dataframe", lambda path: df)
    monkeypatch.setattr(run_dialog, "previsualizar_fila", lambda pasos, fila: ["ACME"])

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana._previsualizar()
        assert "ACME" in ventana.texto_previa.get("1.0", "end")
        assert str(ventana.boton_reproducir.cget("state")) == "normal"
    finally:
        root.destroy()


def test_reproducir_sin_previsualizar_muestra_aviso_y_no_arranca(monkeypatch):
    avisos = []
    monkeypatch.setattr(run_dialog.messagebox, "showwarning", lambda titulo, msg: avisos.append(msg))

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana._reproducir()
        assert ventana.hilo is None
        assert avisos
    finally:
        root.destroy()


def test_reproducir_pasa_la_fila_de_inicio_elegida_al_player(monkeypatch):
    recibido = {}

    class PlayerFalso:
        def __init__(self, pasos, excel_path, fila_inicio, dry, log):
            recibido["fila_inicio"] = fila_inicio

        def reproducir(self):
            pass

    monkeypatch.setattr(run_dialog, "Player", PlayerFalso)

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana.previsualizado = True
        ventana.var_fila_inicio.set(3)
        ventana._reproducir()
        assert recibido["fila_inicio"] == 3
    finally:
        root.destroy()
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/ui/test_run_dialog.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/ui/run_dialog.py`**

```python
"""Ventana para ejecutar una categoría contra un Excel real: selección de
archivo, chequeo de columnas, vista previa obligatoria y controles de
ejecución."""
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

from ..core.excel_utils import columnas_disponibles, columnas_faltantes, leer_dataframe, previsualizar_fila
from ..core.player import Player
from .widgets import FUENTE_NORMAL, boton_grande


class VentanaEjecutar(tk.Toplevel):
    def __init__(self, parent, categoria):
        super().__init__(parent)
        self.title(f"Ejecutar: {categoria.nombre}")
        self.categoria = categoria
        self.excel_path = None
        self.previsualizado = False
        self.player = None
        self.hilo = None
        self.cola_log = queue.Queue()

        self.var_dry = tk.BooleanVar(value=False)
        self.var_fila_inicio = tk.IntVar(value=0)

        tk.Label(self, text=f"Categoría: {categoria.nombre}", font=FUENTE_NORMAL).pack(anchor="w", padx=12, pady=(12, 4))

        fila_excel = tk.Frame(self)
        fila_excel.pack(fill="x", padx=12)
        self.var_excel = tk.StringVar(value="(sin elegir)")
        tk.Label(fila_excel, textvariable=self.var_excel).pack(side="left")
        boton_grande(fila_excel, "Buscar Excel…", self._elegir_excel).pack(side="left", padx=8)

        self.boton_previsualizar = boton_grande(self, "👁️ Ver vista previa", self._previsualizar)
        self.boton_previsualizar.config(state="disabled")
        self.boton_previsualizar.pack(anchor="w", padx=12, pady=8)

        self.texto_previa = tk.Text(self, height=8, font=FUENTE_NORMAL, state="disabled")
        self.texto_previa.pack(fill="both", expand=False, padx=12)

        controles = tk.Frame(self)
        controles.pack(fill="x", padx=12, pady=8)
        tk.Checkbutton(controles, text="Modo prueba (no tipea, solo simula)", variable=self.var_dry).pack(side="left")
        tk.Label(controles, text="Empezar desde fila:").pack(side="left", padx=(16, 4))
        tk.Entry(controles, textvariable=self.var_fila_inicio, width=6).pack(side="left")

        botones = tk.Frame(self)
        botones.pack(padx=12, pady=8)
        self.boton_reproducir = boton_grande(botones, "▶ Reproducir", self._reproducir)
        self.boton_reproducir.config(state="disabled")
        self.boton_reproducir.pack(side="left", padx=4)
        boton_grande(botones, "⏸ Pausar/Reanudar", self._pausar_reanudar).pack(side="left", padx=4)
        boton_grande(botones, "🛑 Detener", self._detener).pack(side="left", padx=4)

        self.log = tk.Text(self, height=10, font=FUENTE_NORMAL)
        self.log.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.bind("<F6>", lambda _e: self._pausar_reanudar())
        self.bind("<Escape>", lambda _e: self._detener())

        self._procesar_cola()

    def _encolar(self, mensaje):
        self.cola_log.put(mensaje)

    def _procesar_cola(self):
        try:
            while True:
                mensaje = self.cola_log.get_nowait()
                self.log.insert("end", mensaje + "\n")
                self.log.see("end")
        except queue.Empty:
            pass
        self.after(120, self._procesar_cola)

    def _elegir_excel(self):
        path = filedialog.askopenfilename(title="Elegí el Excel", filetypes=[("Excel", "*.xlsx *.xls")])
        if not path:
            return
        self.excel_path = path
        self.var_excel.set(path)
        self.previsualizado = False
        self.boton_reproducir.config(state="disabled")

        faltantes = columnas_faltantes(self.categoria.columnas_usadas, columnas_disponibles(path))
        if faltantes:
            messagebox.showwarning("Faltan columnas", f"Al Excel elegido le faltan estas columnas: {', '.join(faltantes)}")
            self.boton_previsualizar.config(state="disabled")
        else:
            self.boton_previsualizar.config(state="normal")

    def _previsualizar(self):
        df = leer_dataframe(self.excel_path)
        primera_fila = {col: df.loc[0, col] for col in df.columns}
        textos = previsualizar_fila(self.categoria.pasos, primera_fila)

        self.texto_previa.config(state="normal")
        self.texto_previa.delete("1.0", "end")
        for texto in textos:
            self.texto_previa.insert("end", f"• {texto}\n")
        self.texto_previa.config(state="disabled")

        self.previsualizado = True
        self.boton_reproducir.config(state="normal")

    def _reproducir(self):
        if not self.previsualizado:
            messagebox.showwarning("Vista previa requerida", "Tenés que ver la vista previa antes de reproducir.")
            return
        if self.hilo and self.hilo.is_alive():
            messagebox.showwarning("En curso", "Ya hay una ejecución en marcha.")
            return
        try:
            self.player = Player(
                self.categoria.pasos,
                self.excel_path,
                fila_inicio=self.var_fila_inicio.get(),
                dry=self.var_dry.get(),
                log=self._encolar,
            )
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        self.hilo = threading.Thread(target=self.player.reproducir, daemon=True)
        self.hilo.start()

    def _pausar_reanudar(self):
        if not self.player:
            return
        if self.player.pausado:
            self.player.reanudar()
        else:
            self.player.pausar()

    def _detener(self):
        if self.player:
            self.player.detener()
```

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/ui/test_run_dialog.py -v`
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add sistema_carga/ui/run_dialog.py tests/ui/test_run_dialog.py
git commit -m "feat: add run screen with mandatory preview before playing"
```

---

## Task 17: app.py — conectar todas las pantallas

**Files:**
- Create: `sistema_carga/app.py`
- Test: `tests/test_app.py`

- [ ] **Step 1: Escribir los tests que fallan**

`tests/test_app.py`:

```python
import tkinter as tk

import sistema_carga.app as app
from sistema_carga.core.categories import Categoria


def test_abrir_nueva_categoria_guarda_y_recarga(monkeypatch):
    monkeypatch.setattr(app.simpledialog, "askstring", lambda *a, **k: "Dorados")
    monkeypatch.setattr(app, "columnas_disponibles", lambda path: ["Marca"])

    guardadas = []
    monkeypatch.setattr(app, "guardar_categoria", lambda categoria: guardadas.append(categoria))

    abiertas = []

    class GrabadorFalso:
        def __init__(self, parent, columnas_excel, pasos_iniciales, on_terminar):
            abiertas.append((columnas_excel, pasos_iniciales))
            on_terminar([{"action": "key", "value": "tab"}])

    monkeypatch.setattr(app, "VentanaGrabador", GrabadorFalso)

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        monkeypatch.setattr(controlador, "_pedir_excel_de_ejemplo", lambda: "datos.xlsx")
        monkeypatch.setattr(controlador.inicio, "recargar", lambda: None)

        controlador.abrir_nueva_categoria()

        assert abiertas == [(["Marca"], [])]
        assert guardadas[0].nombre == "Dorados"
        assert guardadas[0].pasos == [{"action": "key", "value": "tab"}]
    finally:
        root.destroy()


def test_abrir_ejecutar_crea_ventana_ejecutar(monkeypatch):
    creadas = []

    class EjecutarFalso:
        def __init__(self, parent, categoria):
            creadas.append(categoria)

    monkeypatch.setattr(app, "VentanaEjecutar", EjecutarFalso)

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        categoria = Categoria(nombre="Dorados", pasos=[])
        controlador.abrir_ejecutar(categoria)
        assert creadas == [categoria]
    finally:
        root.destroy()
```

- [ ] **Step 2: Correr los tests y verificar que fallan**

Run: `pipenv run python -m pytest tests/test_app.py -v`
Expected: FAIL con `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sistema_carga/app.py`**

```python
"""Punto de entrada de la aplicación: arranca la ventana principal y conecta
las pantallas de grabar pasos y ejecutar categoría."""
import tkinter as tk
from tkinter import filedialog, simpledialog

from .core.categories import Categoria, guardar_categoria
from .core.excel_utils import columnas_disponibles
from .ui.main_window import VentanaInicio
from .ui.recorder_toolbar import VentanaGrabador
from .ui.run_dialog import VentanaEjecutar


class ControladorApp:
    def __init__(self, root):
        self.root = root
        self.inicio = VentanaInicio(
            root, on_nueva=self.abrir_nueva_categoria, on_usar=self.abrir_ejecutar, on_editar=self.abrir_editar
        )
        self.inicio.pack(fill="both", expand=True)

    def _pedir_excel_de_ejemplo(self):
        path = filedialog.askopenfilename(title="Elegí un Excel de ejemplo", filetypes=[("Excel", "*.xlsx *.xls")])
        return path or None

    def abrir_nueva_categoria(self):
        nombre = simpledialog.askstring("Nueva categoría", "Nombre de la categoría:")
        if not nombre:
            return
        excel_ejemplo = self._pedir_excel_de_ejemplo()
        if not excel_ejemplo:
            return
        columnas = columnas_disponibles(excel_ejemplo)
        self._abrir_grabador(Categoria(nombre=nombre, pasos=[]), columnas)

    def abrir_editar(self, categoria):
        excel_ejemplo = self._pedir_excel_de_ejemplo()
        if not excel_ejemplo:
            return
        columnas = columnas_disponibles(excel_ejemplo)
        self._abrir_grabador(categoria, columnas)

    def _abrir_grabador(self, categoria, columnas):
        def al_terminar(pasos):
            categoria.pasos = pasos
            guardar_categoria(categoria)
            self.inicio.recargar()

        VentanaGrabador(self.root, columnas_excel=columnas, pasos_iniciales=categoria.pasos, on_terminar=al_terminar)

    def abrir_ejecutar(self, categoria):
        VentanaEjecutar(self.root, categoria)


def main():
    root = tk.Tk()
    root.title("Sistema de Carga")
    root.geometry("900x600")
    try:
        from tkinter import font as tkfont
        tkfont.nametofont("TkDefaultFont").configure(size=11)
    except Exception:
        pass
    ControladorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Correr los tests de nuevo**

Run: `pipenv run python -m pytest tests/test_app.py -v`
Expected: `2 passed`

- [ ] **Step 5: Correr toda la suite de tests junta**

Run: `pipenv run python -m pytest tests/ -v`
Expected: `70 passed` en total, sumando `core/`, `categorias/`, `ui/`, la raíz de `tests/` y el smoke test.

- [ ] **Step 6: Commit**

```bash
git add sistema_carga/app.py tests/test_app.py
git commit -m "feat: wire home, recorder and run screens into the app entry point"
```

---

## Task 18: Lanzador de doble clic

**Files:**
- Create: `Iniciar Sistema de Carga.bat`

- [ ] **Step 1: Crear el lanzador**

`Iniciar Sistema de Carga.bat` (en la raíz del repo):

```bat
@echo off
cd /d "%~dp0"
pipenv run pythonw -m sistema_carga.app
```

- [ ] **Step 2: Probar el lanzador manualmente**

Run (desde la raíz del repo, en una consola normal para ver errores si los hay durante la prueba):
`pipenv run python -m sistema_carga.app`
Expected: se abre la ventana "Sistema de Carga" con la lista de las 5 categorías migradas.

Después, probar el `.bat` con doble clic desde el explorador de archivos y confirmar que abre la misma ventana sin mostrar consola.

- [ ] **Step 3: Commit**

```bash
git add "Iniciar Sistema de Carga.bat"
git commit -m "chore: add double-click launcher"
```

- [ ] **Step 4 (manual, con confirmación del usuario antes de tocar el Escritorio real): crear el acceso directo**

Este paso modifica el Escritorio real de la máquina — confirmar con el usuario antes de correrlo. Una vez confirmado, desde PowerShell en la raíz del repo:

```powershell
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$env:USERPROFILE\Desktop\Sistema de Carga.lnk")
$Shortcut.TargetPath = "$PWD\Iniciar Sistema de Carga.bat"
$Shortcut.WorkingDirectory = "$PWD"
$Shortcut.Save()
```

Expected: aparece un ícono "Sistema de Carga" en el Escritorio que abre la app con doble clic.

---

## Task 19: Verificación manual de punta a punta

Esta tarea no tiene tests automatizados — cubre lo que la spec pide como "Plan de pruebas" y no se puede validar sin interactuar con la UI real.

- [ ] **Step 1: Correr toda la suite antes de la verificación manual**

Run: `pipenv run python -m pytest tests/ -v`
Expected: todos los tests pasan.

- [ ] **Step 2: Abrir la app y revisar la Pantalla de Inicio**

Run: `pipenv run python -m sistema_carga.app`
Verificar manualmente: aparecen las 5 categorías migradas (Dorados, Panuelos, Marca Modelo, Plasticos, Plateados) con la cantidad de pasos correcta, y los botones "Usar/Editar/Eliminar" están deshabilitados hasta seleccionar una.

- [ ] **Step 3: Probar "Ejecutar" en modo prueba contra un Excel de muestra**

Usar `pruebas/Libro2.xlsx` (o armar un Excel nuevo de 2-3 filas con las columnas de "Dorados": Quantity, FOB, PESO NETO, Marca, Item no.). Elegir la categoría "Dorados" → Usar → elegir ese Excel → confirmar que si faltan columnas se avisa y se bloquea la vista previa → con todas las columnas presentes, tocar "Ver vista previa" y confirmar que el texto mostrado coincide con los valores esperados de la fila 1 → tildar "Modo prueba" → Reproducir → confirmar en el log que se simulan los pasos sin tipear nada real.

- [ ] **Step 4: Probar "Nueva categoría" (grabador) contra un Notepad de prueba**

Abrir el Bloc de notas como "sistema" de prueba. Desde la app, "➕ Nueva categoría" → elegir un Excel de muestra con una columna cualquiera → en la ventana flotante, hacer clic en el Bloc de notas, usar "Marcar campo del Excel" para insertar un placeholder, "Marcar tecla" para insertar un Enter, y un clic de mouse dentro del Bloc de notas (debe grabarse solo) → "Terminar de grabar" → confirmar que la categoría aparece en la Pantalla de Inicio con la cantidad de pasos esperada, y que el JSON generado en `sistema_carga/categorias/` tiene el contenido esperado.

- [ ] **Step 5: Probar pausa y detención durante una ejecución**

Con un Excel de varias filas en modo prueba, arrancar "Reproducir", tocar F6 para pausar/reanudar y confirmar en el log, y tocar Esc (o el botón Detener) para cortar antes de terminar; confirmar el mensaje "❌ Proceso interrumpido." en el log.

- [ ] **Step 6: Prueba supervisada contra el sistema real (opcional, con el usuario final presente)**

Con el sistema SIM real abierto y una fila de datos de prueba (no un envío real), correr una categoría migrada con "Modo prueba" destildado para confirmar que el posicionamiento de los clicks (coordenadas grabadas originalmente en `cargas_individuales/*.py`) sigue siendo válido en la resolución/posición de ventana actual. Si las coordenadas ya no coinciden, será necesario volver a grabar esa categoría con "Editar pasos".

---

## Notas finales

- Los 5 scripts de `cargas_individuales/*.py` y el `sistema_carga/sistema_carga.py` original **no se borran** — quedan como referencia histórica. La fuente de verdad pasa a ser `sistema_carga/categorias/*.json` + la app nueva.
- No se tocan `INFORMATION FOR CUSTOMS DECLARATION.xlsx` ni `Prueba.xlsx`.
- Si en el futuro hace falta soporte para columnas de Excel con nombres variables (mapeo manual por carga), es una extensión de `ui/run_dialog.py` + `core/excel_utils.py`, fuera del alcance de este plan.
