from __future__ import annotations

import inspect
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import networkx as nx

from src.graph.grafo import Grafo
from src.graph.matriz import MatrizAdyacencia
from src.io.loaders import cargar_desde_json
from ui.presentadores import (
    construir_filas_lista_grafo,
    construir_filas_lista_mst,
    construir_filas_matriz_grafo,
    construir_filas_matriz_mst,
    extraer_filas_bfs,
)
try:
    from src.algorithms.bfs import ejecutar_bfs
    from src.algorithms.dfs import ejecutar_dfs
    from src.algorithms.mst import ejecutar_kruskal, ejecutar_prim
except ImportError:
    ejecutar_bfs = None  # type: ignore[assignment]
    ejecutar_dfs = None  # type: ignore[assignment]
    ejecutar_kruskal = None  # type: ignore[assignment]
    ejecutar_prim = None  # type: ignore[assignment]

class AppLogistica(tk.Tk):

    def __init__(self, grafo: Grafo | None = None) -> None:
        super().__init__()
        self.title("Optimizador de Distribución Urbana")
        self.geometry("1180x700")
        self.minsize(920, 580)

        self.grafo= Grafo()
        self.ruta_archivo_actual: Path | None = None
        self.var_solo_activas = tk.BooleanVar(value=True)
        self.ultimo_mst: dict[str, Any] | None = None
        self.modo_vista_grafo:str = "dirigido"
        self.var_algoritmo_mst = tk.StringVar(value="kruskal")
        self.var_fuente_matriz = tk.StringVar(value="grafo")
        self.var_fuente_lista = tk.StringVar(value="grafo")

        self._construir_interfaz()
        self._refrescar_todo()
        self._escribir_resultado(
            "Interfaz inicializada Bienvenido.\n"
            "1. Carga una red en JSON (por ejemplo data/casos_prueba.json o data/red_logistica.json).\n"
            "2. Ajusta si deseas considerar 'Solo aristas activas'.\n"
            "3. Selecciona origen y consulta la pestaña 'Matriz de Adyacencia' y 'Lista de Adyacencia'."
        )

    def _construir_interfaz(self) -> None:
        contenedor = ttk.Frame(self, padding=14)
        contenedor.pack(fill=tk.BOTH, expand=True)

        # Columna izquierda: controles y consola de resultados
        panel_izquierdo = ttk.Frame(contenedor)
        panel_izquierdo.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        # Columna derecha: pestañas de Grafo y Matriz de Adyacencia
        panel_derecho = ttk.Frame(contenedor)
        panel_derecho.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.notebook_derecho = ttk.Notebook(panel_derecho)
        self.notebook_derecho.pack(fill=tk.BOTH, expand=True)

        self._construir_pestana_grafo(self.notebook_derecho)
        self._construir_pestana_matriz(self.notebook_derecho)
        self._construir_pestana_lista(self.notebook_derecho)
        # --- Fila superior: Carga de red y filtro de aristas ---
        marco_carga = ttk.LabelFrame(panel_izquierdo, text="Datos de la Red", padding=10)
        marco_carga.pack(fill=tk.X, pady=(0, 10))

        self.btn_cargar = ttk.Button(
            marco_carga,
            text="Cargar Red (JSON)",
            command=self._on_cargar_red,
        )
        self.btn_cargar.pack(side=tk.LEFT)

        self.chk_solo_activas = ttk.Checkbutton(
            marco_carga,
            text="Solo aristas activas",
            variable=self.var_solo_activas,
            command=self._refrescar_todo,
        )
        self.chk_solo_activas.pack(side=tk.LEFT, padx=(14, 0))

        self.lbl_archivo = ttk.Label(
            marco_carga,
            text="Sin archivo cargado (grafo en memoria)",
            foreground="#555555",
        )
        self.lbl_archivo.pack(side=tk.LEFT, padx=(12, 0))

        # --- Fila media: Selectores de nodos ---
        marco_nodos = ttk.LabelFrame(panel_izquierdo, text="Selección de Nodos", padding=10)
        marco_nodos.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(marco_nodos, text="Nodo Origen:").grid(row=0, column=0, sticky=tk.W, padx=(0, 6))
        self.combo_origen = ttk.Combobox(marco_nodos, state="readonly", width=18)
        self.combo_origen.grid(row=0, column=1, sticky=tk.W, padx=(0, 14))

        self.btn_refrescar_nodos = ttk.Button(
            marco_nodos,
            text="Actualizar Nodos",
            command=self._refrescar_todo,
        )
        self.btn_refrescar_nodos.grid(row=0, column=4, sticky=tk.E)

        # --- Botones de acción: Módulo 1 ---
        marco_acciones = ttk.LabelFrame(panel_izquierdo, text="Módulo 1 - Algoritmos y Análisis", padding=10)
        marco_acciones.pack(fill=tk.X, pady=(0, 10))

        marco_acciones.columnconfigure(0, weight=1)
        marco_acciones.columnconfigure(1, weight=1)

        ttk.Button(
            marco_acciones,
            text="Ejecutar BFS (Menor número de paradas)",
            command=self._on_ejecutar_bfs,
        ).grid(row=0, column=0, sticky=tk.EW, padx=(0, 6), pady=(0, 6))

        ttk.Button(
            marco_acciones,
            text="Ejecutar DFS (Conectividad, Aislados y Ciclos)",
            command=self._on_ejecutar_dfs,
        ).grid(row=0, column=1, sticky=tk.EW, padx=(6, 0), pady=(0, 6))

        ttk.Button(
            marco_acciones,
            text="MST (Kruskal)",
            command=lambda: self._on_calcular_mst("kruskal"),
        ).grid(row=1, column=0, sticky=tk.EW, padx=(0, 4))

        ttk.Button(
            marco_acciones,
            text="MST (Prim)",
            command=lambda: self._on_calcular_mst("prim"),
        ).grid(row=1, column=1, sticky=tk.EW, padx=(4, 6))

        ttk.Button(
            marco_acciones,
            text="Ver Matriz / Comparar Representaciones",
            command=self._on_comparar_representaciones,
        ).grid(row=1, column=2, sticky=tk.EW, padx=(6, 0))

        # --- Área de resultados ---
        marco_resultados = ttk.LabelFrame(panel_izquierdo, text="Resultados", padding=10)
        marco_resultados.pack(fill=tk.BOTH, expand=True)

        barra_superior_res = ttk.Frame(marco_resultados)
        barra_superior_res.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(
            barra_superior_res,
            text="Limpiar consola",
            command=self._limpiar_resultados,
        ).pack(side=tk.RIGHT)

        self.txt_resultados = ScrolledText(
            marco_resultados,
            wrap=tk.WORD,
            font=("Consolas", 10),
            state=tk.DISABLED,
        )
        self.txt_resultados.pack(fill=tk.BOTH, expand=True)

    def _construir_pestana_grafo(self, notebook: ttk.Notebook) -> None:
        marco_grafo = ttk.Frame(notebook, padding=8)
        notebook.add(marco_grafo, text="Vista del Grafo")

        barra_grafo = ttk.Frame(marco_grafo)
        barra_grafo.pack(fill=tk.X, pady=(0, 6))

        # ttk.Button(
        #     barra_grafo,
        #     text="Dibujar / Actualizar Grafo",
        #     command=self._dibujar_grafo_en_ui,
        # ).pack(side=tk.LEFT)

        ttk.Button(
            barra_grafo,
            text="Vista Dirigida (BFS/DFS)",
            command=self._activar_vista_dirigida,
        ).pack(side=tk.LEFT, padx=(6, 0))

        self.lbl_modo_grafo = ttk.Label(
            barra_grafo,
            text="Modo: Dirigido",
            foreground="#444444",
        )
        self.lbl_modo_grafo.pack(side=tk.RIGHT)

        self.figura, self.ax = plt.subplots(figsize=(5, 4), dpi=100)
        self.canvas_grafo = FigureCanvasTkAgg(self.figura, master=marco_grafo)
        self.canvas_grafo.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _construir_pestana_lista(self, notebook: ttk.Notebook) -> None:
        marco_lista = ttk.Frame(notebook, padding=8)
        notebook.add(marco_lista, text="Lista de Adyacencia")

        cabecera = ttk.Frame(marco_lista)
        cabecera.pack(fill=tk.X, pady=(0, 6))

        self.lbl_info_lista = ttk.Label(
            cabecera,
            text="Lista no generada",
            foreground="#444444",
        )
        self.lbl_info_lista.pack(side=tk.LEFT)

        ttk.Button(
            cabecera,
            text="Refrescar Lista",
            command=self._actualizar_vista_lista,
        ).pack(side=tk.RIGHT)

        self.combo_fuente_lista = ttk.Combobox(
            cabecera,
            textvariable=self.var_fuente_lista,
            state="readonly",
            width=16,
            values=("grafo", "ultimo_mst"),
        )
        self.combo_fuente_lista.pack(side=tk.RIGHT, padx=(0, 6))
        self.combo_fuente_lista.bind(
            "<<ComboboxSelected>>",
            lambda _e: self._actualizar_vista_lista(),
        )

        contenedor = ttk.Frame(marco_lista)
        contenedor.pack(fill=tk.BOTH, expand=True)

        scroll_y = ttk.Scrollbar(contenedor, orient=tk.VERTICAL)
        self.tabla_lista = ttk.Treeview(
            contenedor,
            columns=("nodo", "vecinos"),
            show="headings",
            yscrollcommand=scroll_y.set,
        )
        scroll_y.config(command=self.tabla_lista.yview)

        self.tabla_lista.heading("nodo", text="Nodo")
        self.tabla_lista.heading("vecinos", text="Vecinos (destino : peso)")
        self.tabla_lista.column("nodo", width=120, anchor=tk.W, stretch=False)
        self.tabla_lista.column("vecinos", width=480, anchor=tk.W, stretch=True)

        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.tabla_lista.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _construir_pestana_matriz(self, notebook: ttk.Notebook) -> None:
        marco_matriz = ttk.Frame(notebook, padding=8)
        notebook.add(marco_matriz, text="Matriz de Adyacencia")

        cabecera = ttk.Frame(marco_matriz)
        cabecera.pack(fill=tk.X, pady=(0, 6))

        self.lbl_info_matriz = ttk.Label(
            cabecera,
            text="Matriz no generada",
            foreground="#444444",
        )
        self.lbl_info_matriz.pack(side=tk.LEFT)

        ttk.Button(
            cabecera,
            text="Refrescar Matriz",
            command=self._actualizar_vista_matriz,
        ).pack(side=tk.RIGHT)

        self.combo_fuente_matriz = ttk.Combobox(
            cabecera,
            textvariable=self.var_fuente_matriz,
            state="readonly",
            width=16,
            values=("grafo", "ultimo_mst"),
        )
        self.combo_fuente_matriz.pack(side=tk.RIGHT, padx=(0, 6))
        self.combo_fuente_matriz.bind(
            "<<ComboboxSelected>>",
            lambda _e: self._actualizar_vista_matriz(),
        )

        contenedor_tabla = ttk.Frame(marco_matriz)
        contenedor_tabla.pack(fill=tk.BOTH, expand=True)

        scroll_y = ttk.Scrollbar(contenedor_tabla, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(contenedor_tabla, orient=tk.HORIZONTAL)

        self.tabla_matriz = ttk.Treeview(
            contenedor_tabla,
            show="headings",
            yscrollcommand=scroll_y.set,
            xscrollcommand=scroll_x.set,
        )
        scroll_y.config(command=self.tabla_matriz.yview)
        scroll_x.config(command=self.tabla_matriz.xview)

        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tabla_matriz.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _crear_matriz(self) -> Any | None:
        if MatrizAdyacencia is None:
            return None
        solo_activas = self.var_solo_activas.get()
        try:
            return MatrizAdyacencia(self.grafo, solo_activas=solo_activas)
        except TypeError:
            return MatrizAdyacencia(self.grafo)

    def _limpiar_tabla_matriz(self) -> None:
        self.tabla_matriz.delete(*self.tabla_matriz.get_children())
        self.tabla_matriz["columns"] = []

    def _configurar_columnas_matriz(self, ids: list[str], etiqueta_esquina: str) -> None:
        columnas = ["origen"] + ids
        self.tabla_matriz["columns"] = columnas

        self.tabla_matriz.heading("origen", text=etiqueta_esquina)
        self.tabla_matriz.column("origen", width=125, anchor=tk.CENTER, stretch=False)

        for dest_id in ids:
            self.tabla_matriz.heading(dest_id, text=dest_id)
            self.tabla_matriz.column(dest_id, width=68, anchor=tk.CENTER, stretch=False)

    def _actualizar_vista_matriz(self) -> None:
        if not hasattr(self, "tabla_matriz"):
            return

        fuente = self.var_fuente_matriz.get() if hasattr(self, "var_fuente_matriz") else "grafo"
        solo_activas = self.var_solo_activas.get()
        self._limpiar_tabla_matriz()

        if fuente == "ultimo_mst":
            resultado = construir_filas_matriz_mst(self.ultimo_mst)
            if resultado is None:
                self.lbl_info_matriz.configure(
                    text="Aún no hay ultimo_mst calculado (ejecuta Kruskal o Prim)."
                )
                return
            nodos_mst, filas, estado = resultado
            self._configurar_columnas_matriz(nodos_mst, "Nodo \\ Nodo (MST)")
        else:
            ids = self._obtener_ids_nodos()
            if not ids:
                self.lbl_info_matriz.configure(text="Grafo sin nodos para mostrar en matriz.")
                return
            matriz = self._crear_matriz()
            if matriz is None:
                self.lbl_info_matriz.configure(
                    text="MatrizAdyacencia no disponible en src/graph/matriz.py"
                )
                return
            self._configurar_columnas_matriz(ids, "Origen \\ Destino")
            filas, estado = construir_filas_matriz_grafo(matriz, ids, solo_activas)

        for fila in filas:
            self.tabla_matriz.insert("", tk.END, values=fila)
        self.lbl_info_matriz.configure(text=estado)
 
    def _actualizar_vista_lista(self) -> None:
        if not hasattr(self, "tabla_lista"):
            return

        self.tabla_lista.delete(*self.tabla_lista.get_children())
        fuente = self.var_fuente_lista.get() if hasattr(self, "var_fuente_lista") else "grafo"
        solo_activas = self.var_solo_activas.get()

        if fuente == "ultimo_mst":
            resultado = construir_filas_lista_mst(self.ultimo_mst, cierre=" <- null")
            if resultado is None:
                self.lbl_info_lista.configure(
                    text="Aún no hay ultimo_mst calculado (ejecuta Kruskal o Prim)."
                )
                return
            filas, estado = resultado
        else:
            ids = self._obtener_ids_nodos()
            if not ids:
                self.lbl_info_lista.configure(text="Grafo sin nodos.")
                return
            filas = construir_filas_lista_grafo(
                self.grafo,
                ids,
                solo_activas=solo_activas,
                cierre=" <- null",
            )
            filtro = "solo_activas=True" if solo_activas else "solo_activas=False"
            estado = f"Lista del Grafo (Dirigido, {filtro}) | Nodos: {len(ids)}"

        for fila in filas:
            self.tabla_lista.insert("", tk.END, values=fila)
        self.lbl_info_lista.configure(text=estado)
   
    def _obtener_posiciones_base(self) -> dict[str, tuple[float, float]]:
        dg = nx.DiGraph()
        for id_nodo in self.grafo.nodos:
            dg.add_node(id_nodo)
        for origen_id, aristas in self.grafo.aristas.items():
            for arista in aristas:
                dg.add_edge(origen_id, arista.nodo_destino.id_nodo)
        if dg.number_of_nodes() == 0:
            return {}
        return nx.spring_layout(dg, seed=42)

    def _activar_vista_dirigida(self) -> None:
        self.modo_vista_grafo = "dirigido"
        self._dibujar_grafo_en_ui()
   
    def _dibujar_grafo_en_ui(self) -> None:
        if self.modo_vista_grafo == "mst" and self.ultimo_mst is not None:
            self._dibujar_mst_en_ui(self.ultimo_mst)
            return

        self.modo_vista_grafo = "dirigido"
        self.lbl_modo_grafo.configure(text="Modo: Dirigido")

        self.ax.clear()
        dg = nx.DiGraph()
        solo_activas = self.var_solo_activas.get()

        for id_nodo, nodo in self.grafo.nodos.items():
            tipo = getattr(nodo, "tipo", "")
            etiqueta = f"{id_nodo}\n({tipo})" if tipo else id_nodo
            dg.add_node(id_nodo, label=etiqueta)

        activas: list[tuple[str, str]] = []
        inactivas: list[tuple[str, str]] = []
        etiquetas: dict[tuple[str, str], str] = {}

        for origen_id, aristas in self.grafo.aristas.items():
            for arista in aristas:
                destino_id = arista.nodo_destino.id_nodo
                es_activa = bool(getattr(arista, "activa", True))
                if solo_activas and not es_activa:
                    continue

                dg.add_edge(origen_id, destino_id)
                costo = getattr(arista, "costo_distancia", None)
                peso = getattr(arista, "peso", None)
                if costo is not None and peso is not None:
                    etiquetas[(origen_id, destino_id)] = f"d={costo}, p={peso}"
                elif costo is not None:
                    etiquetas[(origen_id, destino_id)] = f"d={costo}"
                elif peso is not None:
                    etiquetas[(origen_id, destino_id)] = f"p={peso}"

                if es_activa:
                    activas.append((origen_id, destino_id))
                else:
                    inactivas.append((origen_id, destino_id))

        if dg.number_of_nodes() == 0:
            self.ax.text(0.5, 0.5, "Grafo vacío", ha="center", va="center")
            self.ax.axis("off")
            self.canvas_grafo.draw()
            return

        pos = self._obtener_posiciones_base()
        nx.draw_networkx_nodes(dg, pos, ax=self.ax, node_size=900, node_color="#90CAF9")
        nx.draw_networkx_labels(
            dg, pos, ax=self.ax, labels=nx.get_node_attributes(dg, "label"), font_size=7
        )
        if activas:
            nx.draw_networkx_edges(
                dg, pos, ax=self.ax, edgelist=activas, arrows=True, edge_color="#1E88E5", width=1.8
            )
        if inactivas:
            nx.draw_networkx_edges(
                dg,
                pos,
                ax=self.ax,
                edgelist=inactivas,
                arrows=True,
                edge_color="#9E9E9E",
                style="dashed",
                width=1.4,
            )
        if etiquetas:
            nx.draw_networkx_edge_labels(dg, pos, ax=self.ax, edge_labels=etiquetas, font_size=6)

        self.ax.axis("off")
        self.figura.tight_layout()
        self.canvas_grafo.draw()

    def _dibujar_mst_en_ui(self, resultado: dict[str, Any]) -> None:
        alg = str(resultado.get("algoritmo", "kruskal")).upper()
        self.lbl_modo_grafo.configure(text=f"Modo: MST ({alg} - No dirigido)")

        self.ax.clear()
        g_mst = nx.Graph()

        nodos = resultado.get("nodos") or list(self.grafo.nodos.keys())
        etiquetas: dict[str, str] = {}
        for id_nodo in nodos:
            nodo = self.grafo.nodos.get(id_nodo)
            tipo = getattr(nodo, "tipo", "") if nodo is not None else ""
            etiquetas[id_nodo] = f"{id_nodo}\n({tipo})" if tipo else id_nodo
            g_mst.add_node(id_nodo)

        if g_mst.number_of_nodes() == 0:
            self.ax.text(0.5, 0.5, "Grafo vacío", ha="center", va="center")
            self.ax.axis("off")
            self.canvas_grafo.draw()
            return

        pos = self._obtener_posiciones_base()

        # Contexto tenue sin flechas (resto de pares activos del grafo)
        base_edges: set[tuple[str, str]] = set()
        solo_activas = self.var_solo_activas.get()
        for origen_id, aristas in self.grafo.aristas.items():
            for arista in aristas:
                destino_id = arista.nodo_destino.id_nodo
                if origen_id == destino_id:
                    continue
                if solo_activas and not bool(getattr(arista, "activa", True)):
                    continue
                par = (origen_id, destino_id) if origen_id < destino_id else (destino_id, origen_id)
                base_edges.add(par)

        aristas_mst = resultado.get("aristas_mst") or []
        mst_edges: list[tuple[str, str]] = []
        edge_labels: dict[tuple[str, str], str] = {}
        for u, v, costo in aristas_mst:
            par = (u, v) if u < v else (v, u)
            mst_edges.append(par)
            edge_labels[par] = f"d={costo}"

        fondo_edges = [e for e in sorted(base_edges) if e not in set(mst_edges)]

        nx.draw_networkx_nodes(
            g_mst, pos, ax=self.ax, node_size=900, node_color="#A5D6A7"
        )
        nx.draw_networkx_labels(g_mst, pos, ax=self.ax, labels=etiquetas, font_size=7)

        if fondo_edges:
            nx.draw_networkx_edges(
                g_mst,
                pos,
                ax=self.ax,
                edgelist=fondo_edges,
                edge_color="#CFD8DC",
                style="dotted",
                width=1.2,
            )

        if mst_edges:
            nx.draw_networkx_edges(
                g_mst,
                pos,
                ax=self.ax,
                edgelist=mst_edges,
                edge_color="#2E7D32",
                width=3.0,
            )
            nx.draw_networkx_edge_labels(
                g_mst, pos, ax=self.ax, edge_labels=edge_labels, font_size=7
            )

        costo_total = resultado.get("costo_total", 0.0)
        self.ax.set_title(f"MST ({alg} - No dirigido) | Costo total: {costo_total}", fontsize=9)
        self.ax.axis("off")
        self.figura.tight_layout()
        self.canvas_grafo.draw()

    def _obtener_ids_nodos(self) -> list[str]:
        if hasattr(self.grafo, "obtener_nodos") and callable(self.grafo.obtener_nodos):
            nodos = self.grafo.obtener_nodos()
            if isinstance(nodos, dict):
                return sorted(nodos.keys())
            return sorted(getattr(n, "id_nodo", str(n)) for n in nodos)
        return sorted(self.grafo.nodos.keys())

    def _refrescar_selectores_nodos(self) -> None:
        ids = self._obtener_ids_nodos()
        self.combo_origen["values"] = ids

        if ids:
            if self.combo_origen.get() not in ids:
                self.combo_origen.current(0)
        else:
            self.combo_origen.set("")

    def _refrescar_todo(self) -> None:
        self._refrescar_selectores_nodos()
        self._dibujar_grafo_en_ui()
        self._actualizar_vista_matriz()
        self._actualizar_vista_lista()

    def _obtener_seleccion_nodos(self) -> str | None:
        origen = self.combo_origen.get().strip() or None
        return origen

    def _escribir_resultado(self, texto: str) -> None:
        self.txt_resultados.configure(state=tk.NORMAL)
        if self.txt_resultados.index("end-1c") != "1.0":
            self.txt_resultados.insert(tk.END, "\n" + "-" * 60 + "\n")
        self.txt_resultados.insert(tk.END, texto + "\n")
        self.txt_resultados.see(tk.END)
        self.txt_resultados.configure(state=tk.DISABLED)

    def _limpiar_resultados(self) -> None:
        self.txt_resultados.configure(state=tk.NORMAL)
        self.txt_resultados.delete("1.0", tk.END)
        self.txt_resultados.configure(state=tk.DISABLED)

    def _invocar_con_filtro(self, func: Any, *args: Any, **kwargs: Any) -> Any:
        """Pasa solo_activas si la función lo acepta en su firma."""
        params = inspect.signature(func).parameters
        if "solo_activas" in params and "solo_activas" not in kwargs:
            kwargs["solo_activas"] = self.var_solo_activas.get()
        return func(*args, **kwargs)

    # --- Callbacks conectados a src/ ---

    def _on_cargar_red(self) -> None:
        ruta = filedialog.askopenfilename(
            title="Seleccionar archivo de red logística",
            initialdir="data",
            filetypes=[
                ("JSON", "*.json"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if not ruta:
            return

        if cargar_desde_json is None:
            messagebox.showerror(
                "Loader no disponible",
                "No se pudo importar cargar_desde_json desde src.io.loaders.",
            )
            return

        try:
            grafo_cargado = cargar_desde_json(Path(ruta))
        except Exception as exc:
            messagebox.showerror("Error al cargar red", f"No se pudo cargar el archivo:\n{exc}")
            return

        self.grafo = grafo_cargado
        self.ruta_archivo_actual = Path(ruta)
        self.lbl_archivo.configure(
            text=f"Archivo: {self.ruta_archivo_actual.name}",
            foreground="#1B5E20",
        )
        self._refrescar_todo()
        self._escribir_resultado(
            f"[CARGA DE RED]\n"
            f"Archivo: {self.ruta_archivo_actual.name}\n"
            f"Nodos cargados: {len(self._obtener_ids_nodos())}"
        )

# implementación de los paneles de bfs y dfs 
 
    def _mostrar_tabla_bfs(
        self,
        resultado: Any,
        origen: str | None = None,
        animado: bool = True,
        delay_ms: int = 350,
    ) -> None:
        origen_resuelto = (
            origen
            if origen
            else (resultado.get("origen") if isinstance(resultado, dict) else None)
        )
        origen_label = str(origen_resuelto) if origen_resuelto else "primero"

        win = tk.Toplevel(self)
        win.title(f"Seguimiento BFS ({origen_label})")
        win.geometry("780x410")
        win.transient(self)
        win.lift()

        marco = ttk.Frame(win, padding=12)
        marco.pack(fill=tk.BOTH, expand=True)
        ttk.Label(
            marco,
            text=(
                f"Seguimiento BFS | Origen: {origen_label} | "
                f"solo_activas={self.var_solo_activas.get()}"
            ),
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor=tk.W, pady=(0, 8))

        cont = ttk.Frame(marco)
        cont.pack(fill=tk.BOTH, expand=True)

        cols = (
            ("paso", "Paso", 70, tk.CENTER),
            ("li_sale", "li(sale)", 120, tk.CENTER),
            ("descubre", "Qué descubre", 270, tk.W),
            ("fifo", "FIFO", 280, tk.W),
        )
        tabla = ttk.Treeview(
            cont, columns=[c[0] for c in cols], show="headings", height=12
        )
        for key, titulo, ancho, align in cols:
            tabla.heading(key, text=titulo)
            tabla.column(
                key, width=ancho, anchor=align, stretch=key in ("descubre", "fifo")
            )

        sb = ttk.Scrollbar(cont, orient=tk.VERTICAL, command=tabla.yview)
        tabla.configure(yscrollcommand=sb.set)
        tabla.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        filas = extraer_filas_bfs(resultado, origen_resuelto)
        estado = {"activa": True, "after_id": None}

        def cancelar() -> None:
            estado["activa"] = False
            if estado["after_id"] is not None:
                try:
                    win.after_cancel(estado["after_id"])
                except tk.TclError:
                    pass
                estado["after_id"] = None

        def mostrar_todo() -> None:
            cancelar()
            tabla.delete(*tabla.get_children())
            for fila in filas:
                tabla.insert("", tk.END, values=fila)

        def paso_siguiente(idx: int) -> None:
            if not estado["activa"] or not win.winfo_exists() or idx >= len(filas):
                return
            item_id = tabla.insert("", tk.END, values=filas[idx])
            tabla.see(item_id)
            if idx + 1 < len(filas):
                estado["after_id"] = win.after(delay_ms, paso_siguiente, idx + 1)
            else:
                estado["after_id"] = None

        def cerrar() -> None:
            cancelar()
            if win.winfo_exists():
                win.destroy()

        win.protocol("WM_DELETE_WINDOW", cerrar)
        barra = ttk.Frame(marco)
        barra.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(barra, text="Mostrar todo", command=mostrar_todo).pack(side=tk.LEFT)
        ttk.Button(barra, text="Cerrar", command=cerrar).pack(side=tk.RIGHT)

        if not animado or delay_ms <= 0 or len(filas) <= 1:
            mostrar_todo()
        else:
            paso_siguiente(0)
        
    def _on_ejecutar_bfs(self) -> None:
        origen = self._obtener_seleccion_nodos() 
        if ejecutar_bfs is None:
            messagebox.showwarning(
                "Módulo pendiente",
                "ejecutar_bfs aún no está conectado en src/algorithms/bfs.py.",
            )
            return

        try:
            resultado = self._invocar_con_filtro(ejecutar_bfs, self.grafo, origen)
        except ValueError as exc:
            messagebox.showerror("Error en BFS", str(exc))
            return
        except Exception as exc:
            messagebox.showerror("Error inesperado en BFS", str(exc))
            return

        self._escribir_resultado(
            f"[BFS | origen={origen or 'primero'} | solo_activas={self.var_solo_activas.get()}]\n{resultado}"
        )
        self._mostrar_tabla_bfs(resultado, origen)
      
    def _mostrar_tabla_dfs(
        self,
        filas: list[dict[str, Any]],
        origen: str | None = None,
    ) -> None:
        """Abre una ventana con la tabla de trazas de DFS."""
        origen_label = str(origen) if origen else "primero"

        win = tk.Toplevel(self)
        win.title(f"Seguimiento DFS ({origen_label})")
        win.geometry("980x430")
        win.transient(self)
        win.lift()

        marco = ttk.Frame(win, padding=12)
        marco.pack(fill=tk.BOTH, expand=True)
        ttk.Label(
            marco,
            text=(
                f"Seguimiento DFS | Origen: {origen_label} | "
                f"solo_activas={self.var_solo_activas.get()}"
            ),
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor=tk.W, pady=(0, 8))

        cont = ttk.Frame(marco)
        cont.pack(fill=tk.BOTH, expand=True)

        cols = (
            ("paso", "Paso", 60, tk.CENTER),
            ("evento", "Evento", 105, tk.CENTER),
            ("nodo", "Nodo", 85, tk.CENTER),
            ("vecinos", "Vecinos", 160, tk.W),
            ("pila", "Pila", 210, tk.W),
            ("descubrimiento", "d", 65, tk.CENTER),
            ("finalizacion", "f", 65, tk.CENTER),
            ("padre", "Padre", 90, tk.CENTER),
        )
        tabla = ttk.Treeview(
            cont, columns=[c[0] for c in cols], show="headings", height=13
        )
        for key, titulo, ancho, align in cols:
            tabla.heading(key, text=titulo)
            tabla.column(
                key, width=ancho, anchor=align, stretch=key in ("vecinos", "pila")
            )

        sb_y = ttk.Scrollbar(cont, orient=tk.VERTICAL, command=tabla.yview)
        sb_x = ttk.Scrollbar(cont, orient=tk.HORIZONTAL, command=tabla.xview)
        tabla.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)

        sb_y.pack(side=tk.RIGHT, fill=tk.Y)
        sb_x.pack(side=tk.BOTTOM, fill=tk.X)
        tabla.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        for fila in filas:
            paso = fila.get("paso", "-")
            evento = fila.get("evento", "-")
            nodo = fila.get("nodo", "-")

            vecinos = fila.get("vecinos") or []
            vecinos_str = ", ".join(str(v) for v in vecinos) if vecinos else "-"

            pila = fila.get("pila") or []
            pila_str = " -> ".join(str(p) for p in pila) if pila else "[]"

            descubrimiento = fila.get("descubrimiento")
            d_str = "-" if descubrimiento is None else str(descubrimiento)

            finalizacion = fila.get("finalizacion")
            f_str = "-" if finalizacion is None else str(finalizacion)

            padre = fila.get("padre")
            padre_str = "-" if padre is None else str(padre)

            tabla.insert(
                "",
                tk.END,
                values=(
                    paso,
                    evento,
                    nodo,
                    vecinos_str,
                    pila_str,
                    d_str,
                    f_str,
                    padre_str,
                ),
            )

        barra = ttk.Frame(marco)
        barra.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(barra, text="Cerrar", command=win.destroy).pack(side=tk.RIGHT)
  
    def _on_ejecutar_dfs(self) -> None:
        origen = self._obtener_seleccion_nodos()

        if ejecutar_dfs is None:
            messagebox.showwarning("Módulo pendiente", "ejecutar_dfs aún no está conectado en src/algorithms/dfs.py.")
            return

        try:
            resultado = self._invocar_con_filtro(ejecutar_dfs, self.grafo, origen)
        except ValueError as exc:
            messagebox.showerror("Error en DFS", str(exc))
            return
        except Exception as exc:
            messagebox.showerror("Error inesperado en DFS", str(exc))
            return

        filas= resultado.get("tabla", []) if isinstance(resultado, dict) else []
        origen_real= resultado.get("origen",origen) if isinstance(resultado, dict) else origen
        self._escribir_resultado(
            f"[DFS | origen={origen_real or 'primero'} | solo_activas={self.var_solo_activas.get()}]\n{resultado}"
        )
        self._mostrar_tabla_dfs(filas, origen_real)

    def _on_calcular_mst(self, algoritmo: str | None = None) -> None:
        alg = (algoritmo or self.var_algoritmo_mst.get() or "kruskal").lower()
        solo_activas = self.var_solo_activas.get()
        origen = self.combo_origen.get().strip() or None

        try:
            if alg == "prim":
                if ejecutar_prim is None:
                    messagebox.showwarning("Módulo pendiente", "ejecutar_prim no está disponible.")
                    return
                resultado = ejecutar_prim(self.grafo, nodo_inicio=origen, solo_activas=solo_activas)
            else:
                if ejecutar_kruskal is None:
                    messagebox.showwarning("Módulo pendiente", "ejecutar_kruskal no está disponible.")
                    return
                resultado = ejecutar_kruskal(self.grafo, solo_activas=solo_activas)
        except Exception as exc:
            messagebox.showerror("Error en MST", str(exc))
            return

        self.ultimo_mst = resultado if isinstance(resultado, dict) else None
        if self.ultimo_mst is not None:
            self.modo_vista_grafo = "mst"
            if hasattr(self, "notebook_derecho"):
                self.notebook_derecho.select(0)
            self._dibujar_mst_en_ui(self.ultimo_mst)

            if hasattr(self, "var_fuente_matriz"):
                self.var_fuente_matriz.set("ultimo_mst")
            if hasattr(self, "var_fuente_lista"):
                self.var_fuente_lista.set("ultimo_mst")
                self._actualizar_vista_lista()    
            if hasattr(self, "tabla_matriz"):
                self._actualizar_vista_matriz()

            aristas_txt = ", ".join(
                f"{u}—{v} (peso={costo})"
                for u, v, costo in self.ultimo_mst.get("aristas_mst", [])
            ) or "ninguna"

            nodos_mst = self.ultimo_mst.get("nodos", [])
            matriz_mst = self.ultimo_mst.get("matriz_adyacencia", [])
            lineas_matriz = []
            if nodos_mst and matriz_mst:
                lineas_matriz.append("     " + " ".join(f"{n:>6}" for n in nodos_mst))
                for nodo, fila in zip(nodos_mst, matriz_mst):
                    lineas_matriz.append(
                        f"{nodo:<4} " + " ".join(f"{float(v):>6.1f}" for v in fila)
                    )
            matriz_txt = "\n".join(lineas_matriz) if lineas_matriz else "(vacía)"

            self._escribir_resultado(
                f"[MST - {alg.upper()} | no dirigido | solo_activas={solo_activas}]\n"
                f"Mensaje: {self.ultimo_mst.get('mensaje', '')}\n"
                f"Conexo: {self.ultimo_mst.get('es_conexo', False)} | "
                f"Peso total: {self.ultimo_mst.get('costo_total', 0.0)}\n"
                f"Aristas: {aristas_txt}\n"
                f"Matriz ultimo_mst:\n{matriz_txt}"
            )
        else:
            self._escribir_resultado(f"[MST - {alg.upper()}]\n{resultado}")
            
    def _on_comparar_representaciones(self) -> None:
        self._actualizar_vista_matriz()
        self.notebook_derecho.select(1)  # Cambia a la pestaña Matriz de Adyacencia

        matriz = self._crear_matriz()
        stats = self.grafo.estadisticas() if hasattr(self.grafo, "estadisticas") else {}
        metricas = (
            matriz.metricas_memoria()
            if matriz is not None and hasattr(matriz, "metricas_memoria")
            else "No disponible"
        )

        self._escribir_resultado(
            f"[LISTA VS. MATRIZ DE ADYACENCIA | solo_activas={self.var_solo_activas.get()}]\n"
            f"Estadísticas grafo: {stats}\n"
            f"Métricas matriz: {metricas}\n"
            f"Complejidad espacial: Lista O(V + E) | Matriz O(V^2)"
        )


def ejecutar_app(grafo: Grafo | None = None) -> None:
    app = AppLogistica(grafo=grafo)
    app.mainloop()


if __name__ == "__main__":
    ejecutar_app()