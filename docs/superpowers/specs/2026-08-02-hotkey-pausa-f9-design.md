# Hotkey global de pausa: agregar F9 — Diseño

**Fecha:** 2026-08-02
**Estado:** Aprobado, pendiente de plan de implementación

## Contexto

`VentanaEjecutar` (sistema_carga/ui/run_dialog.py) escucha globalmente la tecla
Pausa/Break (`keyboard.Key.pause`, vía `pynput.keyboard.Listener`) para
pausar/reanudar la reproducción aunque el foco esté en la ventana del sistema de
destino (SIM), no en la app. El usuario final no tiene tecla Pausa/Break en su
teclado, así que necesita una alternativa.

## Objetivo

Agregar `F9` como segundo disparador del mismo hotkey global de pausar/reanudar,
sin quitar Pausa/Break ni tocar el atajo local `F6` (que solo funciona con foco en
la ventana del grabador) ni `Escape` (detener).

## No-objetivos

- No se reemplaza Pausa/Break; F9 se suma como alternativa.
- No se hace configurable la tecla (no hay UI de preferencias); F9 queda
  hardcodeada junto a Pausa/Break en el mismo listener.

## Diseño

- `_on_tecla_global` (run_dialog.py:172) pasa a disparar `_pausar_reanudar()` si
  `key == keyboard.Key.pause` **o** `key == keyboard.Key.f9`.
- El texto de ayuda (run_dialog.py:63-67) se actualiza para mencionar ambas
  teclas: "Pausa/Break o F9".
- Sin cambios en `Player`, en el bind local `<F6>`, ni en la lógica de
  inicio/detención del listener (`_iniciar_hotkey_pausa`/`_detener_hotkey_pausa`).

## Plan de pruebas

- Extender la prueba existente de alternancia pausar/reanudar
  (`test_tecla_pausa_global_alterna_pausar_y_reanudar` en
  tests/ui/test_run_dialog.py) o agregar una análoga para `keyboard.Key.f9`.
- Verificar que `test_tecla_distinta_de_pausa_no_altera_el_estado` (con
  `keyboard.Key.esc`) sigue pasando sin cambios.
