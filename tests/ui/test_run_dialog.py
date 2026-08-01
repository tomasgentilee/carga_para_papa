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
