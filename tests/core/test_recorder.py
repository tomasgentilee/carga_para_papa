from pynput import mouse

from sistema_carga.core.recorder import GuiRecorder, descripcion_paso

def test_agregar_paso_campo_sin_formato():
    recorder = GuiRecorder()
    recorder.agregar_paso_campo("Marca")
    assert recorder.obtener_pasos() == [{"action": "type", "value": "{{Marca}}"}]

def test_agregar_paso_campo_con_formato():
    recorder = GuiRecorder()
    recorder.agregar_paso_campo("FOB", ".2f")
    assert recorder.obtener_pasos() == [{"action": "type", "value": "{{FOB:.2f}}"}]

def test_agregar_paso_tecla():
    recorder = GuiRecorder()
    recorder.agregar_paso_tecla("tab")
    assert recorder.obtener_pasos() == [{"action": "key", "value": "tab"}]

def test_eliminar_paso():
    recorder = GuiRecorder()
    recorder.agregar_paso_tecla("tab")
    recorder.agregar_paso_tecla("enter")
    recorder.eliminar_paso(0)
    assert recorder.obtener_pasos() == [{"action": "key", "value": "enter"}]

def test_mover_paso_respeta_limites():
    recorder = GuiRecorder()
    recorder.agregar_paso_tecla("tab")
    recorder.agregar_paso_tecla("enter")

    recorder.mover_paso(0, -1)
    assert recorder.obtener_pasos() == [
        {"action": "key", "value": "tab"},
        {"action": "key", "value": "enter"},
    ]

    recorder.mover_paso(0, 1)
    assert recorder.obtener_pasos() == [
        {"action": "key", "value": "enter"},
        {"action": "key", "value": "tab"},
    ]

def test_on_click_sin_armar_no_agrega_paso():
    recorder = GuiRecorder()
    recorder._on_click(100, 200, mouse.Button.left, True)
    assert recorder.obtener_pasos() == []

def test_armar_siguiente_click_permite_grabar_el_proximo_click():
    recorder = GuiRecorder()
    recorder.armar_siguiente_click()
    recorder._on_click(100, 200, mouse.Button.left, True)
    assert recorder.obtener_pasos() == [{"action": "click", "x": 100, "y": 200, "button": "left", "clicks": 1}]

def test_on_click_se_desarma_despues_de_grabar_un_click():
    recorder = GuiRecorder()
    recorder.armar_siguiente_click()
    recorder._on_click(100, 200, mouse.Button.left, True)
    recorder._on_click(300, 400, mouse.Button.left, True)
    assert recorder.obtener_pasos() == [{"action": "click", "x": 100, "y": 200, "button": "left", "clicks": 1}]

def test_on_click_ignora_el_evento_de_soltar_aunque_este_armado():
    recorder = GuiRecorder()
    recorder.armar_siguiente_click()
    recorder._on_click(100, 200, mouse.Button.left, False)
    assert recorder.obtener_pasos() == []
    assert recorder.armado is True

def test_on_click_detecta_boton_derecho():
    recorder = GuiRecorder()
    recorder.armar_siguiente_click()
    recorder._on_click(1, 2, mouse.Button.right, True)
    assert recorder.obtener_pasos()[0]["button"] == "right"

def test_on_click_grabado_avisa_por_callback():
    recorder = GuiRecorder()
    avisos = []
    recorder.on_click_grabado = lambda: avisos.append(True)
    recorder.armar_siguiente_click()
    recorder._on_click(1, 2, mouse.Button.left, True)
    assert avisos == [True]

def test_on_click_sin_armar_no_llama_callback():
    recorder = GuiRecorder()
    avisos = []
    recorder.on_click_grabado = lambda: avisos.append(True)
    recorder._on_click(1, 2, mouse.Button.left, True)
    assert avisos == []


def test_descripcion_paso_para_cada_accion():
    assert descripcion_paso({"action": "type", "value": "{{FOB}}"}) == "Escribe: {{FOB}}"
    assert descripcion_paso({"action": "key", "value": "tab"}) == "Tecla: tab"
    assert descripcion_paso({"action": "click", "x": 1, "y": 2, "button": "left"}) == "Clic left en (1, 2)"
    assert descripcion_paso({"action": "sleep", "seconds": 1}) == "Espera 1s"
    assert descripcion_paso({"action": "hotkey", "keys": ["ctrl", "s"]}) == "Combinación: ctrl+s"
