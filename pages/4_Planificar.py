"""Planificar - mochila y ahorro voraz"""
import pandas as pd
import streamlit as st

from src import ordenamiento, datos
from src.config import ARCHIVO_DESEOS, ARCHIVO_METAS
from src.modelos import Deseo, MetaAhorro, formato_moneda
import utils.ui_utils as ui
from utils import estilos as es

gestor = ui.obtener_gestor()
u = gestor.usuario

cab, sel = st.columns([3, 1], vertical_alignment="bottom")
with cab:
    es.encabezado("Planificar", "Decide qué comprar y cómo repartir tu ahorro sin pasarte del presupuesto.",
                  eyebrow="Planificación")
with sel:
    mes = ui.selector_mes(gestor, "mes_plan", "Saldo de referencia")
sugerido = float(max(u.saldo(mes), 0)) if mes else 0.0

tab_comprar, tab_ahorro = st.tabs([":material/shopping_cart: ¿Qué puedo comprar?",
                                   ":material/savings: Plan de ahorro"])

# Mochila
with tab_comprar:
    izq, der = st.columns([3, 2], gap="large")
    with izq:
        st.caption("Elige la mejor combinación de compras maximizando la prioridad "
                   "(problema de la mochila · programación dinámica). Puedes editar la tabla.")
        deseos_df = pd.DataFrame([{"nombre": d.nombre, "precio": d.precio, "prioridad": d.prioridad}
                                  for d in datos.cargar_deseos()], columns=["nombre", "precio", "prioridad"])
        editado = st.data_editor(
            deseos_df, num_rows="dynamic", width="stretch", key="editor_deseos",
            column_config={
                "nombre": st.column_config.TextColumn("Artículo", required=True),
                "precio": st.column_config.NumberColumn("Precio", min_value=0.01, format="dollar", required=True),
                "prioridad": st.column_config.NumberColumn("Prioridad (1–10)", min_value=1, max_value=10,
                                                           step=1, required=True),
            })
        if st.button("Guardar lista", icon=":material/save:"):
            editado.dropna().to_csv(ARCHIVO_DESEOS, index=False)
            ui.avisar_despues("Lista de deseos guardada")
            st.rerun()

    with der, es.tarjeta("compra"):
        presupuesto = st.number_input("Presupuesto disponible", min_value=0.0, value=round(sugerido, 2),
                                      step=5.0, format="%.2f",
                                      help="Por defecto, el balance del mes de referencia.")
        deseos = [Deseo(r.nombre, r.precio, r.prioridad) for r in editado.dropna().itertuples()]
        if st.button("Calcular mejor compra", type="primary", disabled=not deseos, width="stretch",
                     icon=":material/calculate:"):
            res = ui.llamar("Integrante 3", "La recomendación de compra", ordenamiento.mochila, deseos, presupuesto)
            if res is not None:
                elegidos, prioridad, sobrante = res
                if not elegidos:
                    st.warning("Con ese presupuesto no alcanza para ningún artículo.")
                else:
                    st.success(f"Con {formato_moneda(presupuesto)} te conviene comprar:")
                    st.dataframe([{"Artículo": d.nombre, "Precio": d.precio, "Prioridad": d.prioridad}
                                  for d in elegidos], hide_index=True, width="stretch",
                                 column_config={"Precio": st.column_config.NumberColumn(format="dollar")})
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Gasto", formato_moneda(presupuesto - sobrante))
                    m2.metric("Te sobra", formato_moneda(sobrante))
                    m3.metric("Prioridad", prioridad)

# Ahorro voraz
with tab_ahorro:
    izq, der = st.columns([3, 2], gap="large")
    with izq:
        st.caption("Reparte tu dinero llenando primero la meta más importante (algoritmo voraz).")
        metas_df = pd.DataFrame([{"meta": m.nombre, "monto_objetivo": m.monto_objetivo, "prioridad": m.prioridad}
                                 for m in datos.cargar_metas()], columns=["meta", "monto_objetivo", "prioridad"])
        metas_ed = st.data_editor(
            metas_df, num_rows="dynamic", width="stretch", key="editor_metas",
            column_config={
                "meta": st.column_config.TextColumn("Meta", required=True),
                "monto_objetivo": st.column_config.NumberColumn("Objetivo", min_value=1.0, format="dollar",
                                                                required=True),
                "prioridad": st.column_config.NumberColumn("Prioridad (1–10)", min_value=1, max_value=10,
                                                           step=1, required=True),
            })
        if st.button("Guardar metas", icon=":material/save:"):
            metas_ed.dropna().to_csv(ARCHIVO_METAS, index=False)
            ui.avisar_despues("Metas guardadas")
            st.rerun()

    with der, es.tarjeta("ahorro"):
        dinero = st.number_input("Dinero para ahorrar", min_value=0.0, value=round(sugerido, 2),
                                 step=5.0, format="%.2f")
        metas = [MetaAhorro(r.meta, r.monto_objetivo, r.prioridad) for r in metas_ed.dropna().itertuples()]
        if st.button("Calcular plan de ahorro", type="primary", disabled=not metas, width="stretch",
                     icon=":material/calculate:"):
            plan = ui.llamar("Integrante 3", "El plan de ahorro", ordenamiento.plan_ahorro_voraz, dinero, metas)
            if plan is not None:
                objetivos = {m.nombre: m.monto_objetivo for m in metas}
                for nombre, asignado in plan.items():
                    objetivo = objetivos.get(nombre, 0) or 1
                    avance = min(asignado / objetivo, 1.0)
                    st.markdown(f"**{nombre}**  \n"
                                f":gray[{formato_moneda(asignado)} de {formato_moneda(objetivo)} · {avance:.0%}]")
                    st.progress(avance)
