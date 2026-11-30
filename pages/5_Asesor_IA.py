"""Asesor IA - consejos con inteligencia artificial"""
import streamlit as st

from src import analisis
from src.modelos import formato_moneda
import utils.ui_utils as ui
from utils import estilos as es

gestor = ui.obtener_gestor()

cab, sel = st.columns([3, 1], vertical_alignment="bottom")
with cab:
    es.encabezado("Asesor financiero", "Recibe consejos personalizados sobre tu mes. "
                  "La IA solo ve un resumen (totales y categorías), nunca tus movimientos uno por uno.",
                  eyebrow="Inteligencia artificial")
with sel:
    mes = ui.selector_mes(gestor, "mes_ia", "Mes a analizar")
if mes is None:
    st.stop()

resumen = ui.llamar("Integrante 4", "El resumen para la IA", analisis.resumen_para_ia, gestor.dataframe(), mes)
if resumen is not None:
    izq, der = st.columns([2, 1], gap="large")
    with der, st.container(border=True):
        st.markdown("**Lo que se envía a la IA**")
        ahorro = resumen.get("ahorro_%", resumen.get("ahorro_pct"))
        pares = [("Ingresos", formato_moneda(resumen.get("ingresos", 0))),
                 ("Gastos", formato_moneda(resumen.get("gastos", 0)))]
        if ahorro is not None:
            pares.append(("Tasa de ahorro", f"{ahorro:.1f}%"))
        for cat, total in list(resumen.get("top_categorias", {}).items())[:3]:
            pares.append((cat, formato_moneda(total)))
        es.lista_datos(pares)
        with st.expander("Ver datos completos", icon=":material/data_object:"):
            st.json(resumen)

    with izq:
        pedir_consejo = ui.funcion_del_equipo("asesor_ia", "pedir_consejo")
        if not ui.esta_implementado(pedir_consejo):
            ui.aviso_pendiente("Integrante 3", "La conexión con la IA")
        elif st.button(f"Analizar {ui.nombre_mes(mes)}", type="primary", icon=":material/auto_awesome:"):
            with st.spinner("Consultando a la IA..."):
                consejo = ui.llamar("Integrante 3", "El consejo de la IA", pedir_consejo, resumen)
            if consejo:
                st.session_state[f"consejo_{mes}"] = consejo

        if f"consejo_{mes}" in st.session_state:
            with st.chat_message("assistant", avatar=":material/auto_awesome:"):
                st.markdown(st.session_state[f"consejo_{mes}"])

es.seccion("Sugerir categoría", "Escribe un gasto y la IA propone su categoría")
with st.container(border=True):
    texto = st.text_input("Describe un gasto", placeholder="Ej: almuerzo con amigos",
                          label_visibility="collapsed")
    if texto:
        categorizar = ui.funcion_del_equipo("asesor_ia", "categorizar")
        if ui.esta_implementado(categorizar):
            sugerida = ui.llamar("Integrante 3", "La categorización", categorizar, texto)
            if sugerida:
                st.success(f"Categoría sugerida: **{sugerida}**", icon=":material/sell:")
        else:
            ui.aviso_pendiente("Integrante 3", "La categorización automática")
