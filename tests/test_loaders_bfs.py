import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.io.loaders import cargar_desde_json
from src.algorithms.bfs import ejecutar_bfs


# Ruta principal del proyecto
RAIZ = Path(__file__).resolve().parent.parent

# Cargar los datos de prueba
grafo = cargar_desde_json(
    RAIZ / "data" / "casos_prueba.json"
)


def probar_ruta(origen, destino):
    print(f"\n===== BFS: {origen} -> {destino} =====")

    try:
        resultado = ejecutar_bfs(grafo, origen, destino)

        print("¿Existe ruta?:", resultado["existe_ruta"])
        print("Camino:", resultado["camino"])
        print("Tramos:", resultado["paradas"])
        print("Visitados:", resultado["visitados"])
        print("Mensaje:", resultado["mensaje"])

    except ValueError as error:
        print("Error controlado:", error)


# Caso 1: ruta existente
probar_ruta("N01", "N03")

# Caso 2: origen aislado
probar_ruta("N04", "N03")

# Caso 3: componentes desconectados
probar_ruta("N01", "N05")

# Caso 4: conexión directa inactiva
probar_ruta("N01", "N03")

# Caso 5: origen y destino iguales
probar_ruta("N01", "N01")

# Caso 6: identificador inexistente
probar_ruta("N99", "N03")
