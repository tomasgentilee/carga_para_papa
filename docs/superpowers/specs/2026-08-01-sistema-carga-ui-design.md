# Sistema de carga con UI para pasos nuevos — Diseño

**Fecha:** 2026-08-01
**Estado:** Aprobado, pendiente de plan de implementación

## Contexto

Hoy existen dos generaciones de herramientas para automatizar la carga de datos en el
sistema de aduana (SIM), vía `pyautogui`/`pynput`:

1. `sistema_carga/sistema_carga.py`: un reproductor genérico que lee un Excel + una
   macro JSON (lista de acciones `type`/`key`/`click`/`hotkey`/`sleep`, con placeholders
   `{{Columna:formato}}`), con un grabador de macros por teclas F7-F10 y una mini GUI
   Tkinter (Reproducir/Pausa/Abortar/Grabar).
2. `cargas_individuales/*.py`: 5 scripts sueltos, uno por categoría de producto
   (dorados, marca_modelo, pañuelos, plasticos, plateados), con la secuencia de
   tabs/enters/clicks hardcodeada a mano en Python.

El usuario final de la herramienta (el papá del dueño del repo) no programa y va a
crear categorías nuevas sin ayuda. El flujo actual de grabación (teclas F7-F10 +
`input()` en consola, alt-tabbeando entre el sistema real y la consola) no es viable
para uso autónomo.

## Objetivo

Reemplazar ambas generaciones por una sola app de escritorio en Tkinter que permita:

- Elegir y ejecutar una categoría existente contra un Excel real, con vista previa
  obligatoria antes de tipear datos reales.
- Crear o editar una categoría grabando los pasos con una ventana flotante de botones
  grandes, sin consola ni edición manual de JSON.
- Arrancar con las 5 categorías existentes ya migradas y listas para usar.
- Abrirse con doble clic desde un acceso directo de escritorio, sin consola visible.

## No-objetivos (fuera de alcance)

- Sin base de datos: la persistencia sigue siendo JSON (categorías) + Excel (datos).
- Sin multiusuario ni componente en la nube; todo corre localmente en la PC del
  usuario final.
- No se modifican `INFORMATION FOR CUSTOMS DECLARATION.xlsx` ni `Prueba.xlsx` — se
  asume que no son parte del flujo automatizado (son referencia/pruebas manuales).
- No se agrega reconocimiento de columnas variables por Excel: se asume que cada
  categoría usa siempre los mismos nombres de columna (confirmado por el usuario).
- No se cambia el motor de automatización (`pyautogui`/`pynput`) ni el formato de
  acciones (`type`/`key`/`click`/`hotkey`/`sleep`); se reutiliza tal cual.

## Arquitectura

Un solo proceso Python + Tkinter (stdlib), sin dependencias nuevas respecto al
`Pipfile` actual (`pandas`, `pyautogui`, `pynput`, `openpyxl`). Se elige Tkinter sobre
CustomTkinter o una UI web local porque:

- Es stdlib: no agrega superficie de empaquetado ni riesgo de romperse en la PC del
  usuario final.
- Permite una ventana "siempre visible" (`-topmost`) confiable durante la grabación,
  algo que una UI web en el navegador no garantiza (el navegador puede competir por
  el foco justo cuando la automatización necesita que no lo haga).

### Estructura de carpetas propuesta

```
sistema_carga/
  app.py                     # entry point, arranca la ventana principal
  core/
    steps.py                 # run_action, extract_placeholders, normalize_decimal_like
                              #   (portado de sistema_carga.py, sin cambios de lógica)
    categories.py             # cargar/guardar/listar/eliminar categorías (JSON)
    excel_utils.py             # leer Excel, listar columnas, normalizar valores
    player.py                  # clase Player (iteración de filas, pausa/abort, dry-run)
    recorder.py                 # GuiRecorder: graba clicks de mouse + acciones marcadas
                              #   por botones de la toolbar (reemplaza MacroRecorder)
  ui/
    main_window.py             # Pantalla de Inicio: lista de categorías + acciones
    recorder_toolbar.py         # ventana flotante topmost + panel de pasos en vivo
    run_dialog.py                # selección de Excel, chequeo de columnas, vista previa,
                              #   controles de ejecución, log
    widgets.py                   # estilos compartidos (fuente grande, botones grandes)
  categorias/
    dorados.json
    marca_modelo.json
    panuelos.json
    plasticos.json
    plateados.json
  Iniciar Sistema de Carga.bat  # lanzador de doble clic (pipenv run pythonw app.py)
```

`sistema_carga.py` (el archivo actual) se conserva sin tocar como referencia hasta que
la nueva app esté validada; se puede eliminar en una limpieza posterior.

## Modelo de datos: categoría

Cada categoría es un archivo JSON en `sistema_carga/categorias/`. Extiende el formato
de macro actual con metadata legible:

```json
{
  "nombre": "Dorados",
  "columnas_usadas": ["Quantity", "FOB", "PESO NETO", "Marca", "Item no."],
  "pasos": [
    { "action": "type", "value": "{{Quantity}}" },
    { "action": "key", "value": "tab" },
    { "action": "type", "value": "{{FOB:.2f}}" },
    { "action": "click", "x": 617, "y": 691, "button": "left", "clicks": 1 }
  ]
}
```

- `columnas_usadas` se deriva de los placeholders presentes en `pasos` (se puede
  recalcular al guardar; no es fuente de verdad, es para mostrar en la UI).
- El formato de cada paso (`action`, `value`/`x`/`y`/`button`/`clicks`/`keys`/`seconds`)
  es idéntico al que ya interpreta `run_action` en `sistema_carga.py`, para poder
  reutilizar esa función sin reescribirla.

## Pantallas y flujos

### 1. Inicio

