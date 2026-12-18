"""Batería de pruebas unitarias del Módulo 1 (carga, grafos, BFS/DFS, ciclos y MST)."""

import tempfile
import unittest
from pathlib import Path

from src.algorithms.bfs import ejecutar_bfs
from src.algorithms.mst import (
    UnionFind,
    _obtener_aristas_no_dirigidas,
    calcular_mst_kruskal,
    calcular_mst_prim,
    construir_matriz_adyacencia,
    construir_tabla_adyacencia,
)
from src.graph.grafo import Arista, Grafo, Nodo
from src.io.loaders import cargar_desde_csv, cargar_desde_json


RAIZ = Path(__file__).resolve().parent.parent
DATA_DIR = RAIZ / "data"


def dfs_iterativo(grafo, inicio):
    """Recorrido DFS simple sobre aristas activas del grafo."""
    visitados = []
    vistos = set()
    pila = [inicio]

    while pila:
        actual = pila.pop()
        if actual in vistos:
            continue
        vistos.add(actual)
        visitados.append(actual)
        for vecino in reversed(grafo.obtener_vecinos(actual, solo_activas=True)):
            if vecino.id_nodo not in vistos:
                pila.append(vecino.id_nodo)

    return visitados


def tiene_ciclo_no_dirigido(nodos, aristas):
    """Detecta si un conjunto de aristas no dirigidas forma algún ciclo."""
    uf = UnionFind(nodos)
    for u, v, _ in aristas:
        if not uf.union(u, v):
            return True
    return False


