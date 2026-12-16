import unittest

from src.algorithms.dfs import ejecutar_dfs
from src.graph.grafo import Arista, Grafo, Nodo
from src.graph.matriz import MatrizAdyacencia


def crear(ids, pares):
    g = Grafo()
    for i in ids:
        g.agregar_nodo(Nodo(i, i, "punto"))
    for o, d in pares:
        g.agregar_arista(Arista(g.nodos[o], g.nodos[d], 1.0, 10.0, 5.0))
    return g


class TestMatrizDFS(unittest.TestCase):
    def test_grafo_vacio(self):
        r = ejecutar_dfs(Grafo())
        self.assertEqual(r["orden_recorrido"], [])
        self.assertFalse(r["tiene_ciclos"])
        self.assertEqual(MatrizAdyacencia(Grafo()).matriz, [])

    def test_un_nodo_aislado(self):
        r = ejecutar_dfs(crear(["A"], []))
        self.assertEqual(r["nodos_aislados"], ["A"])
        self.assertTrue(r["es_conexo_desde_origen"])

    def test_desconexo(self):
        r = ejecutar_dfs(crear("ABC", []))
        self.assertEqual(r["componentes"], [["A"], ["B"], ["C"]])
        self.assertEqual(r["nodos_inalcanzables"], ["B", "C"])

    def test_ciclo(self):
        self.assertTrue(ejecutar_dfs(crear("ABC", [("A", "B"), ("B", "C"), ("C", "A")]))["tiene_ciclos"])
        self.assertTrue(ejecutar_dfs(crear("A", [("A", "A")]))["tiene_ciclos"])

    def test_dos_caminos_no_es_ciclo(self):
        g = crear("ABCD", [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")])
        r = ejecutar_dfs(g, "A")
        self.assertEqual(r["orden_recorrido"], ["A", "B", "D", "C"])
        self.assertFalse(r["tiene_ciclos"])

    def test_cadena_larga_sin_recursion(self):
        ids = [str(i) for i in range(5000)]
        r = ejecutar_dfs(crear(ids, zip(ids, ids[1:])))
        self.assertEqual(len(r["orden_recorrido"]), 5000)

    def test_origen_inexistente(self):
        with self.assertRaises(ValueError):
            ejecutar_dfs(crear("A", []), "Z")

    def test_matriz(self):
        g = crear("AB", [("A", "B")])
        m = MatrizAdyacencia(g)
        self.assertEqual(m.obtener_peso("A", "B"), 5.0)
        self.assertFalse(m.existe_arista("B", "A"))
        self.assertFalse(m.existe_arista("A", "Z"))
        self.assertEqual(m.obtener_vecinos("A"), ["B"])
        self.assertEqual(m.metricas_memoria()["celdas_matriz"], 4)

    def test_arista_inactiva(self):
        g = crear("AB", [("A", "B")])
        g.aristas["A"][0].activa = False
        self.assertFalse(MatrizAdyacencia(g).existe_arista("A", "B"))
        self.assertFalse(ejecutar_dfs(g)["es_conexo_desde_origen"])


if __name__ == "__main__":
    unittest.main()
