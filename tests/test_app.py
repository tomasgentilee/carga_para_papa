import tkinter as tk

import pytest

import sistema_carga.app as app
from sistema_carga.core.categories import Categoria


def test_abrir_nueva_categoria_guarda_y_recarga(monkeypatch):
    monkeypatch.setattr(app.simpledialog, "askstring", lambda *a, **k: "Dorados")
    monkeypatch.setattr(app, "listar_categorias", lambda: [])
    monkeypatch.setattr(app, "columnas_disponibles", lambda path: ["Marca"])

    guardadas = []
    monkeypatch.setattr(app, "guardar_categoria", lambda categoria: guardadas.append(categoria))

    abiertas = []

    class GrabadorFalso:
        def __init__(self, parent, columnas_excel, pasos_iniciales, on_terminar):
            abiertas.append((columnas_excel, pasos_iniciales))
            on_terminar([{"action": "key", "value": "tab"}])

    monkeypatch.setattr(app, "VentanaGrabador", GrabadorFalso)

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        monkeypatch.setattr(controlador, "_pedir_excel_de_ejemplo", lambda: "datos.xlsx")
        monkeypatch.setattr(controlador.inicio, "recargar", lambda: None)

        controlador.abrir_nueva_categoria()

        assert abiertas == [(["Marca"], [])]
        assert guardadas[0].nombre == "Dorados"
        assert guardadas[0].pasos == [{"action": "key", "value": "tab"}]
    finally:
        root.destroy()


def test_abrir_ejecutar_crea_ventana_ejecutar(monkeypatch):
    creadas = []

    class EjecutarFalso:
        def __init__(self, parent, categoria):
            creadas.append(categoria)

        def protocol(self, *a, **k):
            pass

        def destroy(self):
            pass

    monkeypatch.setattr(app, "VentanaEjecutar", EjecutarFalso)

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        categoria = Categoria(nombre="Dorados", pasos=[])
        controlador.abrir_ejecutar(categoria)
        assert creadas == [categoria]
    finally:
        root.destroy()


def test_abrir_nueva_categoria_con_nombre_existente_muestra_aviso_y_no_abre_grabador(monkeypatch):
    monkeypatch.setattr(app.simpledialog, "askstring", lambda *a, **k: "Dorados")
    monkeypatch.setattr(
        app, "listar_categorias", lambda: [Categoria(nombre="Dorados", pasos=[{"action": "key", "value": "tab"}])]
    )

    avisos = []
    monkeypatch.setattr(app.messagebox, "showwarning", lambda titulo, msg: avisos.append(msg))

    pedidos_excel = []

    abiertas = []

    class GrabadorFalso:
        def __init__(self, parent, columnas_excel, pasos_iniciales, on_terminar):
            abiertas.append((columnas_excel, pasos_iniciales))

    monkeypatch.setattr(app, "VentanaGrabador", GrabadorFalso)

    guardadas = []
    monkeypatch.setattr(app, "guardar_categoria", lambda categoria: guardadas.append(categoria))

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        monkeypatch.setattr(
            controlador, "_pedir_excel_de_ejemplo", lambda: pedidos_excel.append(1) or "datos.xlsx"
        )

        controlador.abrir_nueva_categoria()

        assert avisos
        assert abiertas == []
        assert guardadas == []
        assert pedidos_excel == []
    finally:
        root.destroy()


@pytest.mark.parametrize("nombre_variante", ["dorados", "DORADOS", " Dorados ", "dorados ", "  DoRados  "])
def test_abrir_nueva_categoria_con_variante_de_nombre_existente_muestra_aviso_y_no_abre_grabador(
    monkeypatch, nombre_variante
):
    # guardar_categoria persiste según _slug(nombre) (minúsculas, sin espacios de
    # sobra), así que el chequeo de duplicados tiene que usar la misma
    # normalización o una variante de mayúsculas/espacios pisaría el archivo
    # existente sin avisar.
    monkeypatch.setattr(app.simpledialog, "askstring", lambda *a, **k: nombre_variante)
    monkeypatch.setattr(
        app, "listar_categorias", lambda: [Categoria(nombre="Dorados", pasos=[{"action": "key", "value": "tab"}])]
    )

    avisos = []
    monkeypatch.setattr(app.messagebox, "showwarning", lambda titulo, msg: avisos.append(msg))

    pedidos_excel = []

    abiertas = []

    class GrabadorFalso:
        def __init__(self, parent, columnas_excel, pasos_iniciales, on_terminar):
            abiertas.append((columnas_excel, pasos_iniciales))

    monkeypatch.setattr(app, "VentanaGrabador", GrabadorFalso)

    guardadas = []
    monkeypatch.setattr(app, "guardar_categoria", lambda categoria: guardadas.append(categoria))

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        monkeypatch.setattr(
            controlador, "_pedir_excel_de_ejemplo", lambda: pedidos_excel.append(1) or "datos.xlsx"
        )

        controlador.abrir_nueva_categoria()

        assert avisos
        assert abiertas == []
        assert guardadas == []
        assert pedidos_excel == []
    finally:
        root.destroy()


