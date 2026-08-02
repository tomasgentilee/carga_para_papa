import tkinter as tk
from tkinter import ttk

from pynput import mouse

from sistema_carga.ui.recorder_toolbar import TECLAS_COMUNES, VentanaGrabador


def test_pasos_iniciales_se_muestran_en_la_lista():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}]
        ventana = VentanaGrabador(root, columnas_excel=["Marca"], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        assert ventana.lista_pasos.get(0) == "Tecla: tab"
    finally:
        root.destroy()


def test_elegir_tecla_agrega_paso_y_refresca_lista():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=[], iniciar_grabacion_mouse=False)
        ventanita = tk.Toplevel(root)
        ventana._elegir_tecla("enter", ventanita)
        assert ventana.recorder.obtener_pasos() == [{"action": "key", "value": "enter"}]
        assert ventana.lista_pasos.get(0) == "Tecla: enter"
    finally:
        root.destroy()


def test_borrar_seleccionado_elimina_el_paso():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}, {"action": "key", "value": "enter"}]
        ventana = VentanaGrabador(root, columnas_excel=[], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        ventana.lista_pasos.selection_set(0)
        ventana._borrar_seleccionado()
        assert ventana.recorder.obtener_pasos() == [{"action": "key", "value": "enter"}]
    finally:
        root.destroy()


def test_subir_seleccionado_mueve_el_paso_una_posicion_arriba():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}, {"action": "key", "value": "enter"}]
        ventana = VentanaGrabador(root, columnas_excel=[], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        ventana.lista_pasos.selection_set(1)
        ventana._subir_seleccionado()
        assert ventana.recorder.obtener_pasos() == [
            {"action": "key", "value": "enter"},
            {"action": "key", "value": "tab"},
        ]
        assert ventana.lista_pasos.curselection() == (0,)
    finally:
        root.destroy()


def test_bajar_seleccionado_mueve_el_paso_una_posicion_abajo():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}, {"action": "key", "value": "enter"}]
        ventana = VentanaGrabador(root, columnas_excel=[], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        ventana.lista_pasos.selection_set(0)
        ventana._bajar_seleccionado()
        assert ventana.recorder.obtener_pasos() == [
            {"action": "key", "value": "enter"},
            {"action": "key", "value": "tab"},
        ]
        assert ventana.lista_pasos.curselection() == (1,)
    finally:
        root.destroy()


def test_subir_seleccionado_en_el_primero_mantiene_la_seleccion_y_el_orden():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}, {"action": "key", "value": "enter"}]
        ventana = VentanaGrabador(root, columnas_excel=[], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        ventana.lista_pasos.selection_set(0)
        ventana._subir_seleccionado()
        assert ventana.recorder.obtener_pasos() == pasos
        assert ventana.lista_pasos.curselection() == (0,)
    finally:
        root.destroy()


def test_bajar_seleccionado_en_el_ultimo_mantiene_la_seleccion_y_el_orden():
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}, {"action": "key", "value": "enter"}]
        ventana = VentanaGrabador(root, columnas_excel=[], pasos_iniciales=pasos, iniciar_grabacion_mouse=False)
        ventana.lista_pasos.selection_set(1)
        ventana._bajar_seleccionado()
        assert ventana.recorder.obtener_pasos() == pasos
        assert ventana.lista_pasos.curselection() == (1,)
    finally:
        root.destroy()


def test_marcar_campo_agrega_paso_con_columna_y_formato_elegidos():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=["Marca", "Modelo"], iniciar_grabacion_mouse=False)
        antes = set(ventana.winfo_children())
        ventana._marcar_campo()
        nuevas = [w for w in ventana.winfo_children() if w not in antes]
        assert len(nuevas) == 1
        dialogo = nuevas[0]

        combo_columna = dialogo.grid_slaves(row=0, column=1)[0]
        combo_formato = dialogo.grid_slaves(row=1, column=1)[0]
        boton_agregar = dialogo.grid_slaves(row=2)[0]

        combo_columna.set("Modelo")
        combo_formato.set("Entero")
        boton_agregar.invoke()

        assert ventana.recorder.obtener_pasos() == [{"action": "type", "value": "{{Modelo:.0f}}"}]
        assert ventana.lista_pasos.get(0) == "Escribe: {{Modelo:.0f}}"
    finally:
        root.destroy()


