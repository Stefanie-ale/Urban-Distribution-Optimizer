import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms.dfs import ejecutar_dfs
from src.io.loaders import cargar_desde_json

# Ruta principal del proyecto
RAIZ = Path(__file__).resolve().parent.parent

# Cargar los datos de prueba
grafo = cargar_desde_json(
    RAIZ / "data" / "casos_prueba.json"
)


def probar_dfs(origen: str | None = None, solo_activas: bool = True):
    print(f"\n===== DFS: origen={origen!r}, solo_activas={solo_activas} =====")

    try:
        resultado = ejecutar_dfs(grafo, origen=origen, solo_activas=solo_activas)

        print("Orden recorrido:", resultado["orden_recorrido"])
        print("¿Conexo desde origen?:", resultado["es_conexo_desde_origen"])
        print("Nodos inalcanzables:", resultado["nodos_inalcanzables"])
        print("Nodos aislados:", resultado["nodos_aislados"])
        print("Componentes (débiles):", resultado["componentes"])
        print("¿Tiene ciclos dirigidos?:", resultado["tiene_ciclos"])

    except ValueError as error:
        print("Error controlado:", error)


# Caso 1: origen en Bodega Central (solo aristas activas -> N01 -> N02 -> N03)
probar_dfs("N01", solo_activas=True)

# Caso 2: mismo origen incluyendo la arista inactiva N01 -> N03
probar_dfs("N01", solo_activas=False)

# Caso 3: nodo completamente aislado (N04)
probar_dfs("N04", solo_activas=True)

# Caso 4: componente secundaria (N05 -> N06)
probar_dfs("N05", solo_activas=True)

# Caso 5: origen por defecto (primer nodo cargado: N01)
probar_dfs(None, solo_activas=True)

# Caso 6: identificador inexistente
probar_dfs("N99", solo_activas=True)
