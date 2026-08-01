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
