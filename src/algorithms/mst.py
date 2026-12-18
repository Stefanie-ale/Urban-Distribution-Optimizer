"""Cálculo del Árbol de Expansión Mínimo (MST) con Kruskal y Prim.

Regla de conversión de grafo dirigido a no dirigido:
La red de entrada en `Grafo` es dirigida. Para calcular el MST se consideran
las aristas según `solo_activas` (`activa=True` por defecto) y se ignoran
bucles (`u == v`). Si existen dos o más aristas entre el mismo par de nodos
(por ejemplo, en sentidos opuestos `u -> v` y `v -> u`), se conserva la de
menor costo (`costo_distancia` o, en su defecto, `peso`).
"""

import heapq


class UnionFind:
    """Estructura Disjoint Set (Union-Find) iterativa para detectar ciclos."""

    def __init__(self, nodos):
        self.padre = {nodo: nodo for nodo in nodos}
        self.rango = {nodo: 0 for nodo in nodos}

    def find(self, nodo):
        raiz = nodo
        while self.padre[raiz] != raiz:
            raiz = self.padre[raiz]

        # Compresión de caminos iterativa (evita RecursionError en grafos grandes)
        actual = nodo
        while self.padre[actual] != raiz:
            siguiente = self.padre[actual]
            self.padre[actual] = raiz
            actual = siguiente

        return raiz

    def union(self, a, b):
        raiz_a = self.find(a)
        raiz_b = self.find(b)

        if raiz_a == raiz_b:
            return False  # Ya están conectados: agregar esta arista formaría un ciclo

        if self.rango[raiz_a] < self.rango[raiz_b]:
            self.padre[raiz_a] = raiz_b
        elif self.rango[raiz_a] > self.rango[raiz_b]:
            self.padre[raiz_b] = raiz_a
        else:
            self.padre[raiz_b] = raiz_a
            self.rango[raiz_a] += 1

        return True


def _obtener_aristas_arista_segura(grafo, id_origen, solo_activas):
    """Obtiene aristas de `grafo` respetando `solo_activas` incluso si el método no lo acepta."""
    try:
        aristas = grafo.obtener_aristas(id_origen, solo_activas=solo_activas)
    except TypeError:
        aristas = grafo.obtener_aristas(id_origen)

    if solo_activas:
        return [a for a in aristas if bool(getattr(a, "activa", True))]
    return list(aristas)


def _extraer_costo_arista(arista):
    """Lee `costo_distancia` con respaldo a `peso`."""
    valor = getattr(arista, "costo_distancia", None)
    if valor is None:
        valor = getattr(arista, "peso", None)
    if valor is None:
        raise ValueError(
            f"La arista {arista.nodo_origen.id_nodo} -> {arista.nodo_destino.id_nodo} "
            "no tiene costo_distancia ni peso definido."
        )
    return float(valor)


def _obtener_aristas_no_dirigidas(grafo, solo_activas=True):
    """Extrae nodos ordenados y aristas tratadas como no dirigidas."""
    nodos = sorted(grafo.nodos.keys())
    mejores_aristas = {}

    for id_origen in nodos:
        for arista in _obtener_aristas_arista_segura(grafo, id_origen, solo_activas):
            u = arista.nodo_origen.id_nodo
            v = arista.nodo_destino.id_nodo
            if u == v:
                continue

            par = (u, v) if u < v else (v, u)
            costo = _extraer_costo_arista(arista)

            if par not in mejores_aristas or costo < mejores_aristas[par]:
                mejores_aristas[par] = costo

    aristas = [(u, v, costo) for (u, v), costo in sorted(mejores_aristas.items())]
    return nodos, aristas


def construir_tabla_adyacencia(nodos, aristas):
    """Construye la tabla (lista) de adyacencia no dirigida a partir de aristas."""
    tabla = {nodo: [] for nodo in nodos}
    for u, v, costo in aristas:
        tabla[u].append((v, costo))
        tabla[v].append((u, costo))

    for nodo in tabla:
        tabla[nodo].sort()
    return tabla


def construir_matriz_adyacencia(nodos, aristas):
    """Construye la matriz de adyacencia simétrica de costos (0.0 si no hay arista)."""
    indice = {nodo: i for i, nodo in enumerate(nodos)}
    n = len(nodos)
    matriz = [[0.0] * n for _ in range(n)]

    for u, v, costo in aristas:
        i, j = indice[u], indice[v]
        matriz[i][j] = costo
        matriz[j][i] = costo

    return matriz


def _armar_respuesta(nodos, aristas_mst, es_conexo, solo_activas, algoritmo):
    if not nodos:
        return {
            "algoritmo": algoritmo,
            "solo_activas": solo_activas,
            "aristas_mst": [],
            "costo_total": 0.0,
            "es_conexo": False,
            "mensaje": "El grafo no contiene nodos.",
            "nodos": [],
            "matriz_adyacencia": [],
            "tabla_adyacencia": {},
        }

    costo_total = float(sum(costo for _, _, costo in aristas_mst))
    mensaje = (
        "Árbol de expansión mínimo calculado correctamente."
        if es_conexo
        else "La red es desconexa; se devolvió el bosque de expansión mínimo."
    )

    return {
        "algoritmo": algoritmo,
        "solo_activas": solo_activas,
        "aristas_mst": aristas_mst,
        "costo_total": costo_total,
        "es_conexo": es_conexo,
        "mensaje": mensaje,
        "nodos": nodos,
        "matriz_adyacencia": construir_matriz_adyacencia(nodos, aristas_mst),
        "tabla_adyacencia": construir_tabla_adyacencia(nodos, aristas_mst),
    }


