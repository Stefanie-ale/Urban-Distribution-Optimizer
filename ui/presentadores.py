from __future__ import annotations

from typing import Any


def extraer_mst_normalizado(mst: dict[str, Any] | None) -> dict[str, Any] | None:
    """Normaliza `ultimo_mst` una sola vez para matriz, lista y consola."""
    if not isinstance(mst, dict):
        return None

    nodos = [str(n) for n in (mst.get("nodos") or [])]
    aristas_raw = mst.get("aristas_mst") or []
    aristas: list[tuple[str, str, float]] = []

    for item in aristas_raw:
        if not isinstance(item, (list, tuple)) or len(item) < 3:
            continue
        u, v, costo = str(item[0]), str(item[1]), float(item[2])
        aristas.append((u, v, costo))
        if u not in nodos:
            nodos.append(u)
        if v not in nodos:
            nodos.append(v)

    if not nodos:
        return None

    indice = {nodo: i for i, nodo in enumerate(nodos)}
    size = len(nodos)
    ady: dict[str, list[tuple[str, float]]] = {nodo: [] for nodo in nodos}

    tabla_mst = mst.get("tabla_adyacencia")
    if isinstance(tabla_mst, dict):
        for u in nodos:
            vistos: set[tuple[str, float]] = set()
            for entrada in tabla_mst.get(u, []):
                if not isinstance(entrada, (list, tuple)) or len(entrada) < 2:
                    continue
                vec, peso = str(entrada[0]), float(entrada[1])
                par = (vec, peso)
                if vec in indice and par not in vistos:
                    vistos.add(par)
                    ady[u].append(par)
    else:
        vistos_por_nodo: dict[str, set[tuple[str, float]]] = {n: set() for n in nodos}
        for u, v, costo in aristas:
            for origen, destino in ((u, v), (v, u)):
                par = (destino, costo)
                if par not in vistos_por_nodo[origen]:
                    vistos_por_nodo[origen].add(par)
                    ady[origen].append(par)

    matriz_raw = mst.get("matriz_adyacencia")
    matriz_valida = (
        isinstance(matriz_raw, list)
        and len(matriz_raw) == size
        and all(isinstance(fila, list) and len(fila) == size for fila in matriz_raw)
    )

    if matriz_valida:
        matriz = [list(fila) for fila in matriz_raw]
    else:
        matriz = [[0.0] * size for _ in range(size)]
        for u, v, costo in aristas:
            i, j = indice[u], indice[v]
            matriz[i][j] = costo
            matriz[j][i] = costo

    return {
        "nodos": nodos,
        "aristas": aristas,
        "ady": ady,
        "matriz": matriz,
        "algoritmo": str(mst.get("algoritmo", "mst")).upper(),
    }

def construir_filas_matriz_mst(
    mst: dict[str, Any] | None,
) -> tuple[list[str], list[list[str]], str] | None:
    datos = extraer_mst_normalizado(mst)  # Asegúrate de tener o importar este helper
    if datos is None:
        return None

    nodos = datos["nodos"]
    matriz = datos["matriz"]
    filas = [
        [origen] + [f"{float(v):.1f}" if isinstance(v, (int, float)) else str(v) for v in fila]
        for origen, fila in zip(nodos, matriz)
    ]
    costo_total = mst.get("costo_total", 0.0) if isinstance(mst, dict) else 0.0
    estado = f"ultimo_mst ({datos['algoritmo']} - No dirigida) | Costo total: {costo_total}"
    return nodos, filas, estado


