"""Registrar - ingresos, gastos, deshacer y pagos programados"""
import streamlit as st

from src.config import TIPO_GASTO, TIPO_INGRESO, MODOS, CATEGORIAS_GASTO, CATEGORIAS_INGRESO
from src.modelos import Transaccion, PagoProgramado, formato_moneda
from src import datos
import utils.ui_utils as ui
from utils import estilos as es

gestor = ui.obtener_gestor()

es.encabezado("Movimientos", "Registra ingresos y gastos, revisa tu historial y programa pagos recurrentes.",
              eyebrow="Registrar")

tab_nuevo, tab_historial, tab_pagos = st.tabs([":material/add: Nuevo movimiento",
                                               ":material/receipt_long: Historial",
                                               ":material/event_repeat: Pagos programados"])

# Nuevo movimiento
with tab_nuevo:
    izq, der = st.columns([2, 1], gap="large")
    with izq, st.container(border=True):
        # El tipo va fuera del formulario para que las categorías cambien al instante
        tipo = st.segmented_control("Tipo de movimiento", [TIPO_GASTO, TIPO_INGRESO], default=TIPO_GASTO,
                                    format_func=lambda t: "Gasto" if t == TIPO_GASTO else "Ingreso",
                                    key="tipo_mov") or TIPO_GASTO
        categorias = CATEGORIAS_GASTO if tipo == TIPO_GASTO else CATEGORIAS_INGRESO

        with st.form("form_movimiento", clear_on_submit=True, border=False):
            monto = st.number_input("Monto", min_value=0.0, step=0.5, format="%.2f",
                                    help="En dólares (USD)")
            c1, c2 = st.columns(2)
            categoria = c1.selectbox("Categoría", categorias)
            modo = c2.selectbox("Forma de pago", MODOS, index=2 if tipo == TIPO_INGRESO else 0)
            c3, c4 = st.columns([1, 2])
            fecha = c3.date_input("Fecha", format="DD/MM/YYYY")
            descripcion = c4.text_input("Descripción", placeholder="Ej: almuerzo en la universidad")
            guardar = st.form_submit_button("Guardar movimiento", type="primary", icon=":material/check:",
                                            width="stretch")

        if guardar:
            try:
                t = Transaccion(datos.validar_fecha(fecha.isoformat()), datos.validar_modo(modo),
                                datos.validar_categoria(categoria, tipo), datos.validar_monto(monto),
                                datos.validar_tipo(tipo), descripcion.strip(), origen="Usuario")
                gestor.registrar(t)
                ui.avisar_despues(f"Guardado: {t.categoria} por {formato_moneda(t.monto)}")
                st.rerun()
            except datos.ErrorValidacion as e:
                st.error(str(e), icon=":material/error:")

    with der:
        with st.container(border=True):
            st.markdown("**¿Te equivocaste?**")
            st.caption("Las acciones de esta sesión se guardan en una **Pila**: "
                       "la última que entra es la primera que sale.")
            es.lista_datos([("Acciones para deshacer", len(gestor.historial))])
            if st.button("Deshacer último", icon=":material/undo:", width="stretch",
                         disabled=gestor.historial.esta_vacia()):
                ui.avisar_despues(gestor.deshacer())
                st.rerun()
        with st.container(border=True):
            st.markdown("**Recién agregados**")
            nuevos = [t for t in gestor.transacciones if t.origen == "Usuario"]
            if nuevos:
                es.lista_movimientos(sorted(nuevos, key=lambda t: t.fecha, reverse=True)[:4], formato_moneda)
            else:
                st.caption("Todavía no has registrado movimientos.")

# Historial
with tab_historial:
    with st.container(border=True):
        f1, f2, f3 = st.columns(3)
        filtro_tipo = f1.multiselect("Tipo", [TIPO_INGRESO, TIPO_GASTO], default=[TIPO_INGRESO, TIPO_GASTO])
        todas = sorted({t.categoria for t in gestor.transacciones})
        filtro_cat = f2.multiselect("Categoría", todas, placeholder="Todas")
        mes = f3.selectbox("Mes", ["Todos"] + gestor.usuario.meses_disponibles()[::-1],
                           format_func=lambda m: m if m == "Todos" else ui.nombre_mes(m))

    lista = [t for t in gestor.transacciones
             if t.tipo in filtro_tipo
             and (not filtro_cat or t.categoria in filtro_cat)
             and (mes == "Todos" or t.fecha.strftime("%Y-%m") == mes)]
    lista = sorted(lista, key=lambda t: t.fecha, reverse=True)   # orden simple por fecha

    m1, m2, m3 = st.columns(3)
    m1.metric("Movimientos", len(lista))
    m2.metric("Entradas", formato_moneda(sum(t.monto for t in lista if t.es_ingreso)))
    m3.metric("Salidas", formato_moneda(sum(t.monto for t in lista if t.es_gasto)))
    st.dataframe(ui.tabla_transacciones(lista), hide_index=True, width="stretch",
                 column_config=ui.CONFIG_TABLA, height=460)

# Pagos programados (Cola)
with tab_pagos:
    pendientes = gestor.pagos.a_lista()
    izq, der = st.columns([2, 1], gap="large")
    with izq:
        es.seccion("Próximos pagos", "Cola ordenada por fecha: el primero que vence se procesa primero")
        if pendientes:
            st.dataframe([{"Fecha": es.fecha_corta(p.fecha), "Descripción": p.descripcion,
                           "Categoría": p.categoria, "Modo": p.modo, "Monto": p.monto} for p in pendientes],
                         hide_index=True, width="stretch",
                         column_config={"Monto": st.column_config.NumberColumn(format="dollar")})
            st.metric("Total comprometido", formato_moneda(sum(p.monto for p in pendientes)))
        else:
            st.info("No hay pagos pendientes.", icon=":material/event_available:")
        if st.button("Procesar pagos vencidos", icon=":material/play_arrow:", disabled=not pendientes,
                     help="Convierte en gastos todos los pagos cuya fecha ya pasó."):
            procesados = gestor.procesar_pagos()
            ui.avisar_despues(f"Se registraron {len(procesados)} pago(s) como gastos.")
            st.rerun()

    with der, st.container(border=True):
        st.markdown("**Programar un pago**")
        with st.form("form_pago", clear_on_submit=True, border=False):
            p_desc = st.text_input("Descripción", placeholder="Ej: Streaming")
            p_cat = st.selectbox("Categoría", CATEGORIAS_GASTO, index=CATEGORIAS_GASTO.index("Subscripciones"))
            p_monto = st.number_input("Monto", min_value=0.0, step=0.5, format="%.2f", key="p_monto")
            p_fecha = st.date_input("Fecha del pago", key="p_fecha", format="DD/MM/YYYY")
            if st.form_submit_button("Programar", type="primary", width="stretch"):
                try:
                    gestor.programar_pago(PagoProgramado(datos.validar_fecha(p_fecha.isoformat()), p_cat,
                                                         datos.validar_monto(p_monto), p_desc or p_cat))
                    ui.avisar_despues("Pago programado")
                    st.rerun()
                except datos.ErrorValidacion as e:
                    st.error(str(e), icon=":material/error:")
