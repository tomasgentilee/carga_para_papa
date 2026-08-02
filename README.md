# carga_para_papa

Sistema de carga automática de datos para declaraciones de aduana. Es una app de
escritorio (Tkinter) para grabar los pasos de llenado de un formulario una sola vez
y después reproducirlos automáticamente fila por fila a partir de un Excel.

## Instalación en una PC nueva

### 1. Requisitos previos

- Windows.
- [Python 3.12](https://www.python.org/downloads/) instalado — al instalar, marcar
  la casilla "Add python.exe to PATH".
- pipenv instalado. Abrir una consola (PowerShell) y correr:

  ```
  pip install pipenv
  ```

### 2. Copiar el proyecto

Copiar (o clonar con git) esta carpeta completa a la PC nueva.

### 3. Instalar las dependencias

Con una consola abierta en la carpeta del proyecto, correr:

```
pipenv install
```

Esto crea un entorno virtual propio de esa PC con todas las librerías necesarias
(pandas, pyautogui, pynput, openpyxl).

### 4. Crear el acceso directo del Escritorio

Con la misma consola (PowerShell) abierta en la carpeta del proyecto, pegar y
ejecutar:

```powershell
$venv = (pipenv --venv)
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$env:USERPROFILE\Desktop\Sistema de Carga.lnk")
$Shortcut.TargetPath = "$venv\Scripts\pythonw.exe"
$Shortcut.Arguments = "-m sistema_carga.app"
$Shortcut.WorkingDirectory = "$PWD"
$Shortcut.Save()
```

Esto crea el ícono "Sistema de Carga" en el Escritorio. De ahí en adelante, doble
clic en ese ícono abre la app directamente, sin ventanas de consola.

> **Nota sobre `Iniciar Sistema de Carga.bat`:** ese archivo, en la raíz del repo,
> tiene la ruta al entorno virtual escrita a mano — funciona solo en la PC donde fue
> creado, porque pipenv genera una carpeta de entorno distinta en cada máquina. En
> una PC nueva no va a andar tal cual: hay que regenerar el acceso directo con el
> script del paso 4 (o editar el `.bat` a mano, reemplazando la ruta por la que
> devuelve `pipenv --venv` en esa PC). Además, al abrirlo con doble clic, un `.bat`
> siempre muestra brevemente una ventana de consola negra — por eso el acceso
> directo del paso 4 es la forma recomendada para el uso diario.

## Uso diario

1. Doble clic en el ícono "Sistema de Carga" del Escritorio.
2. Elegir una categoría de la lista y tocar "▶ Usar" para cargar un Excel y
   reproducir los pasos, o "➕ Nueva categoría" para grabar una nueva.