def test_abrir_nueva_categoria_excel_invalido_muestra_error_y_no_abre_grabador(monkeypatch):
    monkeypatch.setattr(app.simpledialog, "askstring", lambda *a, **k: "CategoriaNueva")
    monkeypatch.setattr(app, "listar_categorias", lambda: [])

    def columnas_que_revienta(path):
        raise ValueError("Archivo inválido")

    monkeypatch.setattr(app, "columnas_disponibles", columnas_que_revienta)

    errores = []
    monkeypatch.setattr(app.messagebox, "showerror", lambda titulo, msg: errores.append(msg))

    abiertas = []

    class GrabadorFalso:
        def __init__(self, parent, columnas_excel, pasos_iniciales, on_terminar):
            abiertas.append((columnas_excel, pasos_iniciales))

    monkeypatch.setattr(app, "VentanaGrabador", GrabadorFalso)

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        monkeypatch.setattr(controlador, "_pedir_excel_de_ejemplo", lambda: "no_es_excel.txt")

        controlador.abrir_nueva_categoria()

        assert errores
        assert abiertas == []
    finally:
        root.destroy()


def test_abrir_editar_excel_invalido_muestra_error_y_no_abre_grabador(monkeypatch):
    def columnas_que_revienta(path):
        raise ValueError("Archivo inválido")

    monkeypatch.setattr(app, "columnas_disponibles", columnas_que_revienta)

    errores = []
    monkeypatch.setattr(app.messagebox, "showerror", lambda titulo, msg: errores.append(msg))

    abiertas = []

    class GrabadorFalso:
        def __init__(self, parent, columnas_excel, pasos_iniciales, on_terminar):
            abiertas.append((columnas_excel, pasos_iniciales))

    monkeypatch.setattr(app, "VentanaGrabador", GrabadorFalso)

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        monkeypatch.setattr(controlador, "_pedir_excel_de_ejemplo", lambda: "no_es_excel.txt")

        controlador.abrir_editar(Categoria(nombre="Dorados", pasos=[]))

        assert errores
        assert abiertas == []
    finally:
        root.destroy()


def test_abrir_nueva_categoria_dos_veces_no_abre_dos_grabadores(monkeypatch):
    monkeypatch.setattr(app.simpledialog, "askstring", lambda *a, **k: "CategoriaNueva")
    monkeypatch.setattr(app, "listar_categorias", lambda: [])
    monkeypatch.setattr(app, "columnas_disponibles", lambda path: ["Marca"])
    monkeypatch.setattr(app, "guardar_categoria", lambda categoria: None)

    instancias = []
    terminadores = []

    class GrabadorFalso:
        def __init__(self, parent, columnas_excel, pasos_iniciales, on_terminar):
            instancias.append(self)
            terminadores.append(on_terminar)

    monkeypatch.setattr(app, "VentanaGrabador", GrabadorFalso)

    avisos = []
    monkeypatch.setattr(app.messagebox, "showwarning", lambda titulo, msg: avisos.append(msg))

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        monkeypatch.setattr(controlador, "_pedir_excel_de_ejemplo", lambda: "datos.xlsx")
        monkeypatch.setattr(controlador.inicio, "recargar", lambda: None)

        controlador.abrir_nueva_categoria()
        assert len(instancias) == 1

        # Segundo intento mientras el primer grabador sigue abierto: no debe abrir otro.
        controlador.abrir_nueva_categoria()
        assert len(instancias) == 1
        assert avisos

        # Se termina de grabar el primero (como haría VentanaGrabador._terminar real).
        terminadores[0]([{"action": "key", "value": "tab"}])

        # Ahora sí se puede abrir un grabador nuevo.
        controlador.abrir_nueva_categoria()
        assert len(instancias) == 2
    finally:
        root.destroy()


def test_abrir_ejecutar_dos_veces_no_abre_dos_ventanas(monkeypatch):
    instancias = []
    protocolos = []

    class EjecutarFalso:
        def __init__(self, parent, categoria):
            instancias.append(categoria)

        def protocol(self, nombre, callback):
            protocolos.append(callback)

        def destroy(self):
            pass

    monkeypatch.setattr(app, "VentanaEjecutar", EjecutarFalso)

    avisos = []
    monkeypatch.setattr(app.messagebox, "showwarning", lambda titulo, msg: avisos.append(msg))

    root = tk.Tk()
    root.withdraw()
    try:
        controlador = app.ControladorApp(root)
        categoria = Categoria(nombre="Dorados", pasos=[])

        controlador.abrir_ejecutar(categoria)
        assert len(instancias) == 1

        # Segundo intento mientras la primera ventana sigue abierta: no debe abrir otra.
        controlador.abrir_ejecutar(categoria)
        assert len(instancias) == 1
        assert avisos

        # Se cierra la ventana abierta (como haría un clic en la X).
        protocolos[0]()

        # Ahora sí se puede abrir una ventana nueva.
        controlador.abrir_ejecutar(categoria)
        assert len(instancias) == 2
    finally:
        root.destroy()
