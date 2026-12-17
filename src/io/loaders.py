
import csv
import json

from src.graph.grafo import Nodo, Arista, Grafo


TIPOS_VALIDOS = {"bodega", "centro", "punto_entrega"}

COLUMNAS_NODOS = {"id_nodo", "nombre", "tipo"}
COLUMNAS_ARISTAS = {
    "origen",
    "destino",
    "costo_distancia",
    "capacidad_max",
    "activa"
}


def _validar_nodos(nodos):
    if not nodos:
        raise ValueError("El archivo no contiene nodos.")

    ids = set()

    for nodo in nodos:
        if not COLUMNAS_NODOS.issubset(nodo):
            raise ValueError("Faltan columnas obligatorias en los nodos.")

        if not nodo["id_nodo"] or not nodo["nombre"]:
            raise ValueError("El ID y nombre del nodo no pueden estar vacíos.")

        if nodo["tipo"] not in TIPOS_VALIDOS:
            raise ValueError(f"Tipo de nodo no válido: {nodo['tipo']}")

        if nodo["id_nodo"] in ids:
            raise ValueError(f"ID de nodo duplicado: {nodo['id_nodo']}")

        ids.add(nodo["id_nodo"])


def _validar_aristas(aristas, ids_nodos):
    if not aristas:
        raise ValueError("El archivo no contiene aristas.")

    for arista in aristas:
        if not COLUMNAS_ARISTAS.issubset(arista):
            raise ValueError("Faltan columnas obligatorias en las aristas.")

        if arista["origen"] not in ids_nodos:
            raise ValueError(f"El nodo de origen no existe: {arista['origen']}")

        if arista["destino"] not in ids_nodos:
            raise ValueError(f"El nodo de destino no existe: {arista['destino']}")

        try:
            costo = float(arista["costo_distancia"])
            capacidad = float(arista["capacidad_max"])
        except (ValueError, TypeError):
            raise ValueError("El costo y la capacidad deben ser numéricos.")

        if costo <= 0 or capacidad <= 0:
            raise ValueError("El costo y la capacidad deben ser positivos.")

        if isinstance(arista["activa"], bool):
            continue

        valor = str(arista["activa"]).strip().lower()
        if valor not in {"true", "false"}:
            raise ValueError("El campo activa debe ser true o false.")


def _convertir_booleano(valor):
    if isinstance(valor, bool):
        return valor

    valor = str(valor).strip().lower()

    if valor == "true":
        return True
    if valor == "false":
        return False

    raise ValueError(f"Valor booleano no válido: {valor}")


def _construir_grafo(nodos, aristas):
    _validar_nodos(nodos)

    ids_nodos = {nodo["id_nodo"] for nodo in nodos}
    _validar_aristas(aristas, ids_nodos)

    grafo = Grafo()

    for dato in nodos:
        nodo = Nodo(
            dato["id_nodo"],
            dato["nombre"],
            dato["tipo"]
        )
        grafo.agregar_nodo(nodo)

    for dato in aristas:
        origen = grafo.obtener_nodo(dato["origen"])
        destino = grafo.obtener_nodo(dato["destino"])

        arista = Arista(
            origen,
            destino,
            float(dato["costo_distancia"]),
            float(dato["capacidad_max"]),
            1,
            _convertir_booleano(dato["activa"])
        )

        grafo.agregar_arista(arista)

    return grafo


def cargar_desde_csv(ruta_nodos, ruta_aristas):
    try:
        with open(ruta_nodos, "r", encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)

            if lector.fieldnames is None:
                raise ValueError("El archivo de nodos está vacío.")

            if not COLUMNAS_NODOS.issubset(lector.fieldnames):
                raise ValueError("Faltan columnas en el CSV de nodos.")

            nodos = list(lector)

        with open(ruta_aristas, "r", encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)

            if lector.fieldnames is None:
                raise ValueError("El archivo de aristas está vacío.")

            if not COLUMNAS_ARISTAS.issubset(lector.fieldnames):
                raise ValueError("Faltan columnas en el CSV de aristas.")

            aristas = list(lector)

    except FileNotFoundError as error:
        raise FileNotFoundError(f"No se encontró el archivo: {error.filename}")

    return _construir_grafo(nodos, aristas)


def cargar_desde_json(ruta_json):
    try:
        with open(ruta_json, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

    except FileNotFoundError:
        raise FileNotFoundError(f"No se encontró el archivo: {ruta_json}")

    except json.JSONDecodeError as error:
        raise ValueError(f"El JSON tiene un formato incorrecto: {error}")

    if not isinstance(datos, dict):
        raise ValueError("El JSON debe contener un objeto principal.")

    if "nodos" not in datos or "aristas" not in datos:
        raise ValueError("El JSON debe contener nodos y aristas.")

    return _construir_grafo(datos["nodos"], datos["aristas"])
