"""Matriz de adyacencia construida a partir de un Grafo ya cargado."""
import sys

from src.graph.grafo import Arista, Grafo


class MatrizAdyacencia:
    """Matriz |V| x |V|. Cada celda guarda la Arista (origen -> destino) o None.

    Es una foto del grafo: si el grafo cambia, hay que volver a construirla.
    Si hay aristas paralelas, se conserva la de menor peso.
    """

    def __init__(self, grafo: Grafo, solo_activas: bool = True):
        self.ids: list[str] = list(grafo.nodos)  # índice -> id
        self.indices: dict[str, int] = {n: i for i, n in enumerate(self.ids)}  # id -> índice

        v = len(self.ids)
        self.matriz: list[list[Arista | None]] = [[None] * v for _ in range(v)]

        for id_origen, i in self.indices.items():
            for arista in grafo.obtener_aristas(id_origen, solo_activas):
                j = self.indices[arista.nodo_destino.id_nodo]
                actual = self.matriz[i][j]
                if actual is None or arista.peso < actual.peso:
                    self.matriz[i][j] = arista

    def obtener_arista(self, origen: str, destino: str) -> Arista | None:
        """O(1). Devuelve None si no hay arista o algún id no existe."""
        i = self.indices.get(origen)
        j = self.indices.get(destino)
        if i is None or j is None:
            return None
        return self.matriz[i][j]

    def existe_arista(self, origen: str, destino: str) -> bool:
        return self.obtener_arista(origen, destino) is not None

    def obtener_peso(self, origen: str, destino: str) -> float | None:
        arista = self.obtener_arista(origen, destino)
        return None if arista is None else arista.peso

    def obtener_capacidad(self, origen: str, destino: str) -> float | None:
        arista = self.obtener_arista(origen, destino)
        return None if arista is None else arista.capacidad_max

    def obtener_vecinos(self, id_nodo: str) -> list[str]:
        """O(|V|): recorre toda la fila."""
        i = self.indices.get(id_nodo)
        if i is None:
            return []
        return [self.ids[j] for j, a in enumerate(self.matriz[i]) if a is not None]

    def metricas_memoria(self) -> dict[str, int]:
        """Compara la matriz O(|V|^2) con la lista de adyacencia O(|V|+|E|).

        Los bytes miden solo los contenedores, no los objetos Nodo y Arista,
        que ambas estructuras comparten.
        """
        v = len(self.ids)
        filas = [[a.nodo_destino.id_nodo for a in fila if a is not None] for fila in self.matriz]
        e = sum(len(f) for f in filas)
        lista = dict(zip(self.ids, filas))
        return {
            "num_nodos": v,
            "num_aristas": e,
            "celdas_matriz": v * v,
            "elementos_lista": v + e,
            "bytes_matriz": sys.getsizeof(self.matriz) + sum(sys.getsizeof(f) for f in self.matriz),
            "bytes_lista": sys.getsizeof(lista) + sum(sys.getsizeof(f) for f in filas),
        }
