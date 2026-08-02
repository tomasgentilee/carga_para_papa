"""Ventana para ejecutar una categoría contra un Excel real: selección de
archivo, chequeo de columnas, vista previa obligatoria y controles de
ejecución."""
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

from pynput import keyboard

from ..core.excel_utils import columnas_disponibles, columnas_faltantes, leer_dataframe, previsualizar_fila
from ..core.player import Player
from .widgets import FUENTE_NORMAL, boton_grande


class VentanaEjecutar(tk.Toplevel):
    def __init__(self, parent, categoria):
        super().__init__(parent)
        self.title(f"Ejecutar: {categoria.nombre}")
        self.categoria = categoria
        self.excel_path = None
        self.previsualizado = False
        self.player = None
        self.hilo = None
        self.cola_log = queue.Queue()
        # Escucha global (funciona aunque el foco esté en otra ventana,
        # porque durante la reproducción el mouse/teclado controla la app
        # de destino, no esta ventana) para poder pausar de emergencia.
        self._listener_pausa = None

        self.var_dry = tk.BooleanVar(value=False)
        self.var_fila_inicio = tk.IntVar(value=0)

        tk.Label(self, text=f"Categoría: {categoria.nombre}", font=FUENTE_NORMAL).pack(anchor="w", padx=12, pady=(12, 4))

        fila_excel = tk.Frame(self)
        fila_excel.pack(fill="x", padx=12)
        self.var_excel = tk.StringVar(value="(sin elegir)")
        tk.Label(fila_excel, textvariable=self.var_excel).pack(side="left")
        boton_grande(fila_excel, "Buscar Excel…", self._elegir_excel).pack(side="left", padx=8)

        self.boton_previsualizar = boton_grande(self, "👁️ Ver vista previa", self._previsualizar)
        self.boton_previsualizar.config(state="disabled")
        self.boton_previsualizar.pack(anchor="w", padx=12, pady=8)

        self.texto_previa = tk.Text(self, height=8, font=FUENTE_NORMAL, state="disabled")
        self.texto_previa.pack(fill="both", expand=False, padx=12)

        controles = tk.Frame(self)
        controles.pack(fill="x", padx=12, pady=8)
        tk.Checkbutton(controles, text="Modo prueba (no tipea, solo simula)", variable=self.var_dry).pack(side="left")
        tk.Label(controles, text="Empezar desde fila:").pack(side="left", padx=(16, 4))
        tk.Entry(controles, textvariable=self.var_fila_inicio, width=6).pack(side="left")

        botones = tk.Frame(self)
        botones.pack(padx=12, pady=8)
        self.boton_reproducir = boton_grande(botones, "▶ Reproducir", self._reproducir)
        self.boton_reproducir.config(state="disabled")
        self.boton_reproducir.pack(side="left", padx=4)
        boton_grande(botones, "⏸ Pausar/Reanudar", self._pausar_reanudar).pack(side="left", padx=4)
        boton_grande(botones, "🛑 Detener", self._detener).pack(side="left", padx=4)

        tk.Label(
            self,
            text="Tip: la tecla Pausa/Break o F9 del teclado pausa o reanuda la ejecución aunque el foco esté en otra ventana.",
            font=FUENTE_NORMAL,
        ).pack(anchor="w", padx=12)

        self.log = tk.Text(self, height=10, font=FUENTE_NORMAL)
        self.log.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.bind("<F6>", lambda _e: self._pausar_reanudar())
        self.bind("<Escape>", lambda _e: self._detener())

        self._procesar_cola()

    def _encolar(self, mensaje):
        self.cola_log.put(mensaje)

    def _procesar_cola(self):
        try:
            while True:
                mensaje = self.cola_log.get_nowait()
                self.log.insert("end", mensaje + "\n")
                self.log.see("end")
        except queue.Empty:
            pass
        self.after(120, self._procesar_cola)

    def _elegir_excel(self):
        path = filedialog.askopenfilename(title="Elegí el Excel", filetypes=[("Excel", "*.xlsx *.xls")])
        if not path:
            return
        self.excel_path = path
        self.var_excel.set(path)
        self.previsualizado = False
        self.boton_reproducir.config(state="disabled")

        faltantes = columnas_faltantes(self.categoria.columnas_usadas, columnas_disponibles(path))
        if faltantes:
            messagebox.showwarning("Faltan columnas", f"Al Excel elegido le faltan estas columnas: {', '.join(faltantes)}")
            self.boton_previsualizar.config(state="disabled")
        else:
            self.boton_previsualizar.config(state="normal")

    def _previsualizar(self):
        df = leer_dataframe(self.excel_path)
        if df.empty:
            messagebox.showwarning("Sin datos", "El Excel elegido no tiene filas de datos.")
            return
        indice = self.var_fila_inicio.get()
        if indice < 0 or indice >= len(df):
            messagebox.showwarning(
                "Fila fuera de rango",
                f"El Excel tiene {len(df)} filas de datos; 'Empezar desde fila' tiene que estar entre 0 y {len(df) - 1}.",
            )
            return
        fila = {col: df.loc[indice, col] for col in df.columns}
        textos = previsualizar_fila(self.categoria.pasos, fila)

        self.texto_previa.config(state="normal")
        self.texto_previa.delete("1.0", "end")
        for texto in textos:
            self.texto_previa.insert("end", f"• {texto}\n")
        self.texto_previa.config(state="disabled")

        self.previsualizado = True
        self.boton_reproducir.config(state="normal")

    def _reproducir(self):
        if not self.previsualizado:
            messagebox.showwarning("Vista previa requerida", "Tenés que ver la vista previa antes de reproducir.")
            return
        if self.hilo and self.hilo.is_alive():
            messagebox.showwarning("En curso", "Ya hay una ejecución en marcha.")
            return
        try:
            self.player = Player(
                self.categoria.pasos,
                self.excel_path,
                fila_inicio=self.var_fila_inicio.get(),
                dry=self.var_dry.get(),
                log=self._encolar,
            )
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        def _correr():
            try:
                self.player.reproducir()
            except Exception as e:
                self._encolar(f"❌ Error: {e}")
            finally:
                self._detener_hotkey_pausa()

        self._iniciar_hotkey_pausa()
        self.hilo = threading.Thread(target=_correr, daemon=True)
        self.hilo.start()

    def _iniciar_hotkey_pausa(self):
        if self._listener_pausa is not None:
            return
        self._listener_pausa = keyboard.Listener(on_press=self._on_tecla_global)
        self._listener_pausa.start()

    def _detener_hotkey_pausa(self):
        if self._listener_pausa is not None:
            self._listener_pausa.stop()
            self._listener_pausa = None

    def _on_tecla_global(self, key):
        if key == keyboard.Key.pause or key == keyboard.Key.f9:
            self._pausar_reanudar()

    def _pausar_reanudar(self):
        if not self.player:
            return
        if self.player.pausado:
            self.player.reanudar()
        else:
            self.player.pausar()

    def _detener(self):
        if self.player:
            self.player.detener()
