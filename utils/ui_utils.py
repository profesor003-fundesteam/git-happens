"""
ui_utils.py - Funciones de apoyo para la interfaz Streamlit

Aquí NO va lógica del negocio. Solo:
  - guardar el gestor en st.session_state (como 'datos_cargados' en el repo de referencia),
  - llamar a los módulos del equipo sin que la app se caiga si alguno no está listo,
  - convertir listas de Transaccion en tablas para mostrar.
"""
import importlib
import inspect
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from src.config import COLUMNAS, TIPOS
from src.gestor import GestorFinanzas
from src.modelos import formato_moneda
from utils.estilos import fecha_corta

CLAVE_GESTOR = "gestor"
CLAVE_FUENTE = "fuente_datos"

# Columnas del Excel original -> columnas del contrato
RENOMBRAR_EXCEL = {
    "Fecha": "fecha", "Mode": "modo", "Categoria": "categoria", "Monto (USD)": "monto",
    "Ingresos/Gastos": "tipo", "Descripcion": "descripcion", "Origen": "origen",
}


# Gestor en la sesión
def obtener_gestor():
    """Devuelve el gestor de la sesión. La primera vez carga los datos del proyecto."""
    if CLAVE_GESTOR not in st.session_state:
        st.session_state[CLAVE_GESTOR] = GestorFinanzas()
        st.session_state[CLAVE_FUENTE] = "Datos del proyecto (data/processed/transacciones.csv)"
    return st.session_state[CLAVE_GESTOR]


def cargar_archivo_subido(archivo):
    """
    Lee un CSV o Excel subido por el usuario y lo usa en esta sesión.
    Se guarda en una carpeta temporal: el CSV del proyecto NO se modifica.
    """
    if archivo.name.lower().endswith((".xlsx", ".xls")):
        df = pd.read_excel(archivo)
    else:
        df = pd.read_csv(archivo)
    df = df.rename(columns=RENOMBRAR_EXCEL)
    faltan = [c for c in COLUMNAS if c not in df.columns and c not in ("descripcion", "origen")]
    if faltan:
        raise ValueError(f"Al archivo le faltan columnas: {', '.join(faltan)}")
    df["descripcion"] = df.get("descripcion", "").fillna("") if "descripcion" in df else ""
    df["origen"] = df["origen"] if "origen" in df else "Subido"
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
    df = df.dropna(subset=["fecha", "monto"])
    df = df[(df["monto"] > 0) & (df["tipo"].isin(TIPOS))]
    if df.empty:
        raise ValueError("El archivo no tiene filas válidas")

    carpeta = Path(tempfile.mkdtemp(prefix="finanzapp_"))
    ruta = carpeta / "transacciones.csv"
    df[COLUMNAS].to_csv(ruta, index=False)
    st.session_state[CLAVE_GESTOR] = GestorFinanzas(ruta=ruta, ruta_pagos=carpeta / "pagos.csv")
    st.session_state[CLAVE_FUENTE] = f"Archivo subido: {archivo.name}"
    return len(df)


def reiniciar_datos():
    st.session_state.pop(CLAVE_GESTOR, None)


# Módulos del equipo
def funcion_del_equipo(modulo, nombre):
    """
    Busca src/<modulo>.py y devuelve su función <nombre>.
    Devuelve None si el archivo o la función todavía no existen en el repositorio.
    """
    try:
        return getattr(importlib.import_module(f"src.{modulo}"), nombre, None)
    except ModuleNotFoundError:
        return None


def esta_implementado(funcion):
    """
    True si la función existe y ya no es la plantilla.
    Revisa el código en vez de ejecutarlo, para no llamar a la API de IA por accidente.
    """
    if funcion is None:
        return False
    try:
        return "raise NotImplementedError" not in inspect.getsource(funcion)
    except (OSError, TypeError):
        return True


def aviso_pendiente(integrante, que):
    from utils.estilos import aviso_en_desarrollo
    aviso_en_desarrollo(integrante, que)


def llamar(integrante, que, funcion, *args, **kwargs):
    """Ejecuta una función del equipo. Si no existe, aún es plantilla o falla, muestra un aviso y devuelve None."""
    if funcion is None:
        aviso_pendiente(integrante, que)
        return None
    try:
        return funcion(*args, **kwargs)
    except NotImplementedError:
        aviso_pendiente(integrante, que)
    except Exception as e:   # un error en un módulo no debe tumbar toda la app
        st.error(f"Error en {que} ({integrante}): {e}")
    return None


def ordenar_transacciones(lista, campo, desc, algoritmo="quick_sort"):
    """
    Usa el módulo del Integrante 2. Mientras no esté listo, usa sorted() de Python.
    Devuelve (lista_ordenada, es_temporal).
    """
    funcion = funcion_del_equipo("ordenamiento", algoritmo)
    clave = lambda t: getattr(t, campo)
    if esta_implementado(funcion):
        return funcion(lista, clave=clave, desc=desc), False
    return sorted(lista, key=clave, reverse=desc), True


# Presentación
def tabla_transacciones(lista):
    """
    Convierte una lista de Transaccion en una tabla para st.dataframe:
    montos con signo, ingresos en verde y gastos en rojo.
    """
    filas = [{
        "Fecha": t.fecha,
        "Descripción": t.descripcion or "—",
        "Categoría": t.categoria,
        "Tipo": "Ingreso" if t.es_ingreso else "Gasto",
        "Modo": t.modo,
        "Monto": t.monto_con_signo,
    } for t in lista]
    df = pd.DataFrame(filas, columns=["Fecha", "Descripción", "Categoría", "Tipo", "Modo", "Monto"])
    return (df.style
              .format({"Fecha": lambda f: fecha_corta(f, hora=True),
                       "Monto": lambda v: f"+${v:,.2f}" if v >= 0 else f"−${abs(v):,.2f}"})
              .map(lambda v: f"color: {'#12A150' if v >= 0 else '#E5484D'}; font-weight: 600", subset=["Monto"]))


CONFIG_TABLA = {
    "Fecha": st.column_config.Column("Fecha", width="medium"),
    "Descripción": st.column_config.Column("Descripción", width="large"),
}


def avisar_despues(mensaje):
    """Guarda un mensaje para mostrarlo después de st.rerun()."""
    st.session_state["_mensaje"] = mensaje


def barra_lateral():
    """Marca, saldo y fuente de datos. La dibuja Inicio.py una sola vez para todas las páginas."""
    from utils.estilos import marca_lateral
    gestor = obtener_gestor()
    if "_mensaje" in st.session_state:
        st.toast(st.session_state.pop("_mensaje"), icon=":material/check_circle:")
    u = gestor.usuario
    marca_lateral()
    with st.sidebar:
        st.metric("Saldo disponible", formato_moneda(u.saldo()))
        st.html(f'<div class="fa-side-note">{len(u)} movimientos · {len(u.meses_disponibles())} meses<br>'
                f'{st.session_state.get(CLAVE_FUENTE, "")}</div>')
    return gestor


MESES_ES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def nombre_mes(mes):
    """'2018-09' -> 'Sep 2018'."""
    anio, m = mes.split("-")
    return f"{MESES_ES[int(m) - 1]} {anio}"


def selector_mes(gestor, clave, etiqueta="Mes"):
    meses = gestor.usuario.meses_disponibles()
    if not meses:
        return None
    return st.selectbox(etiqueta, meses[::-1], key=clave, format_func=nombre_mes)


def mes_anterior(gestor, mes):
    meses = gestor.usuario.meses_disponibles()
    i = meses.index(mes) if mes in meses else -1
    return meses[i - 1] if i > 0 else None
