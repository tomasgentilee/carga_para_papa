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
