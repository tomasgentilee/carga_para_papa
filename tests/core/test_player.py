import pandas as pd
import pytest

from sistema_carga.core.player import Player

PASOS_SIMPLES = [{"action": "type", "value": "{{Marca}}"}, {"action": "key", "value": "tab"}]


def _crear_excel(tmp_path, filas, nombre="datos.xlsx"):
    path = tmp_path / nombre
    pd.DataFrame(filas).to_excel(path, index=False)
    return path


def test_player_lanza_error_si_no_hay_filas(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "ACME"}])
    with pytest.raises(ValueError):
        Player(PASOS_SIMPLES, path, limite=0, countdown=0)


def test_player_reproduce_todas_las_filas_en_dry_run(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "ACME"}, {"Marca": "Globex"}])
    mensajes = []
    player = Player(PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0, log=mensajes.append)

    player.reproducir()

    assert any("Fila 1/2" in m for m in mensajes)
    assert any("Fila 2/2" in m for m in mensajes)
    assert any("Carga automática completada" in m for m in mensajes)


def test_player_respeta_fila_inicio_y_limite(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "A"}, {"Marca": "B"}, {"Marca": "C"}])
    mensajes = []
    player = Player(
        PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0,
        fila_inicio=1, limite=1, log=mensajes.append,
    )

    player.reproducir()

    assert any("'B'" in m for m in mensajes)
    assert not any("'A'" in m for m in mensajes)
    assert not any("'C'" in m for m in mensajes)

def test_player_loguea_el_numero_de_fila_real_cuando_hay_fila_inicio(tmp_path):
    # Si arranca desde la fila 1 (0-indexada, la "B"), el log tiene que
    # mostrar "Fila 2/3" y "Fila 3/3" -- no reiniciar el contador a 1, porque
    # eso hace parecer que "empezar desde fila" no tuvo ningún efecto.
    path = _crear_excel(tmp_path, [{"Marca": "A"}, {"Marca": "B"}, {"Marca": "C"}])
    mensajes = []
    player = Player(
        PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0,
        fila_inicio=1, log=mensajes.append,
    )

    player.reproducir()

    assert any("Fila 2/3" in m for m in mensajes)
    assert any("Fila 3/3" in m for m in mensajes)
    assert not any("Fila 1/3" in m for m in mensajes)


def test_player_avisa_columnas_faltantes(tmp_path):
    path = _crear_excel(tmp_path, [{"OtraColumna": "X"}])
    mensajes = []
    player = Player(PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0, log=mensajes.append)

    player.reproducir()

    assert any("Columnas faltantes" in m for m in mensajes)


def test_detener_antes_de_reproducir_corta_de_inmediato(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "A"}, {"Marca": "B"}])
    mensajes = []
    player = Player(PASOS_SIMPLES, path, dry=True, countdown=0, delay_entre_filas=0, log=mensajes.append)

    player.detener()
    player.reproducir()

    assert not any("Fila 1/2" in m for m in mensajes)
    assert any("interrumpido" in m for m in mensajes)


def test_pausar_y_reanudar_cambian_el_estado(tmp_path):
    path = _crear_excel(tmp_path, [{"Marca": "A"}])
    player = Player(PASOS_SIMPLES, path, dry=True, countdown=0, log=lambda m: None)

    player.pausar()
    assert player.pausado is True

    player.reanudar()
    assert player.pausado is False


def test_player_preserva_tipo_entero_en_columnas_todas_numericas(tmp_path):
    path = _crear_excel(tmp_path, [{"Cantidad": 5, "Precio": 1.5}])
    mensajes = []
    pasos = [{"action": "type", "value": "{{Cantidad}}"}]
    player = Player(pasos, path, dry=True, countdown=0, delay_entre_filas=0, log=mensajes.append)

    player.reproducir()

    assert any("'5'" in m for m in mensajes)
    assert not any("'5.0'" in m for m in mensajes)
