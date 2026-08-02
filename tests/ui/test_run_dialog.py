import threading
import tkinter as tk

import pandas as pd
from pynput import keyboard

import sistema_carga.ui.run_dialog as run_dialog
from sistema_carga.core.categories import Categoria


class ListenerDeTecladoFalso:
    """Reemplaza pynput.keyboard.Listener en los tests: no engancha nada a
    nivel de sistema operativo, solo guarda el callback para poder simular
    eventos de tecla llamándolo directamente."""

    instancias = []

    def __init__(self, on_press=None):
        self.on_press = on_press
        self.iniciado = False
        self.detenido = False
        ListenerDeTecladoFalso.instancias.append(self)

    def start(self):
        self.iniciado = True

    def stop(self):
        self.detenido = True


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


def test_previsualizar_usa_la_fila_de_inicio_elegida(monkeypatch):
    df = pd.DataFrame([{"Marca": "A"}, {"Marca": "B"}, {"Marca": "C"}])
    monkeypatch.setattr(run_dialog, "leer_dataframe", lambda path: df)

    filas_recibidas = []
    monkeypatch.setattr(
        run_dialog, "previsualizar_fila",
        lambda pasos, fila: filas_recibidas.append(fila) or [fila["Marca"]],
    )

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana.var_fila_inicio.set(2)
        ventana._previsualizar()

        assert filas_recibidas == [{"Marca": "C"}]
        assert "C" in ventana.texto_previa.get("1.0", "end")
    finally:
        root.destroy()


def test_previsualizar_fila_de_inicio_fuera_de_rango_muestra_aviso(monkeypatch):
    df = pd.DataFrame([{"Marca": "A"}, {"Marca": "B"}])
    monkeypatch.setattr(run_dialog, "leer_dataframe", lambda path: df)

    avisos = []
    monkeypatch.setattr(run_dialog.messagebox, "showwarning", lambda titulo, msg: avisos.append(msg))

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana.var_fila_inicio.set(5)
        ventana._previsualizar()

        assert avisos
        assert ventana.previsualizado is False
        assert str(ventana.boton_reproducir.cget("state")) == "disabled"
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


def test_error_en_hilo_de_reproduccion_se_reporta_en_la_cola_de_log(monkeypatch):
    class PlayerQueRevienta:
        def __init__(self, pasos, excel_path, fila_inicio, dry, log):
            pass

        def reproducir(self):
            raise RuntimeError("boom")

    monkeypatch.setattr(run_dialog, "Player", PlayerQueRevienta)

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana.previsualizado = True
        ventana._reproducir()
        ventana.hilo.join(timeout=2)

        assert not ventana.hilo.is_alive()
        ventana._procesar_cola()
        contenido = ventana.log.get("1.0", "end")
        assert "boom" in contenido
    finally:
        root.destroy()


def test_reproducir_inicia_el_listener_global_de_la_tecla_pausa(monkeypatch):
    ListenerDeTecladoFalso.instancias.clear()
    monkeypatch.setattr(run_dialog.keyboard, "Listener", ListenerDeTecladoFalso)

    class PlayerQueEspera:
        instancias = []

        def __init__(self, pasos, excel_path, fila_inicio, dry, log):
            self.evento_continuar = threading.Event()
            PlayerQueEspera.instancias.append(self)

        def reproducir(self):
            self.evento_continuar.wait(timeout=2)

    monkeypatch.setattr(run_dialog, "Player", PlayerQueEspera)

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana.previsualizado = True
        ventana._reproducir()

        # El player todavía no terminó (está esperando el evento), así que
        # el listener global tiene que seguir activo en este punto.
        assert ventana._listener_pausa is not None
        assert ventana._listener_pausa.iniciado is True
        assert ventana._listener_pausa.on_press == ventana._on_tecla_global
    finally:
        PlayerQueEspera.instancias[-1].evento_continuar.set()
        ventana.hilo.join(timeout=2)
        root.destroy()


def test_listener_de_pausa_se_detiene_cuando_termina_la_reproduccion(monkeypatch):
    ListenerDeTecladoFalso.instancias.clear()
    monkeypatch.setattr(run_dialog.keyboard, "Listener", ListenerDeTecladoFalso)

    class PlayerFalso:
        def __init__(self, pasos, excel_path, fila_inicio, dry, log):
            pass

        def reproducir(self):
            pass

    monkeypatch.setattr(run_dialog, "Player", PlayerFalso)

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana.previsualizado = True
        ventana._reproducir()
        listener = ListenerDeTecladoFalso.instancias[-1]
        ventana.hilo.join(timeout=2)

        assert listener.detenido is True
        assert ventana._listener_pausa is None
    finally:
        root.destroy()


def test_tecla_pausa_global_alterna_pausar_y_reanudar():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())

        class PlayerFalso:
            def __init__(self):
                self.pausado = False
                self.llamadas = []

            def pausar(self):
                self.pausado = True
                self.llamadas.append("pausar")

            def reanudar(self):
                self.pausado = False
                self.llamadas.append("reanudar")

        ventana.player = PlayerFalso()
        ventana._on_tecla_global(keyboard.Key.pause)
        assert ventana.player.llamadas == ["pausar"]

        ventana._on_tecla_global(keyboard.Key.pause)
        assert ventana.player.llamadas == ["pausar", "reanudar"]
    finally:
        root.destroy()


def test_tecla_f9_alterna_pausar_y_reanudar():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())

        class PlayerFalso:
            def __init__(self):
                self.pausado = False
                self.llamadas = []

            def pausar(self):
                self.pausado = True
                self.llamadas.append("pausar")

            def reanudar(self):
                self.pausado = False
                self.llamadas.append("reanudar")

        ventana.player = PlayerFalso()
        ventana._on_tecla_global(keyboard.Key.f9)
        assert ventana.player.llamadas == ["pausar"]

        ventana._on_tecla_global(keyboard.Key.f9)
        assert ventana.player.llamadas == ["pausar", "reanudar"]
    finally:
        root.destroy()


def test_tecla_distinta_de_pausa_no_altera_el_estado():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())

        class PlayerFalso:
            def __init__(self):
                self.pausado = False
                self.llamadas = []

            def pausar(self):
                self.llamadas.append("pausar")

            def reanudar(self):
                self.llamadas.append("reanudar")

        ventana.player = PlayerFalso()
        ventana._on_tecla_global(keyboard.Key.esc)
        assert ventana.player.llamadas == []
    finally:
        root.destroy()


def test_previsualizar_excel_sin_filas_muestra_aviso_y_no_habilita_reproducir(monkeypatch):
    avisos = []
    df_vacio = pd.DataFrame(columns=["Marca"])
    monkeypatch.setattr(run_dialog, "leer_dataframe", lambda path: df_vacio)
    monkeypatch.setattr(run_dialog.messagebox, "showwarning", lambda titulo, msg: avisos.append(msg))

    root = tk.Tk()
    root.withdraw()
    try:
        ventana = run_dialog.VentanaEjecutar(root, _categoria())
        ventana.excel_path = "datos.xlsx"
        ventana._previsualizar()

        assert avisos
        assert ventana.previsualizado is False
        assert str(ventana.boton_reproducir.cget("state")) == "disabled"
    finally:
        root.destroy()
