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
