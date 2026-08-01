"""Persistencia de categorías (nombre + pasos) como archivos JSON en
sistema_carga/categorias/."""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from .steps import extract_placeholders

CATEGORIAS_DIR = Path(__file__).resolve().parent.parent / "categorias"


@dataclass
class Categoria:
    nombre: str
    pasos: List[Dict] = field(default_factory=list)

    @property
    def columnas_usadas(self) -> List[str]:
        return [nombre for nombre, _fmt in extract_placeholders(self.pasos)]

    def to_dict(self) -> Dict:
        return {
            "nombre": self.nombre,
            "columnas_usadas": self.columnas_usadas,
            "pasos": self.pasos,
        }

    @staticmethod
    def from_dict(data: Dict) -> "Categoria":
        return Categoria(nombre=data["nombre"], pasos=data.get("pasos", []))


def _slug(nombre: str) -> str:
    return "_".join(nombre.strip().lower().split())


def _path_for(nombre: str, directorio: Path) -> Path:
    return directorio / f"{_slug(nombre)}.json"


def guardar_categoria(categoria: Categoria, directorio: Path = CATEGORIAS_DIR) -> Path:
    directorio.mkdir(parents=True, exist_ok=True)
    path = _path_for(categoria.nombre, directorio)
    path.write_text(json.dumps(categoria.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def cargar_categoria(nombre: str, directorio: Path = CATEGORIAS_DIR) -> Categoria:
    path = _path_for(nombre, directorio)
    data = json.loads(path.read_text(encoding="utf-8"))
    return Categoria.from_dict(data)


def listar_categorias(directorio: Path = CATEGORIAS_DIR) -> List[Categoria]:
    if not directorio.exists():
        return []
    return [Categoria.from_dict(json.loads(p.read_text(encoding="utf-8"))) for p in sorted(directorio.glob("*.json"))]


def eliminar_categoria(nombre: str, directorio: Path = CATEGORIAS_DIR) -> None:
    path = _path_for(nombre, directorio)
    if path.exists():
        path.unlink()