def test_marcar_campo_sin_columna_elegida_no_agrega_paso():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=["Marca"], iniciar_grabacion_mouse=False)
        antes = set(ventana.winfo_children())
        ventana._marcar_campo()
        dialogo = [w for w in ventana.winfo_children() if w not in antes][0]

        boton_agregar = dialogo.grid_slaves(row=2)[0]
        boton_agregar.invoke()

        assert ventana.recorder.obtener_pasos() == []
    finally:
        root.destroy()


def test_marcar_tecla_abre_ventana_con_un_boton_por_cada_tecla_comun():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=[], iniciar_grabacion_mouse=False)
        antes = set(ventana.winfo_children())
        ventana._marcar_tecla()
        nuevas = [w for w in ventana.winfo_children() if w not in antes]
        assert len(nuevas) == 1
        dialogo = nuevas[0]

        botones = [w for w in dialogo.winfo_children() if isinstance(w, ttk.Button)]
        assert [b["text"] for b in botones] == TECLAS_COMUNES

        botones[0].invoke()
        assert ventana.recorder.obtener_pasos() == [{"action": "key", "value": TECLAS_COMUNES[0]}]
    finally:
        root.destroy()


def test_click_sin_marcar_no_se_graba():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=[], iniciar_grabacion_mouse=False)
        ventana.recorder._on_click(123, 456, mouse.Button.left, True)
        assert ventana.recorder.obtener_pasos() == []
    finally:
        root.destroy()


def test_marcar_click_arma_el_grabador_y_muestra_estado():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=[], iniciar_grabacion_mouse=False)
        ventana._marcar_click()
        assert ventana.recorder.armado is True
        assert ventana.var_estado.get() != ""
    finally:
        root.destroy()


def test_click_capturado_tras_marcar_refresca_lista_y_limpia_estado():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=[], iniciar_grabacion_mouse=False)
        ventana._marcar_click()
        ventana.recorder._on_click(123, 456, mouse.Button.left, True)
        ventana._procesar_cola_clicks()

        assert ventana.recorder.obtener_pasos() == [
            {"action": "click", "x": 123, "y": 456, "button": "left", "clicks": 1}
        ]
        assert ventana.lista_pasos.get(0) == "Clic left en (123, 456)"
        assert ventana.var_estado.get() == ""
    finally:
        root.destroy()


def test_segundo_click_sin_volver_a_marcar_no_se_graba():
    root = tk.Tk()
    root.withdraw()
    try:
        ventana = VentanaGrabador(root, columnas_excel=[], iniciar_grabacion_mouse=False)
        ventana._marcar_click()
        ventana.recorder._on_click(123, 456, mouse.Button.left, True)
        ventana.recorder._on_click(789, 10, mouse.Button.left, True)
        assert ventana.recorder.obtener_pasos() == [
            {"action": "click", "x": 123, "y": 456, "button": "left", "clicks": 1}
        ]
    finally:
        root.destroy()


def test_terminar_llama_al_callback_con_los_pasos_finales():
    recibidos = []
    root = tk.Tk()
    root.withdraw()
    try:
        pasos = [{"action": "key", "value": "tab"}]
        ventana = VentanaGrabador(
            root, columnas_excel=[], pasos_iniciales=pasos,
            on_terminar=recibidos.append, iniciar_grabacion_mouse=False,
        )
        ventana._terminar()
        assert recibidos == [[{"action": "key", "value": "tab"}]]
    finally:
        root.destroy()
