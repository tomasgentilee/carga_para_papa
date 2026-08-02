"""Graba los pasos de una categoría nueva: clicks de mouse automáticos +
pasos insertados manualmente desde los botones de la toolbar."""
from typing import Callable, Dict, List, Optional

from pynput import mouse

class GuiRecorder:
    def __init__(self):
        self.pasos: List[Dict] = []
        self._mouse_listener: Optional[mouse.Listener] = None
        # Permite que la UI marque zonas (p. ej. la propia ventana del
        # grabador) donde los clicks no deben grabarse como pasos.
        self.debe_ignorar_click: Optional[Callable[[int, int], bool]] = None

    def iniciar(self):
        self._mouse_listener = mouse.Listener(on_click=self._on_click)
        self._mouse_listener.start()

    def detener(self):
        if self._mouse_listener is not None:
            self._mouse_listener.stop()
            self._mouse_listener = None

    def _on_click(self, x, y, button, pressed):
        if not pressed:
            return
        if self.debe_ignorar_click and self.debe_ignorar_click(x, y):
            return
        boton = "left"
        if button == mouse.Button.right:
            boton = "right"
        elif button == mouse.Button.middle:
            boton = "middle"
        self.pasos.append({"action": "click", "x": int(x), "y": int(y), "button": boton, "clicks": 1})

    def agregar_paso_campo(self, columna: str, formato: Optional[str] = None):
        valor = "{{" + columna + (f":{formato}" if formato else "") + "}}"
        self.pasos.append({"action": "type", "value": valor})

    def agregar_paso_tecla(self, tecla: str):
        self.pasos.append({"action": "key", "value": tecla})

    def eliminar_paso(self, indice: int):
        del self.pasos[indice]

    def mover_paso(self, indice: int, direccion: int):
        nuevo = indice + direccion
        if 0 <= nuevo < len(self.pasos):
            self.pasos[indice], self.pasos[nuevo] = self.pasos[nuevo], self.pasos[indice]

    def obtener_pasos(self) -> List[Dict]:
        return list(self.pasos)

def descripcion_paso(paso: Dict) -> str:
    accion = paso.get("action")
    if accion == "type":
        return f"Escribe: {paso['value']}"
    if accion == "key":
        return f"Tecla: {paso['value']}"
    if accion == "click":
        return f"Clic {paso.get('button', 'left')} en ({paso['x']}, {paso['y']})"
    if accion == "sleep":
        return f"Espera {paso.get('seconds', 0.2)}s"
    if accion == "hotkey":
        return f"Combinación: {'+'.join(paso['keys'])}"
    return f"Acción desconocida: {accion}"
