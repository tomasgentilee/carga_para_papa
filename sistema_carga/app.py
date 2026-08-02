"""Punto de entrada de la aplicación: arranca la ventana principal y conecta
las pantallas de grabar pasos y ejecutar categoría."""
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

from .core.categories import Categoria, _slug, guardar_categoria, listar_categorias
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
        self._grabador_abierto = False
        self._ejecutar_abierto = False

    def _pedir_excel_de_ejemplo(self):
        path = filedialog.askopenfilename(title="Elegí un Excel de ejemplo", filetypes=[("Excel", "*.xlsx *.xls")])
        return path or None

    def _leer_columnas(self, excel_path):
        try:
            return columnas_disponibles(excel_path)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo leer el Excel elegido: {e}")
            return None

    def abrir_nueva_categoria(self):
        nombre = simpledialog.askstring("Nueva categoría", "Nombre de la categoría:")
        if not nombre:
            return
        if any(_slug(categoria.nombre) == _slug(nombre) for categoria in listar_categorias()):
            messagebox.showwarning(
                "Ya existe",
                f"Ya existe una categoría llamada '{nombre}'. Usá 'Editar pasos' para modificarla.",
            )
            return
        excel_ejemplo = self._pedir_excel_de_ejemplo()
        if not excel_ejemplo:
            return
        columnas = self._leer_columnas(excel_ejemplo)
        if columnas is None:
            return
        self._abrir_grabador(Categoria(nombre=nombre, pasos=[]), columnas)

    def abrir_editar(self, categoria):
        excel_ejemplo = self._pedir_excel_de_ejemplo()
        if not excel_ejemplo:
            return
        columnas = self._leer_columnas(excel_ejemplo)
        if columnas is None:
            return
        self._abrir_grabador(categoria, columnas)

    def _abrir_grabador(self, categoria, columnas):
        if self._grabador_abierto:
            messagebox.showwarning(
                "Grabador abierto",
                "Ya hay una ventana de grabación abierta. Cerrala antes de abrir otra.",
            )
            return

        def al_terminar(pasos):
            self._grabador_abierto = False
            categoria.pasos = pasos
            guardar_categoria(categoria)
            self.inicio.recargar()

        self._grabador_abierto = True
        VentanaGrabador(self.root, columnas_excel=columnas, pasos_iniciales=categoria.pasos, on_terminar=al_terminar)

    def abrir_ejecutar(self, categoria):
        if self._ejecutar_abierto:
            messagebox.showwarning(
                "Ejecución abierta",
                "Ya hay una ventana de ejecución abierta. Cerrala antes de abrir otra.",
            )
            return

        self._ejecutar_abierto = True
        ventana = VentanaEjecutar(self.root, categoria)

        def al_cerrar():
            self._ejecutar_abierto = False
            ventana.destroy()

        ventana.protocol("WM_DELETE_WINDOW", al_cerrar)


def main():
    root = tk.Tk()
    root.title("Sistema de Carga")
    root.geometry("900x600")
    try:
        from tkinter import font as tkfont
        tkfont.nametofont("TkDefaultFont").configure(size=14)
    except Exception:
        pass
    ControladorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
