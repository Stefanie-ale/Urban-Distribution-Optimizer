from collections import deque


def ejecutar_bfs(grafo, origen: str | None = None, solo_activas: bool = True) -> dict:
    """Recorre el grafo en anchura (BFS) desde un nodo origen hasta agotar alcanzables."""
    nodos_dict = getattr(grafo, "nodos", None)
    if origen is None:
        if not nodos_dict:
            return {
                "visitados": [],
                "predecesores": {},
                "pasos": [],
                "mensaje": "El grafo está vacío.",
            }
        origen = next(iter(nodos_dict))

    if grafo.obtener_nodo(origen) is None:
        raise ValueError(f"El nodo de origen {origen} no existe.")

    cola = deque([origen])
    visitados = [origen]
    conjunto_visitados = {origen}
    predecesores = {origen: None}
    numero_paso = 0

    pasos = [
        {
            "paso": numero_paso,
            "li_sale": "—",
            "descubre": [origen],
            "fifo": list(cola),
        }
    ]

    while cola:
        actual = cola.popleft()
        numero_paso += 1
        descubiertos_en_paso = []

        vecinos = grafo.obtener_vecinos(actual, solo_activas=solo_activas)
        for vecino in vecinos:
            id_vecino = vecino.id_nodo
            if id_vecino not in conjunto_visitados:
                conjunto_visitados.add(id_vecino)
                visitados.append(id_vecino)
                predecesores[id_vecino] = actual
                descubiertos_en_paso.append(id_vecino)
                cola.append(id_vecino)

        pasos.append(
            {
                "paso": numero_paso,
                "li_sale": actual,
                "descubre": descubiertos_en_paso,
                "fifo": list(cola),
            }
        )

    mensaje = (
        "El nodo de origen está aislado o no tiene conexiones activas."
        if len(visitados) == 1
        else "Recorrido BFS completado."
    )

    return {
        "visitados": visitados,
        "predecesores": predecesores,
        "pasos": pasos,
        "mensaje": mensaje,
    }