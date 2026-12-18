"""DFS propio (iterativo) sobre la lista de adyacencia de Grafo."""
from src.graph.grafo import Grafo

NO_VISITADO, EN_PROGRESO, VISITADO = 0, 1, 2


def _lista_adyacencia(grafo: Grafo, solo_activas: bool) -> dict[str, list[str]]:
    return {
        n: [v.id_nodo for v in grafo.obtener_vecinos(n, solo_activas)]
        for n in grafo.nodos
    }


def recorrer_dfs(ady: dict[str, list[str]], origen: str) -> list[str]:
    """Orden de visita desde el origen. Usa pila, así no hay RecursionError."""
    orden, visitados, pila = [], set(), [origen]
    while pila:
        nodo = pila.pop()
        if nodo in visitados:
            continue
        visitados.add(nodo)
        orden.append(nodo)
        # Invertido para visitar los vecinos en el orden en que se cargaron
        pila.extend(v for v in reversed(ady[nodo]) if v not in visitados)
    return orden


def detectar_ciclos(ady: dict[str, list[str]]) -> bool:
    """DFS dirigido con tres estados. Llegar a un nodo EN_PROGRESO es un ciclo."""
    estado = dict.fromkeys(ady, NO_VISITADO)
    for inicio in ady:
        if estado[inicio] != NO_VISITADO:
            continue
        estado[inicio] = EN_PROGRESO
        pila = [(inicio, iter(ady[inicio]))]
        while pila:
            nodo, pendientes = pila[-1]
            vecino = next(pendientes, None)
            if vecino is None:
                estado[nodo] = VISITADO
                pila.pop()
            elif estado[vecino] == EN_PROGRESO:
                return True
            elif estado[vecino] == NO_VISITADO:
                estado[vecino] = EN_PROGRESO
                pila.append((vecino, iter(ady[vecino])))
    return False


def obtener_componentes(ady: dict[str, list[str]]) -> list[list[str]]:
    """Componentes débilmente conexas (se ignora la dirección de las aristas)."""
    no_dirigido = {n: list(vecinos) for n, vecinos in ady.items()}
    for origen, vecinos in ady.items():
        for destino in vecinos:
            no_dirigido[destino].append(origen)

    componentes, vistos = [], set()
    for nodo in no_dirigido:
        if nodo not in vistos:
            componente = recorrer_dfs(no_dirigido, nodo)
            vistos.update(componente)
            componentes.append(componente)
    return componentes


def nodos_aislados(ady: dict[str, list[str]]) -> list[str]:
    """Nodos sin aristas de salida ni de entrada."""
    con_entrada = {d for vecinos in ady.values() for d in vecinos}
    return [n for n, vecinos in ady.items() if not vecinos and n not in con_entrada]

def trazar_dfs_tabla(ady: dict[str, list[str]], origen: str) -> tuple[list[str], list[dict]]:
    """DFS iterativo con pila explícita que registra d, f, padre, pila y vecinos."""
    tiempo = 0
    estado = dict.fromkeys(ady, NO_VISITADO)
    descubrimiento: dict[str, int | None] = dict.fromkeys(ady)
    finalizacion: dict[str, int | None] = dict.fromkeys(ady)
    padre: dict[str, str | None] = dict.fromkeys(ady)

    orden: list[str] = []
    filas: list[dict] = []

    estado[origen] = EN_PROGRESO
    tiempo += 1
    descubrimiento[origen] = tiempo
    orden.append(origen)

    # Cada elemento de la pila es: [nodo, iterador_de_vecinos]
    pila: list[list] = [[origen, iter(ady[origen])]]

    filas.append({
        "paso": len(filas) + 1,
        "evento": "descubrir",
        "nodo": origen,
        "vecinos": list(ady[origen]),
        "pila": [item[0] for item in pila],
        "descubrimiento": descubrimiento[origen],
        "finalizacion": finalizacion[origen],
        "padre": padre[origen],
    })

    while pila:
        actual, pendientes = pila[-1]
        vecino = next(pendientes, None)

        if vecino is None:
            estado[actual] = VISITADO
            tiempo += 1
            finalizacion[actual] = tiempo
            pila.pop()

            filas.append({
                "paso": len(filas) + 1,
                "evento": "finalizar",
                "nodo": actual,
                "vecinos": list(ady[actual]),
                "pila": [item[0] for item in pila],
                "descubrimiento": descubrimiento[actual],
                "finalizacion": finalizacion[actual],
                "padre": padre[actual],
            })
        elif estado[vecino] == NO_VISITADO:
            estado[vecino] = EN_PROGRESO
            padre[vecino] = actual
            tiempo += 1
            descubrimiento[vecino] = tiempo
            orden.append(vecino)
            pila.append([vecino, iter(ady[vecino])])

            filas.append({
                "paso": len(filas) + 1,
                "evento": "descubrir",
                "nodo": vecino,
                "vecinos": list(ady[vecino]),
                "pila": [item[0] for item in pila],
                "descubrimiento": descubrimiento[vecino],
                "finalizacion": finalizacion[vecino],
                "padre": padre[vecino],
            })

    return orden, filas

def ejecutar_dfs(grafo: Grafo, origen: str | None = None, solo_activas: bool = True) -> dict:
    """Función para la UI.

    Si no se indica origen, se usa el primer nodo cargado.
    Un grafo vacío se considera conexo. Lanza ValueError si el origen no existe.
    """
    ady = _lista_adyacencia(grafo, solo_activas)
    orden: list[str] = []
    tabla: list[dict] = []

    if ady:
        if origen is None:
            origen = next(iter(ady))
        if origen not in ady:
            raise ValueError(f"El nodo de origen '{origen}' no existe en el grafo.")
        orden, tabla = trazar_dfs_tabla(ady, origen)

    alcanzados = set(orden)
    
    return {
        "orden_recorrido": orden,
        "tabla": tabla,
        "es_conexo_desde_origen": len(orden) == len(ady),
        "nodos_inalcanzables": [n for n in ady if n not in alcanzados],
        "nodos_aislados": nodos_aislados(ady),
        "componentes": obtener_componentes(ady),
        "tiene_ciclos": detectar_ciclos(ady),
    }