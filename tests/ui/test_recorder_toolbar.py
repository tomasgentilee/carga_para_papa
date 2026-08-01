import tkinter as tk

from sistema_carga.ui.recorder_toolbar import VentanaGrabador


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