def construir_filas_matriz_grafo(
    matriz_ady: Any,
    ids_nodos: list[str],
    solo_activas: bool,
) -> tuple[list[list[Any]], str]:
    filas: list[list[Any]] = []
    for orig_id in ids_nodos:
        fila: list[Any] = [orig_id]
        for dest_id in ids_nodos:
            if matriz_ady.existe_arista(orig_id, dest_id):
                peso = matriz_ady.obtener_peso(orig_id, dest_id)
                fila.append(peso if peso is not None else 1)
            else:
                fila.append(0)
        filas.append(fila)

    estado_filtro = "solo_activas=True" if solo_activas else "solo_activas=False"
    metricas = ""
    if hasattr(matriz_ady, "metricas_memoria") and callable(matriz_ady.metricas_memoria):
        m = matriz_ady.metricas_memoria()
        if isinstance(m, dict):
            metricas = (
                f" | Aristas: {m.get('num_aristas', '-')} "
                f"| Celdas: {m.get('celdas_matriz', '-')}"
            )
    return filas, f"Modo: {estado_filtro}{metricas}"

def formatear_cadena_lista(
    elementos: list[str],
    cierre: str = " -> null",
    vacio: str = "null",
) -> str:
    if not elementos:
        return vacio
    return " -> ".join(elementos) + cierre


def construir_filas_lista_mst(
    mst: dict[str, Any] | None,
    cierre: str = " <- null",
) -> tuple[list[tuple[str, str]], str] | None:
    datos = extraer_mst_normalizado(mst)
    if datos is None:
        return None

    nodos = datos["nodos"]
    ady = datos["ady"]
    filas: list[tuple[str, str]] = []

    for nodo in nodos:
        vecinos = [f"{vec} ({peso})" for vec, peso in ady.get(nodo, [])]
        filas.append((nodo, formatear_cadena_lista(vecinos, cierre=cierre)))

    estado = f"Lista ultimo_mst ({datos['algoritmo']} - No dirigida) | Nodos: {len(nodos)}"
    return filas, estado


def construir_filas_lista_grafo(
    grafo: Any,
    ids_nodos: list[str],
    solo_activas: bool = False,
    cierre: str = " <- null",
) -> list[tuple[str, str]]:
    filas: list[tuple[str, str]] = []
    for nodo_id in ids_nodos:
        aristas = grafo.obtener_aristas(nodo_id, solo_activas)
        partes = [f"{a.nodo_destino.id_nodo} ({a.peso})" for a in aristas]
        filas.append((nodo_id, formatear_cadena_lista(partes, cierre=cierre)))
    return filas


def extraer_filas_bfs(resultado: Any, origen: str | None = None) -> list[tuple[Any, str, str, str]]:
    """Extrae filas (paso, li_sale, descubre, fifo) desde el retorno de ejecutar_bfs."""
    origen_label = str(origen) if origen else "—"

    if isinstance(resultado, dict):
        pasos = resultado.get("pasos")
        if isinstance(pasos, list) and pasos:
            filas: list[tuple[Any, str, str, str]] = []
            for idx, item in enumerate(pasos, start=1):
                if not isinstance(item, dict):
                    continue
                paso_raw = item.get("paso", idx)
                paso = idx if paso_raw is None else paso_raw
                sale = item.get("li_sale", item.get("sale", "-"))
                descubre = item.get("descubre", [])
                fifo = item.get("fifo", [])

                if isinstance(descubre, (list, tuple, set)):
                    descubre_str = ", ".join(str(x) for x in descubre) if descubre else "—"
                else:
                    descubre_str = str(descubre) if descubre not in (None, "") else "—"

                if isinstance(fifo, (list, tuple)):
                    fifo_str = " -> ".join(str(x) for x in fifo) if fifo else "[vacía]"
                else:
                    fifo_str = str(fifo) if fifo not in (None, "") else "[vacía]"

                filas.append((paso, str(sale), descubre_str, fifo_str))
            if filas:
                return filas

        visitados = resultado.get("visitados")
        if isinstance(visitados, list) and visitados:
            return [
                (idx, str(nodo), "-", "[sin traza]")
                for idx, nodo in enumerate(visitados, start=1)
            ]

    return [(1, origen_label, "-", "[sin traza]")]