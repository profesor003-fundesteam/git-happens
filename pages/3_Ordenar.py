"""Ordenar - algoritmos de ordenamiento"""
import time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.modelos import formato_moneda
import utils.ui_utils as ui
from utils import estilos as es

gestor = ui.obtener_gestor()

es.encabezado("Ordenar movimientos", "Ordena tu historial con los algoritmos vistos en el curso.",
              eyebrow="Algoritmos")

modulo_listo = ui.esta_implementado(ui.funcion_del_equipo("ordenamiento", "quick_sort"))
if not modulo_listo:
    es.aviso_en_desarrollo("Integrante 2", "El módulo de ordenamiento")
    st.caption("Mientras tanto, esta página usa `sorted()` de Python para mostrar el resultado.")

CAMPOS = {"Monto": "monto", "Fecha": "fecha", "Categoría": "categoria"}
ALGORITMOS = {"Quick sort": "quick_sort", "Merge sort": "merge_sort", "Burbuja": "burbuja"}

with st.container(border=True):
    c1, c2, c3, c4 = st.columns(4)
    campo = c1.selectbox("Ordenar por", list(CAMPOS))
    algoritmo = c2.selectbox("Algoritmo", list(ALGORITMOS), disabled=not modulo_listo)
    direccion = c3.selectbox("Orden", ["Mayor a menor", "Menor a mayor"])
    solo = c4.selectbox("Mostrar", ["Todos", "Solo gastos", "Solo ingresos"])

lista = gestor.transacciones
if solo == "Solo gastos":
    lista = [t for t in lista if t.es_gasto]
elif solo == "Solo ingresos":
    lista = [t for t in lista if t.es_ingreso]
if ALGORITMOS[algoritmo] == "burbuja" and len(lista) > 2000:
    st.caption("Burbuja es O(n²): se usan solo las 2,000 transacciones más recientes.")
    lista = lista[:2000]

inicio = time.perf_counter()
resultado, temporal = ui.ordenar_transacciones(lista, CAMPOS[campo], direccion == "Mayor a menor",
                                              ALGORITMOS[algoritmo])
ms = (time.perf_counter() - inicio) * 1000

m1, m2, m3 = st.columns(3)
m1.metric("Movimientos ordenados", f"{len(resultado):,}")
m2.metric("Algoritmo", "sorted() temporal" if temporal else algoritmo)
m3.metric("Tiempo", f"{ms:.2f} ms")
st.dataframe(ui.tabla_transacciones(resultado), hide_index=True, width="stretch",
             column_config=ui.CONFIG_TABLA, height=420)

# Top gastos
es.seccion("Los 10 gastos más grandes")
top_gastos = ui.funcion_del_equipo("ordenamiento", "top_gastos")
if ui.esta_implementado(top_gastos):
    top = ui.llamar("Integrante 2", "Top gastos", top_gastos, gestor.transacciones, 10)
else:
    top = sorted([t for t in gestor.transacciones if t.es_gasto], key=lambda t: t.monto, reverse=True)[:10]
if top:
    with st.container(border=True):
        izq, der = st.columns([3, 2], gap="large")
        with izq:
            etiquetas = [f"{t.descripcion or t.categoria} · {es.fecha_corta(t.fecha)}" for t in top][::-1]
            fig = go.Figure(go.Bar(x=[t.monto for t in top][::-1], y=etiquetas, orientation="h",
                                   marker_color=es.MARINO, marker_cornerradius=4,
                                   hovertemplate="%{y}<br>$%{x:,.2f}<extra></extra>"))
            fig.update_layout(xaxis_tickprefix="$", yaxis=dict(tickfont=dict(size=12)))
            es.mostrar_grafica(fig, alto=360)
        with der:
            st.metric("Suman", formato_moneda(sum(t.monto for t in top)))
            es.lista_movimientos(top[:5], formato_moneda)

# Comparación de algoritmos
es.seccion("Comparación de tiempos", "Burbuja O(n²) vs. merge y quick sort O(n log n)")
comparar = ui.funcion_del_equipo("ordenamiento", "comparar")
if not ui.esta_implementado(comparar):
    ui.aviso_pendiente("Integrante 2", "La comparación de tiempos")
elif st.button("Medir algoritmos", type="primary", icon=":material/timer:"):
    with st.spinner("Midiendo... burbuja puede tardar unos segundos"):
        tiempos = ui.llamar("Integrante 2", "La comparación de tiempos", comparar, gestor.transacciones)
    if tiempos is not None and not tiempos.empty:
        t = pd.DataFrame(tiempos)
        fig = go.Figure()
        for i, col in enumerate(c for c in t.columns if c != "n"):
            fig.add_scatter(x=t["n"], y=t[col], name=col, mode="lines+markers",
                            line=dict(width=2.5, color=es.CATEGORICOS[i % len(es.CATEGORICOS)]))
        fig.update_layout(yaxis_type="log", yaxis_title_text="segundos (escala log)",
                          xaxis_title_text="cantidad de datos")
        es.mostrar_grafica(fig)
        st.dataframe(t, hide_index=True)
