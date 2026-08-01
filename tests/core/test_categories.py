from sistema_carga.core.categories import (
    Categoria,
    guardar_categoria,
    cargar_categoria,
    listar_categorias,
    eliminar_categoria,
)


def test_columnas_usadas_se_derivan_de_los_pasos():
    categoria = Categoria(
        nombre="Dorados",
        pasos=[
            {"action": "type", "value": "{{FOB:.2f}}"},
            {"action": "key", "value": "tab"},
            {"action": "type", "value": "{{Marca}}"},
        ],
    )
    assert categoria.columnas_usadas == ["FOB", "Marca"]


def test_guardar_y_cargar_categoria(tmp_path):
    categoria = Categoria(nombre="Dorados", pasos=[{"action": "key", "value": "tab"}])
    guardar_categoria(categoria, directorio=tmp_path)

    cargada = cargar_categoria("Dorados", directorio=tmp_path)

    assert cargada.nombre == "Dorados"
    assert cargada.pasos == [{"action": "key", "value": "tab"}]


def test_guardar_categoria_usa_nombre_de_archivo_en_minusculas(tmp_path):
    categoria = Categoria(nombre="Marca Modelo", pasos=[])
    path = guardar_categoria(categoria, directorio=tmp_path)
    assert path.name == "marca_modelo.json"


def test_listar_categorias_vacio_sin_carpeta(tmp_path):
    assert listar_categorias(directorio=tmp_path / "no_existe") == []


def test_listar_categorias_devuelve_todas_las_guardadas(tmp_path):
    guardar_categoria(Categoria(nombre="Dorados", pasos=[]), directorio=tmp_path)
    guardar_categoria(Categoria(nombre="Panuelos", pasos=[]), directorio=tmp_path)

    nombres = sorted(c.nombre for c in listar_categorias(directorio=tmp_path))

    assert nombres == ["Dorados", "Panuelos"]


def test_eliminar_categoria_borra_el_archivo(tmp_path):
    guardar_categoria(Categoria(nombre="Dorados", pasos=[]), directorio=tmp_path)
    eliminar_categoria("Dorados", directorio=tmp_path)
    assert listar_categorias(directorio=tmp_path) == []


def test_eliminar_categoria_inexistente_no_lanza_error(tmp_path):
    eliminar_categoria("NoExiste", directorio=tmp_path)
