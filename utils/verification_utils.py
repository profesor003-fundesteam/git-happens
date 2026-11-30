"""verification_utils.py - Revisa que las librerías estén instaladas"""
import importlib.util

LIBRERIAS_REQUERIDAS = ["pandas", "numpy", "matplotlib", "openpyxl", "streamlit", "plotly", "google.genai", "dotenv"]


def verificar_instalacion(libreria):
    """True si la librería se puede importar."""
    try:
        return importlib.util.find_spec(libreria) is not None
    except ModuleNotFoundError:
        return False
