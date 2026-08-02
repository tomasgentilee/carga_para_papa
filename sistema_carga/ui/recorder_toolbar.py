"""Ventana flotante para grabar los pasos de una categoría nueva o existente,
más el panel con la lista de pasos grabados en vivo."""
import tkinter as tk
from tkinter import ttk

from ..core.recorder import GuiRecorder, descripcion_paso
from .widgets import FUENTE_NORMAL, boton_grande

FORMATOS = {
    "Texto": None,
    "Entero": ".0f",
    "Decimal (2 lugares)": ".2f",
}

TECLAS_COMUNES = ["tab", "enter", "esc", "up", "down", "left", "right", "backspace", "delete"]


class VentanaGrabador(tk.Toplevel):
    def __init__(self, parent, columnas_excel, pasos_iniciales=None, on_terminar=None, iniciar_grabacion_mouse=True):
        super().__init__(parent)
        self.title("Grabando pasos")
        self.attributes("-topmost", True)
        self.on_terminar = on_terminar or (lambda pasos: None)
        self.columnas_excel = columnas_excel

        self.recorder = GuiRecorder()
        self.recorder.debe_ignorar_click = self._click_en_interfaz_propia
        for paso in pasos_iniciales or []:
            self.recorder.pasos.append(paso)

        # Ventanas propias (esta + diálogos hijos abiertos) cuya área se
        # excluye de la grabación, para que operar la toolbar no genere
        # pasos de click espurios.
        self._ventanas_hijas = []
        self._rects_propios = []

        tk.Label(self, text="Grabando pasos…", font=FUENTE_NORMAL).pack(padx=12, pady=(12, 4))
        botones = tk.Frame(self)
        botones.pack(padx=12, pady=4)
        boton_grande(botones, "📋 Marcar campo del Excel", self._marcar_campo).pack(side="left", padx=4)
        boton_grande(botones, "⌨️ Marcar tecla", self._marcar_tecla).pack(side="left", padx=4)
        boton_grande(botones, "✅ Terminar de grabar", self._terminar).pack(side="left", padx=4)

        self.lista_pasos = tk.Listbox(self, font=FUENTE_NORMAL, width=50, height=12)
        self.lista_pasos.pack(padx=12, pady=(8, 4), fill="both", expand=True)

        botones_paso = tk.Frame(self)
        botones_paso.pack(pady=(0, 12))
        boton_grande(botones_paso, "⬆️ Subir", self._subir_seleccionado).pack(side="left", padx=4)
        boton_grande(botones_paso, "⬇️ Bajar", self._bajar_seleccionado).pack(side="left", padx=4)
        boton_grande(botones_paso, "🗑️ Borrar paso seleccionado", self._borrar_seleccionado).pack(side="left", padx=4)

        self._refrescar_lista()
        self._actualizar_rects_propios()
        if iniciar_grabacion_mouse:
            self.recorder.iniciar()
            self._sondear_geometria()
        self.protocol("WM_DELETE_WINDOW", self._terminar)

    def _refrescar_lista(self):
        self.lista_pasos.delete(0, "end")
        for paso in self.recorder.obtener_pasos():
            self.lista_pasos.insert("end", descripcion_paso(paso))

    def _actualizar_rects_propios(self):
        self._ventanas_hijas = [v for v in self._ventanas_hijas if v.winfo_exists()]
        rects = []
        for ventana in [self, *self._ventanas_hijas]:
            ventana.update_idletasks()
            x1 = ventana.winfo_rootx()
            y1 = ventana.winfo_rooty()
            rects.append((x1, y1, x1 + ventana.winfo_width(), y1 + ventana.winfo_height()))
        self._rects_propios = rects

    def _click_en_interfaz_propia(self, x, y):
        return any(x1 <= x <= x2 and y1 <= y <= y2 for x1, y1, x2, y2 in self._rects_propios)

    def _sondear_geometria(self):
        if not self.winfo_exists():
            return
        self._actualizar_rects_propios()
        self.after(300, self._sondear_geometria)

    def _marcar_campo(self):
        ventana = tk.Toplevel(self)
        ventana.title("Marcar campo del Excel")
        ventana.attributes("-topmost", True)
        self._ventanas_hijas.append(ventana)
        self._actualizar_rects_propios()

        tk.Label(ventana, text="Columna:").grid(row=0, column=0, padx=8, pady=8, sticky="w")
        combo_columna = ttk.Combobox(ventana, values=self.columnas_excel, state="readonly")
        combo_columna.grid(row=0, column=1, padx=8, pady=8)

        tk.Label(ventana, text="Formato:").grid(row=1, column=0, padx=8, pady=8, sticky="w")
        combo_formato = ttk.Combobox(ventana, values=list(FORMATOS.keys()), state="readonly")
        combo_formato.set("Texto")
        combo_formato.grid(row=1, column=1, padx=8, pady=8)

        def confirmar():
            columna = combo_columna.get()
            if columna:
                self.recorder.agregar_paso_campo(columna, FORMATOS[combo_formato.get()])
                self._refrescar_lista()
            ventana.destroy()
            self._actualizar_rects_propios()

        boton_grande(ventana, "Agregar", confirmar).grid(row=2, column=0, columnspan=2, pady=8)

    def _marcar_tecla(self):
        ventana = tk.Toplevel(self)
        ventana.title("Marcar tecla")
        ventana.attributes("-topmost", True)
        self._ventanas_hijas.append(ventana)
        self._actualizar_rects_propios()
        for tecla in TECLAS_COMUNES:
            boton_grande(ventana, tecla, lambda t=tecla, v=ventana: self._elegir_tecla(t, v)).pack(
                fill="x", padx=8, pady=2
            )

    def _elegir_tecla(self, tecla, ventana):
        self.recorder.agregar_paso_tecla(tecla)
        self._refrescar_lista()
        ventana.destroy()
        self._actualizar_rects_propios()

    def _borrar_seleccionado(self):
        seleccion = self.lista_pasos.curselection()
        if seleccion:
            self.recorder.eliminar_paso(seleccion[0])
            self._refrescar_lista()

    def _mover_seleccionado(self, direccion):
        seleccion = self.lista_pasos.curselection()
        if not seleccion:
            return
        indice = seleccion[0]
        nuevo_indice = indice + direccion
        if not (0 <= nuevo_indice < len(self.recorder.obtener_pasos())):
            return
        self.recorder.mover_paso(indice, direccion)
        self._refrescar_lista()
        self.lista_pasos.selection_set(nuevo_indice)

    def _subir_seleccionado(self):
        self._mover_seleccionado(-1)

    def _bajar_seleccionado(self):
        self._mover_seleccionado(1)

    def _terminar(self):
        self.recorder.detener()
        self.on_terminar(self.recorder.obtener_pasos())
        self.destroy()
