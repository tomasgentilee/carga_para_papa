"""Reproduce los pasos de una categoría fila por fila contra un Excel."""
import time
from typing import Callable, Dict, List, Optional

from .excel_utils import leer_dataframe
from .steps import extract_placeholders, run_action

COUNTDOWN_SEGUNDOS = 3


class Player:
    def __init__(
        self,
        pasos: List[Dict],
        excel_path,
        sheet=0,
        delay_entre_filas: float = 1.2,
        fila_inicio: int = 0,
        limite: Optional[int] = None,
        dry: bool = False,
        log: Callable[[str], None] = print,
        countdown: float = COUNTDOWN_SEGUNDOS,
    ):
        self.pasos = pasos
        self.delay_entre_filas = delay_entre_filas
        self.dry = dry
        self.log = log
        self.countdown = countdown
        self.fila_inicio = fila_inicio

        self.pausado = False
        self.abortado = False

        self.df = leer_dataframe(excel_path, sheet=sheet)
        self.total_filas_excel = len(self.df)
        if fila_inicio > 0:
            self.df = self.df.iloc[fila_inicio:].reset_index(drop=True)
        if limite is not None:
            self.df = self.df.iloc[:limite].reset_index(drop=True)

        if len(self.df) == 0:
            raise ValueError("No hay filas para procesar con los filtros actuales.")

    def pausar(self):
        self.pausado = True
        self.log("⏸️  Pausa")

    def reanudar(self):
        self.pausado = False
        self.log("▶️  Reanudar")

    def detener(self):
        self.abortado = True
        self.log("🛑  Detenido.")

    def _esperar_si_pausado(self):
        while self.pausado and not self.abortado:
            time.sleep(0.1)

    def reproducir(self):
        total = len(self.df)
        self.log(f"Filas a procesar: {total}")

        placeholders = extract_placeholders(self.pasos)
        if placeholders:
            nombres = [n for n, _ in placeholders]
            faltantes = [n for n in nombres if n not in self.df.columns]
            if faltantes:
                self.log(f"⚠️  Columnas faltantes en Excel: {faltantes}")

        if self.countdown:
            self.log(f"Comenzamos en {self.countdown} segundos…")
            time.sleep(self.countdown)

        registros = self.df.to_dict("records")
        for i, row_values in enumerate(registros):
            if self.abortado:
                break
            self._esperar_si_pausado()
            idx = i + 1
            numero_fila_excel = self.fila_inicio + idx

            self.log(f"→ Fila {numero_fila_excel}/{self.total_filas_excel}")
            for paso in self.pasos:
                self._esperar_si_pausado()
                if self.abortado:
                    break
                run_action(paso, row_values, dry=self.dry, log=self.log)
            if self.abortado:
                break
            if idx < total:
                time.sleep(self.delay_entre_filas)

        if self.abortado:
            self.log("❌ Proceso interrumpido.")
        else:
            self.log("✅ Carga automática completada.")
