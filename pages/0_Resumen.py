"""Resumen - página principal: indicadores, flujo reciente y últimos movimientos"""
import plotly.graph_objects as go
import streamlit as st

from src.modelos import formato_moneda
import utils.ui_utils as ui
import utils.verification_utils as vu
from utils import estilos as es

gestor = ui.obtener_gestor()
u = gestor.usuario
meses = u.meses_disponibles()
ultimo = meses[-1] if meses else None

es.encabezado("Resumen financiero",
              "Registra, analiza y planifica tu dinero en un solo lugar.",
              eyebrow=f"Datos hasta {ui.nombre_mes(ultimo)}" if ultimo else "Sin datos")

# Indicadores
ingresos = u.total_ingresos()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Saldo disponible", formato_moneda(u.saldo()))
c2.metric("Ingresos totales", formato_moneda(ingresos))
c3.metric("Gastos totales", formato_moneda(u.total_gastos()))
c4.metric("Tasa de ahorro", f"{(u.saldo() / ingresos * 100) if ingresos else 0:.1f}%")

# Flujo reciente y últimos movimientos
izq, der = st.columns([3, 2], gap="large")
with izq:
    es.seccion("Flujo de los últimos 6 meses", "Ingresos vs. gastos")
    with st.container(border=True):
        recientes = meses[-6:]
        etiquetas = [ui.nombre_mes(m) for m in recientes]
        fig = go.Figure()
        fig.add_bar(x=etiquetas, y=[u.total_ingresos(m) for m in recientes], name="Ingresos",
                    marker_color=es.POSITIVO, marker_cornerradius=6,
                    hovertemplate="%{x}<br>Ingresos: $%{y:,.2f}<extra></extra>")
        fig.add_bar(x=etiquetas, y=[u.total_gastos(m) for m in recientes], name="Gastos",
                    marker_color=es.NEGATIVO, marker_cornerradius=6,
                    hovertemplate="%{x}<br>Gastos: $%{y:,.2f}<extra></extra>")
        fig.update_layout(barmode="group", yaxis_tickprefix="$", yaxis_tickformat=",.0f")
        es.mostrar_grafica(fig, alto=320)

with der:
    es.seccion("Últimos movimientos")
    with st.container(border=True, height=372):
        ultimos = sorted(u.transacciones, key=lambda t: t.fecha, reverse=True)[:8]
        es.lista_movimientos(ultimos, formato_moneda)
    st.page_link("pages/1_Registrar.py", label="Ver todo el historial", icon=":material/arrow_forward:")

# Accesos rápidos
es.seccion("¿Qué quieres hacer?")
a1, a2, a3, a4 = st.columns(4)
accesos = [
    (a1, "pages/1_Registrar.py", "Registrar un movimiento", ":material/add_card:"),
    (a2, "pages/2_Dashboard.py", "Analizar mis gastos", ":material/monitoring:"),
    (a3, "pages/4_Planificar.py", "Planificar compras y ahorro", ":material/savings:"),
    (a4, "pages/5_Asesor_IA.py", "Pedir un consejo a la IA", ":material/auto_awesome:"),
]
for col, pagina, texto, icono in accesos:
    with col, st.container(border=True):
        st.page_link(pagina, label=texto, icon=icono)

# Datos
es.seccion("Datos", st.session_state.get(ui.CLAVE_FUENTE, ""))
with st.container(border=True):
    col_a, col_b = st.columns([3, 1], gap="large")
    with col_a:
        archivo = st.file_uploader("Usar otro archivo (CSV o Excel con las columnas del proyecto)",
                                   type=["csv", "xlsx"])
        if archivo is not None and st.session_state.get("ultimo_archivo") != archivo.file_id:
            try:
                filas = ui.cargar_archivo_subido(archivo)
                st.session_state["ultimo_archivo"] = archivo.file_id
                ui.avisar_despues(f"Archivo cargado: {filas} movimientos (solo en esta sesión)")
                st.rerun()
            except Exception as e:
                st.error(f"No se pudo leer el archivo: {e}")
    with col_b:
        st.download_button("Descargar movimientos", icon=":material/download:",
                           data=gestor.dataframe().to_csv(index=False).encode("utf-8"),
                           file_name="finanzapp_transacciones.csv", mime="text/csv", width="stretch")
        if st.button("Datos del proyecto", icon=":material/restart_alt:", width="stretch"):
            ui.reiniciar_datos()
            st.session_state.pop("ultimo_archivo", None)
            st.rerun()

# Estado del equipo
es.seccion("Estado de los módulos del equipo")
f = ui.funcion_del_equipo
es.tarjetas_modulos([
    ("Integrante 1", "Datos, clases, pila y cola", True),
    ("Integrante 2", "Ordenamiento", ui.esta_implementado(f("ordenamiento", "quick_sort"))),
    ("Integrante 2", "Comparación de tiempos", ui.esta_implementado(f("rendimiento", "comparar_algoritmos"))),
    ("Integrante 3", "Mochila (qué comprar)", ui.esta_implementado(f("optimizacion", "mochila"))),
    ("Integrante 3", "Plan de ahorro voraz", ui.esta_implementado(f("optimizacion", "plan_ahorro_voraz"))),
    ("Integrante 3", "Asesor IA", ui.esta_implementado(f("asesor_ia", "pedir_consejo"))),
    ("Integrante 4", "Análisis con pandas", ui.esta_implementado(f("analisis", "resumen_mensual"))),
    ("Integrante 4", "Gráficas para el PPT", ui.esta_implementado(f("graficas", "grafica_categorias"))),
])

with st.expander("Librerías requeridas", icon=":material/build:"):
    for lib in vu.LIBRERIAS_REQUERIDAS:
        if vu.verificar_instalacion(lib):
            st.markdown(f":green[:material/check_circle:] **{lib}** instalada")
        else:
            st.markdown(f":red[:material/cancel:] **{lib}** no encontrada · ejecuta `pip install -r requirements.txt`")

st.caption("Proyecto final · Samsung Innovation Campus · Módulo de Python")
