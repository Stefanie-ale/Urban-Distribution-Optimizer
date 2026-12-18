from pathlib import Path
from src.io.loaders import cargar_desde_json
from ui.app import ejecutar_app # ajusta según dónde guardes este archivo

def main() -> None:
    raiz = Path(__file__).resolve().parent
    ruta_json = raiz / "data" / "casos_prueba.json"  # o "red_logistica.json"
    grafo = cargar_desde_json(ruta_json)
    ejecutar_app(grafo)


if __name__ == "__main__":
    main()