Lista de categorías (nombre + cantidad de pasos), cada una con botones grandes:

- **▶ Usar** → abre la pantalla de Ejecutar con esta categoría preseleccionada.
- **✏️ Editar pasos** → abre el editor de pasos sobre la categoría existente.
- **🗑️ Eliminar** → pide confirmación, borra el JSON.
- **➕ Nueva categoría** → pide un nombre y arranca el flujo de grabación.

Todo el texto en español, fuente mínima 14pt, botones grandes (accesibilidad para un
usuario no técnico).

### 2. Grabar / editar pasos

Al crear una categoría nueva (o continuar una existente):

1. Se pide un Excel de ejemplo (para leer los nombres de columna disponibles).
2. Se abre:
   - Una **ventana flotante siempre-visible** (topmost), pequeña, con 3 botones:
     - **"📋 Marcar campo del Excel"**: pausa momentáneamente el registro de teclas,
       abre un diálogo con la lista de columnas leídas del Excel de ejemplo (elegir de
       una lista, no escribir) + un combo de formato opcional (Texto / Entero /
       Decimal 2 lugares). Al confirmar, inserta el paso `type` con el placeholder
       correspondiente.
     - **"⌨️ Marcar tecla"**: abre un diálogo con botones para las teclas más
       comunes (Tab, Enter, flechas, Escape, etc.) en vez de requerir un atajo de
       teclado.
     - **"✅ Terminar de grabar"**: detiene la grabación y guarda.
   - Los clics de mouse se siguen grabando automáticamente en segundo plano (igual
     que hoy con el listener de `pynput`), sin necesidad de un botón.
   - Un **panel de pasos en vivo** (no topmost, se puede mover a un costado) que
     muestra cada paso grabado en lenguaje llano ("Escribe: {{FOB}}", "Tecla: tab",
     "Clic izquierdo en (617, 691)"), con un botón 🗑 por fila para borrar ese paso
     puntual si hubo un error.
3. Al terminar, se guarda el JSON de la categoría (recalculando `columnas_usadas`) y
   se vuelve a la pantalla de Inicio.

"Editar pasos" reabre este mismo flujo sobre los pasos ya existentes de una categoría,
permitiendo borrar pasos puntuales, reordenar (subir/bajar), o seguir grabando desde
el final de la lista.

### 3. Ejecutar categoría

1. Categoría preseleccionada (si se vino de "▶ Usar") o elegible de una lista.
2. Selección del Excel real de datos ("Buscar…").
3. Chequeo automático: si al Excel le falta alguna columna que la categoría necesita
   (según `columnas_usadas`), se muestra un aviso claro y se bloquea la ejecución
   hasta que se resuelva (cambiar de Excel o cancelar).
4. **Vista previa obligatoria**: se muestran, en una lista de solo lectura, los
   valores reales que se van a tipear para la fila 1 (cada paso `type` resuelto
   contra esa fila). El botón "Reproducir" permanece deshabilitado hasta que el
   usuario haya visto esta vista previa.
5. Controles de ejecución:
   - ▶ Reproducir
   - ⏸ Pausar/Reanudar (también atajo F6)
   - 🛑 Detener (también atajo Esc)
   - Casilla "Modo prueba (no tipea, solo simula)" — dry-run, ya existente hoy.
   - Campo opcional "Empezar desde fila N" — para reanudar tras una interrupción.
6. Log en vivo (igual que hoy): fila X de Y, avisos de columnas faltantes por fila,
   resultado final ✅/❌.

## Migración de categorías existentes

Se convierten a mano los 5 scripts de `cargas_individuales/*.py` al formato de
categoría JSON descripto arriba, preservando exactamente la secuencia de
teclas/clicks/placeholders que ya tienen hoy (columnas: `Quantity`, `FOB`,
`PESO NETO` o `C.Estadistica` según el script, `porcentaje`, `Marca`, `Item no.`).
Quedan disponibles en `sistema_carga/categorias/` desde el primer arranque de la app
nueva. Los scripts originales en `cargas_individuales/` no se borran; quedan de
respaldo.

## Seguridad / manejo de errores

- Vista previa obligatoria antes de habilitar "Reproducir" (ver Pantalla 3).
- Aviso y bloqueo si faltan columnas requeridas por la categoría elegida.
- Pausa (F6) y Detener (Esc) accesibles en todo momento, incluidos durante la
  grabación de pasos nuevos.
- El modo prueba (dry-run) sigue disponible para simular una categoría completa
  contra datos reales sin tipear nada, tal como hoy.
- Los errores de lectura de Excel/categoría se muestran como mensaje claro en
  español (`messagebox`), nunca como traceback en pantalla.

## Empaquetado y lanzamiento

Acceso directo de escritorio (o archivo `.bat`) que ejecuta
`pipenv run pythonw sistema_carga/app.py`, sin ventana de consola visible. Se
descarta un `.exe` vía PyInstaller para esta primera versión: evita falsos positivos
de antivirus por ejecutables sin firmar y no aporta beneficio real dado que Pipenv ya
está configurado en la máquina.

## Plan de pruebas

- Pruebas manuales guiadas (no hay entorno de CI ni sistema real accesible para
  pruebas automatizadas): verificar cada pantalla contra un Excel de prueba
  (`pruebas/Libro2.xlsx` o uno nuevo) y una ventana de texto simple en vez del
  sistema SIM real, usando el modo prueba (dry-run) para validar la secuencia de
  pasos sin escribir nada.
- Verificar que las 5 categorías migradas reproduzcan exactamente los mismos pasos
  que los scripts originales (comparación manual paso a paso contra el código
  fuente de `cargas_individuales/*.py`).
- Verificar el bloqueo de "Reproducir" cuando faltan columnas, y que la vista previa
  muestre los valores correctos para la fila 1.
