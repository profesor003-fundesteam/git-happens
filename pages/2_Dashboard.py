"""Dashboard - análisis de los datos"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import analisis
from src.config import TIPO_GASTO, TIPO_INGRESO
from src.modelos import formato_moneda
import utils.ui_utils as ui
from utils import estilos as es


def dato_del_punto(punto, nombre="customdata"):
    """Lee el customdata (u otro campo) del punto en el que se hizo clic."""
    valor = punto.get(nombre)
    return valor[0] if isinstance(valor, (list, tuple)) else valor


def mostrar_detalle(titulo, filas, clave):
    """Muestra los movimientos elegidos con un clic, clasificados por categoría."""
    st.markdown(f"**{titulo}**")
    if filas.empty:
        st.caption("No hay movimientos para lo que elegiste.")
        return
    m1, m2, m3 = st.columns(3)
    m1.metric("Movimientos", len(filas))
    m2.metric("Total", formato_moneda(float(filas["monto"].sum())))
    m3.metric("Más alto", formato_moneda(float(filas["monto"].max())))

    orden = st.segmented_control("Ordenar por", ["Monto", "Fecha", "Categoría"], default="Monto",
                                 key=f"orden_{clave}")
    campo = {"Monto": "monto", "Fecha": "fecha", "Categoría": "categoria"}.get(orden, "monto")
    filas = filas.sort_values(campo, ascending=(campo == "categoria"))

    izq, der = st.columns([1, 2], gap="medium")
    with izq:
        por_cat = (filas.groupby(["categoria", "tipo"])["monto"]
                        .agg(cantidad="count", total="sum")
                        .reset_index().sort_values("total", ascending=False))
        st.dataframe(por_cat, hide_index=True, width="stretch", column_config={
            "categoria": st.column_config.TextColumn("Categoría"),
            "tipo": st.column_config.TextColumn("Tipo"),
            "cantidad": st.column_config.NumberColumn("Cant."),
            "total": st.column_config.NumberColumn("Total", format="dollar"),
        })
    with der:
        tabla = filas.copy()
        tabla["fecha"] = pd.to_datetime(tabla["fecha"]).map(es.fecha_corta)
        st.dataframe(tabla, hide_index=True, width="stretch", height=min(400, 35 * (len(tabla) + 1) + 3),
                     column_config={
                         "fecha": st.column_config.TextColumn("Fecha"),
                         "descripcion": st.column_config.TextColumn("Descripción"),
                         "categoria": st.column_config.TextColumn("Categoría"),
                         "tipo": st.column_config.TextColumn("Tipo"),
                         "modo": st.column_config.TextColumn("Modo"),
                         "monto": st.column_config.NumberColumn("Monto", format="dollar"),
                     })


def fila_elegida(clave, total_filas):
    """Índice de la fila elegida en una tabla con selección, o None."""
    estado = st.session_state.get(clave)
    try:
        filas = estado["selection"]["rows"]
    except (TypeError, KeyError):
        return None
    if filas and filas[0] < total_filas:   # al cambiar de mes la tabla puede tener menos filas
        return filas[0]
    return None


PISTA_CLIC ="Haz clic en una barra para ver sus movimientos. Doble clic en la gráfica para quitar la selección."

gestor = ui.obtener_gestor()
u = gestor.usuario

cab, sel = st.columns([3, 1], vertical_alignment="bottom")
with cab:
    es.encabezado("Dashboard", "Cómo se mueve tu dinero mes a mes y en qué se va.", eyebrow="Análisis")
with sel:
    mes = ui.selector_mes(gestor, "mes_dashboard", "Mes")
if mes is None:
    st.warning("No hay datos para mostrar.")
    st.stop()

# Indicadores del mes
anterior = ui.mes_anterior(gestor, mes)
def delta(actual, previo):
    return None if previo is None else formato_moneda(actual - previo)

ing, gas, bal = u.total_ingresos(mes), u.total_gastos(mes), u.saldo(mes)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ingresos", formato_moneda(ing), delta(ing, anterior and u.total_ingresos(anterior)))
c2.metric("Gastos", formato_moneda(gas), delta(gas, anterior and u.total_gastos(anterior)), delta_color="inverse")
c3.metric("Balance", formato_moneda(bal), delta(bal, anterior and u.saldo(anterior)))
c4.metric("Tasa de ahorro", f"{(bal / ing * 100) if ing else 0:.1f}%")
if anterior:
    st.caption(f"Comparado con {ui.nombre_mes(anterior)}")

df = gestor.dataframe()

# Evolución mensual
es.seccion("Evolución mensual")
resumen = ui.llamar("Integrante 4", "El resumen mensual", analisis.resumen_mensual, df)
if resumen is not None:
    r = resumen.copy()
    r.columns = [str(c).lower() for c in r.columns]
    col_ahorro = next((c for c in ("ahorro_%", "ahorro_pct") if c in r.columns), None)
    if {"mes", "ingresos", "gastos"} <= set(r.columns):
        r["etiqueta"] = r["mes"].astype(str).map(ui.nombre_mes)
        with st.container(border=True):
            t_flujo, t_ahorro, t_tabla = st.tabs(["Flujo de caja", "Tasa de ahorro", "Tabla"])
            with t_flujo:
                fig = go.Figure()
                fig.add_bar(x=r["etiqueta"], y=r["ingresos"], name="Ingresos", marker_color=es.POSITIVO,
                            marker_cornerradius=4, customdata=r["mes"],
                            hovertemplate="%{x}<br>Ingresos: $%{y:,.2f}<extra></extra>")
                fig.add_bar(x=r["etiqueta"], y=r["gastos"], name="Gastos", marker_color=es.NEGATIVO,
                            marker_cornerradius=4, customdata=r["mes"],
                            hovertemplate="%{x}<br>Gastos: $%{y:,.2f}<extra></extra>")
                if "balance" in r.columns:
                    fig.add_scatter(x=r["etiqueta"], y=r["balance"], name="Balance", mode="lines+markers",
                                    line=dict(color=es.MARINO, width=2.5), marker=dict(size=6),
                                    customdata=r["mes"],
                                    hovertemplate="%{x}<br>Balance: $%{y:,.2f}<extra></extra>")
                fig.update_layout(barmode="group", yaxis_tickprefix="$", yaxis_tickformat=",.0f", bargap=0.25)
                es.etiquetas_espaciadas(fig, r["etiqueta"])
                punto = es.punto_elegido(es.mostrar_grafica(fig, alto=380, clave="clic_flujo"))
                st.caption(PISTA_CLIC)
                if punto:
                    mes_clic = dato_del_punto(punto)
                    # curva 0 = barras de ingresos, 1 = barras de gastos, 2 = línea de balance (ambos)
                    tipo_clic = {0: TIPO_INGRESO, 1: TIPO_GASTO}.get(punto.get("curve_number"))
                    nombre_tipo = tipo_clic or "Movimientos"
                    mostrar_detalle(f"{nombre_tipo} de {ui.nombre_mes(mes_clic)}",
                                    analisis.movimientos(df, mes=mes_clic, tipo=tipo_clic), "flujo")
            with t_ahorro:
                if col_ahorro:
                    colores = [es.POSITIVO if v >= 0 else es.NEGATIVO for v in r[col_ahorro]]
                    fig2 = go.Figure(go.Bar(x=r["etiqueta"], y=r[col_ahorro], marker_color=colores,
                                            marker_cornerradius=4, customdata=r["mes"],
                                            hovertemplate="%{x}<br>Ahorro: %{y:.1f}%<extra></extra>"))
                    fig2.add_hline(y=0, line_color="#98A2B3", line_width=1)
                    fig2.update_layout(yaxis_ticksuffix="%")
                    es.etiquetas_espaciadas(fig2, r["etiqueta"])
                    punto = es.punto_elegido(es.mostrar_grafica(fig2, alto=380, clave="clic_ahorro"))
                    st.caption(PISTA_CLIC)
                    if punto:
                        mes_clic = dato_del_punto(punto)
                        mostrar_detalle(f"Movimientos de {ui.nombre_mes(mes_clic)}",
                                        analisis.movimientos(df, mes=mes_clic), "ahorro")
            with t_tabla:
                st.dataframe(resumen, hide_index=True, width="stretch", column_config={
                    "ingresos": st.column_config.NumberColumn("Ingresos", format="dollar"),
                    "gastos": st.column_config.NumberColumn("Gastos", format="dollar"),
                    "balance": st.column_config.NumberColumn("Balance", format="dollar"),
                    col_ahorro: st.column_config.NumberColumn("% ahorro", format="%.1f%%"),
                })
    else:
        st.warning("El resumen no tiene las columnas acordadas (mes, ingresos, gastos, balance, ahorro_%).")
        st.dataframe(resumen, hide_index=True)

# Categorías y gastos hormiga
elegida = punto_hormiga = None
col_izq, col_der = st.columns([3, 2], gap="large")
with col_izq:
    es.seccion("Gastos por categoría", ui.nombre_mes(mes))
    cat = ui.llamar("Integrante 4", "El gasto por categoría", analisis.gasto_por_categoria, df, mes)
    if cat is not None:
        c = cat.copy()
        c.columns = [str(x).lower() for x in c.columns]
        with st.container(border=True):
            if {"categoria", "total"} <= set(c.columns) and len(c):
                # La fila elegida en la tabla se lee antes de dibujar la dona para resaltarla
                elegida = fila_elegida("clic_tabla_cat", len(c))
                if elegida is not None:
                    categoria_cat = c.iloc[elegida]["categoria"]
                g1, g2 = st.columns([2, 3])
                with g1:
                    colores_cat = [es.CATEGORICOS[i % len(es.CATEGORICOS)] if elegida in (None, i) else "#E4E7EC"
                                   for i in range(len(c))]
                    fig3 = go.Figure(go.Pie(labels=c["categoria"], values=c["total"], hole=0.68, sort=False,
                                            marker=dict(colors=colores_cat, line=dict(color="#FFFFFF", width=2)),
                                            pull=[0.06 if i == elegida else 0 for i in range(len(c))],
                                            textinfo="none",
                                            hovertemplate="%{label}<br>$%{value:,.2f} · %{percent}<extra></extra>"))
                    if elegida is None:
                        centro, debajo = formato_moneda(c["total"].sum()), "gastado"
                    else:
                        centro, debajo = formato_moneda(c.iloc[elegida]["total"]), categoria_cat
                    fig3.update_layout(showlegend=False, annotations=[dict(
                        text=f"<b>{centro}</b><br><span style='font-size:12px;color:{es.GRIS}'>{debajo}</span>",
                        showarrow=False, font=dict(size=20, family=es.FUENTE_TITULOS))])
                    es.mostrar_grafica(fig3, alto=280)
                with g2:
                    columnas = [x for x in ["categoria", "total", "porcentaje"] if x in c.columns]
                    st.dataframe(c[columnas], hide_index=True, width="stretch", height=min(280, 35 * (len(c) + 1) + 3),
                                 key="clic_tabla_cat", on_select="rerun", selection_mode="single-row",
                                 column_config={
                        "categoria": st.column_config.TextColumn("Categoría"),
                        "total": st.column_config.NumberColumn("Total", format="dollar"),
                        "porcentaje": st.column_config.ProgressColumn("% del mes", format="%.0f%%",
                                                                      min_value=0, max_value=100),
                    })
                st.caption("Haz clic en una fila de la tabla para ver los movimientos de esa categoría.")
            else:
                st.caption("No hay gastos en este mes.")

with col_der:
    es.seccion("Gastos hormiga", "< $5 y repetidos")
    hormiga = ui.llamar("Integrante 4", "Los gastos hormiga", analisis.gastos_hormiga, df)
    if hormiga is not None:
        with es.tarjeta("hormiga"):
            if isinstance(hormiga, pd.DataFrame) and {"mes", "cantidad", "total"} <= set(hormiga.columns):
                fila = hormiga[hormiga["mes"] == mes]
                m1, m2 = st.columns(2)
                m1.metric(f"En {ui.nombre_mes(mes)}", formato_moneda(float(fila["total"].sum())))
                m2.metric("Compras", int(fila["cantidad"].sum()))
                ultimos = hormiga.tail(12)
                # Sin clic, el mes elegido arriba va en naranja. Con clic, Plotly pinta
                # en naranja la barra clicada (selected) y en gris las demás (unselected).
                fig4 = go.Figure(go.Bar(
                    x=ultimos["mes"].map(ui.nombre_mes), y=ultimos["total"], marker_cornerradius=3,
                    marker_color=[es.AMBAR if m == mes else "#D0D5DD" for m in ultimos["mes"]],
                    selected=dict(marker=dict(color=es.AMBAR, opacity=1)),
                    unselected=dict(marker=dict(color="#D0D5DD", opacity=1)),
                    customdata=ultimos["mes"],
                    hovertemplate="%{x}<br>$%{y:,.2f}<extra></extra>"))
                fig4.update_layout(yaxis_tickprefix="$", yaxis_nticks=3, margin=dict(b=4))
                es.etiquetas_espaciadas(fig4, ultimos["mes"].map(ui.nombre_mes), maximo=4)
                punto_hormiga = es.punto_elegido(es.mostrar_grafica(fig4, alto=200, clave="clic_hormiga"))
                promedio = float(hormiga["total"].mean()) if len(hormiga) else 0
                # "\$" para que Streamlit no tome el texto entre dos $ como fórmula
                st.caption(f"Promedio: {formato_moneda(promedio)} al mes · "
                           f"{formato_moneda(promedio * 12)} al año · clic en una barra para ver el detalle"
                           .replace("$", "\\$"))
            elif isinstance(hormiga, dict):
                for clave, valor in hormiga.items():
                    st.metric(str(clave).replace("_", " ").capitalize(), str(valor))
            else:
                st.dataframe(hormiga, width="stretch")

if elegida is not None:
    with st.container(border=True):
        mostrar_detalle(f"{categoria_cat} en {ui.nombre_mes(mes)}",
                        analisis.movimientos(df, mes=mes, categoria=categoria_cat, tipo=TIPO_GASTO),
                        "categoria")

if punto_hormiga:
    mes_hormiga = dato_del_punto(punto_hormiga)
    with st.container(border=True):
        mostrar_detalle(f"Gastos hormiga de {ui.nombre_mes(mes_hormiga)}",
                        analisis.movimientos(df, mes=mes_hormiga, solo_hormiga=True), "hormiga")

# Atípicos
cab_at, tog = st.columns([3, 1], vertical_alignment="bottom")
with cab_at:
    es.seccion("Gastos atípicos", "Mayores a la media + 2 desviaciones de su categoría")
atipicos = ui.llamar("Integrante 4", "La detección de atípicos", analisis.detectar_atipicos, df)
if atipicos is not None:
    with tog:
        solo_mes = st.toggle(f"Solo {ui.nombre_mes(mes)}", value=False)
    if solo_mes and "fecha" in atipicos.columns:
        atipicos = atipicos[pd.to_datetime(atipicos["fecha"]).dt.strftime("%Y-%m") == mes]
    if len(atipicos) == 0:
        st.success("No se encontraron gastos atípicos.", icon=":material/verified:")
    else:
        atipicos = atipicos.copy()
        if "fecha" in atipicos.columns:
            atipicos["fecha"] = pd.to_datetime(atipicos["fecha"]).map(es.fecha_corta)
        st.dataframe(atipicos, hide_index=True, width="stretch", column_config={
            "fecha": st.column_config.TextColumn("Fecha"),
            "categoria": st.column_config.TextColumn("Categoría"),
            "monto": st.column_config.NumberColumn("Monto", format="dollar"),
            "limite": st.column_config.NumberColumn("Límite normal", format="dollar"),
            "descripcion": st.column_config.TextColumn("Descripción"),
        })

# Estadísticas
estadisticas = ui.funcion_del_equipo("analisis", "estadisticas")
if ui.esta_implementado(estadisticas):
    with st.expander("Estadística descriptiva de todos los gastos", icon=":material/functions:"):
        e = ui.llamar("Integrante 4", "Las estadísticas", estadisticas, df)
        if e:
            cols = st.columns(len(e))
            for col, (clave, valor) in zip(cols, e.items()):
                col.metric(clave.capitalize(), valor if clave == "cantidad" else formato_moneda(valor))
