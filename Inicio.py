"""
Inicio.py - Punto de arranque de la interfaz web de FinanzApp.
Ejecutar desde la carpeta del proyecto:   streamlit run Inicio.py

Este archivo define el menú lateral (con secciones e iconos), aplica el diseño
y dibuja la barra lateral una sola vez. El contenido de cada página está en pages/.
main.py sigue siendo el menú de consola
"""
import streamlit as st

from src.config import ARCHIVO_TRANSACCIONES
import utils.ui_utils as ui
from utils.estilos import aplicar_estilos

st.set_page_config(page_title="FinanzApp", page_icon=":material/account_balance_wallet:",
                   layout="wide", initial_sidebar_state="expanded")
aplicar_estilos()

if not ARCHIVO_TRANSACCIONES.exists():
    st.error("No se encontró `data/processed/transacciones.csv`. "
             "Ejecuta primero `python scripts/preparar_datos.py`.")
    st.stop()

paginas = {
    "General": [
        st.Page("pages/0_Resumen.py", title="Resumen", icon=":material/home:", default=True),
        st.Page("pages/2_Dashboard.py", title="Dashboard", icon=":material/monitoring:", url_path="dashboard"),
    ],
    "Movimientos": [
        st.Page("pages/1_Registrar.py", title="Registrar", icon=":material/add_card:", url_path="registrar"),
        st.Page("pages/3_Ordenar.py", title="Ordenar", icon=":material/sort:", url_path="ordenar"),
    ],
    "Planificación": [
        st.Page("pages/4_Planificar.py", title="Planificar", icon=":material/savings:", url_path="planificar"),
        st.Page("pages/5_Asesor_IA.py", title="Asesor IA", icon=":material/auto_awesome:", url_path="asesor"),
    ],
}

navegacion = st.navigation(paginas)
ui.barra_lateral()
navegacion.run()
