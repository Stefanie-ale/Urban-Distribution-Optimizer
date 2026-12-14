class Nodo:
    def __init__(self, id_nodo: str, nombre: str, tipo: str):
        self.id_nodo = id_nodo
        self.nombre = nombre
        self.tipo = tipo

class Arista:
    def __init__(self, nodo_origen: Nodo, nodo_destino: Nodo, costo_distancia:float, capacidad_max: float, peso: float,activa:bool=True):
        self.nodo_origen = nodo_origen
        self.nodo_destino = nodo_destino
        self.peso = peso
        self.costo_distancia = costo_distancia
        self.capacidad_max = capacidad_max
        self.activa = activa

class Grafo:
    def __init__(self, nodos: dict[str, Nodo] | None = None, aristas: dict[str, list[Arista]] | None = None,):
        self.nodos = nodos if nodos is not None else {}
        self.aristas = aristas if aristas is not None else {}

#metodos para agregar nodos y aristas al grafo, obtener nodos y aristas, obtener vecinos de un nodo, verificar si existe una aristas entre dos nodos y obtener estadísticas del grafo

    def agregar_nodo(self, nodo: Nodo) -> None:
        self.nodos[nodo.id_nodo] = nodo
        if nodo.id_nodo not in self.aristas:
            self.aristas[nodo.id_nodo] = []

    def agregar_arista(self, aristas: Arista) -> None:
        origen_id = aristas.nodo_origen.id_nodo
        destino_id = aristas.nodo_destino.id_nodo
        if origen_id not in self.nodos or destino_id not in self.nodos:
            raise ValueError("El nodo de origen o destino no existe en el grafo.")
        self.aristas[origen_id].append(aristas)

    def obtener_nodo(self, id_nodo: str) -> Nodo | None:
        return self.nodos.get(id_nodo)

    def obtener_aristas(self, id_nodo: str,solo_activas: bool = True) -> list[Arista]:
        aristas = self.aristas.get(id_nodo, [])
        if solo_activas:
            aristas = [aristas for aristas in aristas if aristas.activa]
        return list(aristas)

    def obtener_vecinos(self, id_nodo: str,solo_activas: bool = True) -> list[Nodo]:
        vecinos = []
        for aristas in self.obtener_aristas(id_nodo, solo_activas=solo_activas):
            vecinos.append(aristas.nodo_destino)
        return vecinos

    def existe_arista(self, nodo_origen: str, nodo_destino: str, solo_activas: bool = True) -> bool:
        for aristas in self.obtener_aristas(nodo_origen, solo_activas=solo_activas):
            if aristas.nodo_destino.id_nodo == nodo_destino:
                return True
        return False

    def estadisticas(self) -> dict[str, int]:
        num_nodos = len(self.nodos)
        num_aristas = sum(len(aristas) for aristas in self.aristas.values())
        return {
            "num_nodos": num_nodos,
            "num_aristas": num_aristas
        }