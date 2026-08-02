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
