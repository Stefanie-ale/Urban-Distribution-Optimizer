
from collections import deque


def ejecutar_bfs(grafo, origen, destino):
    """
    Busca una ruta entre dos nodos utilizando BFS.

    BFS encuentra una ruta con el menor número de tramos.
    Solo considera las aristas activas.
    """

    # 1. Comprobar que los nodos existan
    if grafo.obtener_nodo(origen) is None:
        raise ValueError(f"El nodo de origen {origen} no existe.")

    if grafo.obtener_nodo(destino) is None:
        raise ValueError(f"El nodo de destino {destino} no existe.")

    # 2. Caso especial: origen y destino son iguales
    if origen == destino:
        return {
            "existe_ruta": True,
            "camino": [origen],
            "paradas": 0,
            "visitados": [origen],
            "mensaje": "El origen y el destino son el mismo nodo."
        }

    # 3. Inicializar estructuras de BFS
    cola = deque([origen])
    visitados = [origen]
    conjunto_visitados = {origen}
    predecesores = {origen: None}

    # 4. Recorrer el grafo
    while cola:
        actual = cola.popleft()

        # Obtener únicamente las conexiones activas
        vecinos = grafo.obtener_vecinos(actual, solo_activas=True)

        for vecino in vecinos:
            id_vecino = vecino.id_nodo

            if id_vecino not in conjunto_visitados:
                conjunto_visitados.add(id_vecino)
                visitados.append(id_vecino)
                predecesores[id_vecino] = actual

                # Si encontramos el destino, reconstruimos la ruta
                if id_vecino == destino:
                    camino = []
                    nodo_actual = destino

                    while nodo_actual is not None:
                        camino.append(nodo_actual)
                        nodo_actual = predecesores[nodo_actual]

                    camino.reverse()

                    return {
                        "existe_ruta": True,
                        "camino": camino,
                        "paradas": len(camino) - 1,
                        "visitados": visitados,
                        "mensaje": "Ruta encontrada correctamente."
                    }

                cola.append(id_vecino)

    # 5. Si terminamos la búsqueda, no existe una ruta
    if len(visitados) == 1:
        mensaje = "El nodo de origen está aislado o no tiene conexiones activas."
    else:
        mensaje = "No existe una ruta activa entre el origen y el destino."

    return {
        "existe_ruta": False,
        "camino": [],
        "paradas": 0,
        "visitados": visitados,
        "mensaje": mensaje
    }
