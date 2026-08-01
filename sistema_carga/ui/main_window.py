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