class TestModulo1(unittest.TestCase):
    def setUp(self):
        self.grafo_red = cargar_desde_json(DATA_DIR / "red_logistica.json")
        self.grafo_casos = cargar_desde_json(DATA_DIR / "casos_prueba.json")

    def test_carga_csv_y_json_equivalentes(self):
        grafo_csv = cargar_desde_csv(DATA_DIR / "nodos.csv", DATA_DIR / "aristas.csv")

        self.assertEqual(set(grafo_csv.nodos.keys()), set(self.grafo_red.nodos.keys()))
        self.assertEqual(grafo_csv.estadisticas(), self.grafo_red.estadisticas())

    def test_carga_archivos_invalidos_o_inexistentes(self):
        with self.assertRaises(FileNotFoundError):
            cargar_desde_json(DATA_DIR / "no_existe.json")

        with tempfile.TemporaryDirectory() as tmp:
            ruta_mal_json = Path(tmp) / "invalido.json"
            ruta_mal_json.write_text("{json roto", encoding="utf-8")
            with self.assertRaises(ValueError):
                cargar_desde_json(ruta_mal_json)

    def test_lista_vs_matriz_adyacencia(self):
        nodos, aristas = _obtener_aristas_no_dirigidas(self.grafo_red)
        tabla = construir_tabla_adyacencia(nodos, aristas)
        matriz = construir_matriz_adyacencia(nodos, aristas)

        self.assertEqual(len(matriz), len(nodos))
        for i, u in enumerate(nodos):
            esperado_en_tabla = sorted((nodos[j], matriz[i][j]) for j in range(len(nodos)) if matriz[i][j] > 0)
            self.assertEqual(tabla[u], esperado_en_tabla)

            # Simetría de la matriz no dirigida
            for j in range(len(nodos)):
                self.assertEqual(matriz[i][j], matriz[j][i])

    def test_recorridos_bfs_y_dfs(self):
        # En casos_prueba.json, N01 -> N03 directa está inactiva, debe ir N01 -> N02 -> N03
        res_bfs = ejecutar_bfs(self.grafo_casos, "N01", "N03")
        self.assertTrue(res_bfs["existe_ruta"])
        self.assertEqual(res_bfs["camino"], ["N01", "N02", "N03"])
        self.assertEqual(res_bfs["paradas"], 2)

        # Mismo nodo
        res_mismo = ejecutar_bfs(self.grafo_casos, "N01", "N01")
        self.assertTrue(res_mismo["existe_ruta"])
        self.assertEqual(res_mismo["paradas"], 0)

        # Nodo aislado y componentes desconexos
        self.assertFalse(ejecutar_bfs(self.grafo_casos, "N04", "N03")["existe_ruta"])
        self.assertFalse(ejecutar_bfs(self.grafo_casos, "N01", "N05")["existe_ruta"])

        # Nodo inexistente
        with self.assertRaises(ValueError):
            ejecutar_bfs(self.grafo_casos, "N99", "N01")

        # DFS sobre red_logistica alcanza todos los nodos desde N01
        recorrido_dfs = dfs_iterativo(self.grafo_red, "N01")
        self.assertEqual(set(recorrido_dfs), {"N01", "N02", "N03", "N04", "N05"})

    def test_deteccion_de_ciclos(self):
        nodos, aristas_red = _obtener_aristas_no_dirigidas(self.grafo_red)
        # red_logistica tiene el ciclo N01-N02-N04-N03
        self.assertTrue(tiene_ciclo_no_dirigido(nodos, aristas_red))

        # Ningún MST debe tener ciclos
        res_k = calcular_mst_kruskal(self.grafo_red)
        res_p = calcular_mst_prim(self.grafo_red)
        self.assertFalse(tiene_ciclo_no_dirigido(nodos, res_k["aristas_mst"]))
        self.assertFalse(tiene_ciclo_no_dirigido(nodos, res_p["aristas_mst"]))

    def test_mst_kruskal_y_prim_grafo_conexo(self):
        res_kruskal = calcular_mst_kruskal(self.grafo_red)
        res_prim = calcular_mst_prim(self.grafo_red, nodo_inicio="N01")

        for res in (res_kruskal, res_prim):
            self.assertTrue(res["es_conexo"])
            self.assertEqual(res["costo_total"], 18.0)
            self.assertEqual(len(res["aristas_mst"]), 4)
            # La arista inactiva N02-N05 no debe aparecer
            pares = {frozenset((u, v)) for u, v, _ in res["aristas_mst"]}
            self.assertNotIn(frozenset(("N02", "N05")), pares)

        # Ambos producen exactamente la misma matriz y tabla de adyacencia
        self.assertEqual(res_kruskal["matriz_adyacencia"], res_prim["matriz_adyacencia"])
        self.assertEqual(res_kruskal["tabla_adyacencia"], res_prim["tabla_adyacencia"])

    def test_mst_grafo_desconexo_y_nodo_aislado(self):
        res_kruskal = calcular_mst_kruskal(self.grafo_casos)
        res_prim = calcular_mst_prim(self.grafo_casos)

        for res in (res_kruskal, res_prim):
            self.assertFalse(res["es_conexo"])
            self.assertEqual(res["costo_total"], 12.0)
            self.assertEqual(len(res["aristas_mst"]), 3)
            self.assertEqual(res["tabla_adyacencia"]["N04"], [])

    def test_mst_sin_rutas_validas_y_aristas_opuestas(self):
        # Caso 1: todas las aristas inactivas (ausencia de rutas válidas)
        g_sin_rutas = Grafo()
        a = Nodo("A", "Bodega A", "bodega")
        b = Nodo("B", "Centro B", "centro")
        g_sin_rutas.agregar_nodo(a)
        g_sin_rutas.agregar_nodo(b)
        g_sin_rutas.agregar_arista(Arista(a, b, 10, 50, 1, activa=False))

        for fn in (calcular_mst_kruskal, calcular_mst_prim):
            res = fn(g_sin_rutas)
            self.assertFalse(res["es_conexo"])
            self.assertEqual(res["aristas_mst"], [])
            self.assertEqual(res["costo_total"], 0.0)

        # Caso 2: aristas en sentidos opuestos -> conserva la de menor costo_distancia
        g_opuestas = Grafo()
        g_opuestas.agregar_nodo(a)
        g_opuestas.agregar_nodo(b)
        g_opuestas.agregar_arista(Arista(a, b, 12, 50, 1, activa=True))
        g_opuestas.agregar_arista(Arista(b, a, 4, 50, 1, activa=True))

        for fn in (calcular_mst_kruskal, calcular_mst_prim):
            res = fn(g_opuestas)
            self.assertTrue(res["es_conexo"])
            self.assertEqual(res["costo_total"], 4.0)
            self.assertEqual(len(res["aristas_mst"]), 1)

    def test_mst_grafo_vacio_y_un_nodo(self):
        g_vacio = Grafo()
        for fn in (calcular_mst_kruskal, calcular_mst_prim):
            res = fn(g_vacio)
            self.assertFalse(res["es_conexo"])
            self.assertEqual(res["aristas_mst"], [])
            self.assertEqual(res["costo_total"], 0.0)

        g_uno = Grafo()
        g_uno.agregar_nodo(Nodo("N01", "Unica", "bodega"))
        for fn in (calcular_mst_kruskal, calcular_mst_prim):
            res = fn(g_uno)
            self.assertTrue(res["es_conexo"])
            self.assertEqual(res["aristas_mst"], [])
            self.assertEqual(res["costo_total"], 0.0)

        with self.assertRaises(ValueError):
            calcular_mst_prim(g_uno, nodo_inicio="NO_EXISTE")


if __name__ == "__main__":
    unittest.main()
