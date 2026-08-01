"""Estilos compartidos: fuente grande y botones grandes para accesibilidad."""
from tkinter import ttk

FUENTE_NORMAL = ("Segoe UI", 12)
FUENTE_BOTON = ("Segoe UI", 12, "bold")
FUENTE_TITULO = ("Segoe UI", 16, "bold")


def boton_grande(parent, texto, comando, **kwargs) -> ttk.Button:
    estilo = ttk.Style()
    estilo.configure("Grande.TButton", font=FUENTE_BOTON, padding=10)
    return ttk.Button(parent, text=texto, command=comando, style="Grande.TButton", **kwargs)