def ejecutar_kruskal(grafo, solo_activas=True):
    """Calcula el Árbol (o Bosque) de Expansión Mínimo usando Kruskal + Union-Find."""
    nodos, aristas = _obtener_aristas_no_dirigidas(grafo, solo_activas=solo_activas)
    if not nodos:
        return _armar_respuesta([], [], False, solo_activas, "kruskal")

    aristas_ordenadas = sorted(aristas, key=lambda a: (a[2], a[0], a[1]))
    uf = UnionFind(nodos)
    aristas_mst = []

    for u, v, costo in aristas_ordenadas:
        if uf.union(u, v):
            aristas_mst.append((u, v, costo))
            if len(aristas_mst) == len(nodos) - 1:
                break

    componentes = len({uf.find(nodo) for nodo in nodos})
    return _armar_respuesta(nodos, aristas_mst, componentes == 1, solo_activas, "kruskal")


def calcular_mst_kruskal(grafo, solo_activas=True):
    """Alias retrocompatible de `ejecutar_kruskal`."""
    return ejecutar_kruskal(grafo, solo_activas=solo_activas)


def ejecutar_prim(grafo, nodo_inicio=None, solo_activas=True):
    """Calcula el Árbol (o Bosque) de Expansión Mínimo usando el algoritmo de Prim."""
    nodos, aristas = _obtener_aristas_no_dirigidas(grafo, solo_activas=solo_activas)
    if not nodos:
        return _armar_respuesta([], [], False, solo_activas, "prim")

    inicio_normalizado = nodo_inicio.strip() if isinstance(nodo_inicio, str) else nodo_inicio
    if inicio_normalizado:
        if inicio_normalizado not in grafo.nodos:
            raise ValueError(f"El nodo inicial {inicio_normalizado} no existe en el grafo.")
        orden_inicio = [inicio_normalizado] + [n for n in nodos if n != inicio_normalizado]
    else:
        orden_inicio = nodos

    tabla_grafo = construir_tabla_adyacencia(nodos, aristas)
    visitados = set()
    aristas_mst = []
    componentes = 0

    for inicio in orden_inicio:
        if inicio in visitados:
            continue

        componentes += 1
        visitados.add(inicio)
        cola_min = []

        for vecino, costo in tabla_grafo[inicio]:
            heapq.heappush(cola_min, (costo, inicio, vecino))

        while cola_min:
            costo, u, v = heapq.heappop(cola_min)
            if v in visitados:
                continue

            visitados.add(v)
            aristas_mst.append((u, v, costo))

            for vecino, peso in tabla_grafo[v]:
                if vecino not in visitados:
                    heapq.heappush(cola_min, (peso, v, vecino))

    return _armar_respuesta(nodos, aristas_mst, componentes == 1, solo_activas, "prim")


def calcular_mst_prim(grafo, nodo_inicio=None, solo_activas=True):
    """Alias retrocompatible de `ejecutar_prim`."""
    return ejecutar_prim(grafo, nodo_inicio=nodo_inicio, solo_activas=solo_activas)


def mostrar_mst(nombre_algoritmo, resultado):
    """Imprime de forma clara el árbol, la matriz y la tabla de adyacencia del MST."""
    print(f"\n=== {nombre_algoritmo} ===")
    print("Mensaje:", resultado["mensaje"])
    print("Solo activas:", resultado.get("solo_activas", True))
    print("¿Es conexo?:", resultado["es_conexo"])
    print("Costo total:", resultado["costo_total"])
    print("Aristas del MST:", resultado["aristas_mst"])

    nodos = resultado["nodos"]
    print("\nMatriz de adyacencia:")
    if nodos:
        print("     " + " ".join(f"{n:>6}" for n in nodos))
        for nodo, fila in zip(nodos, resultado["matriz_adyacencia"]):
            print(f"{nodo:<4} " + " ".join(f"{val:>6.1f}" for val in fila))
    else:
        print("(vacía)")

    print("\nTabla de adyacencia:")
    for nodo in nodos:
        conexiones = ", ".join(
            f"{vecino} ({peso})" for vecino, peso in resultado["tabla_adyacencia"][nodo]
        )
        print(f"  {nodo}: {conexiones if conexiones else 'sin conexiones'}")


if __name__ == "__main__":
    from pathlib import Path
    from src.io.loaders import cargar_desde_json

    raiz = Path(__file__).resolve().parent.parent.parent
    grafo = cargar_desde_json(raiz / "data" / "red_logistica.json")

    mostrar_mst("MST - KRUSKAL", ejecutar_kruskal(grafo))
    mostrar_mst("MST - PRIM", ejecutar_prim(grafo))