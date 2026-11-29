"""
graficas.py - Gráficas con matplotlib.
Responsable: Integrante 4

Entrada : DataFrame de transacciones y la tabla de tiempos del Integrante 2.
Proceso : usa las tablas de analisis.py y dibuja cada gráfica.
Salida  : archivos PNG en outputs/graficas/. Cada función devuelve la ruta del PNG.
"""
import matplotlib
matplotlib.use("Agg")            # guarda los PNG sin abrir ventanas
import matplotlib.pyplot as plt
import pandas as pd

from src.config import GRAFICAS_DIR, REPORTES_DIR
from src import analisis

COLOR_INGRESOS = "#2a9d8f"
COLOR_GASTOS = "#e76f51"
COLOR_POSITIVO = "#2a9d8f"
COLOR_NEGATIVO = "#d62828"

# Tabla de tiempos que entrega el Integrante 2 (columnas: n, burbuja, merge, quick)
ARCHIVO_TIEMPOS = REPORTES_DIR / "tiempos_algoritmos.csv"

# Valores de ejemplo para probar la gráfica mientras no exista la tabla real
TIEMPOS_EJEMPLO = pd.DataFrame({
    "n":       [100,    1000,   5000,  10000],
    "burbuja": [0.002,  0.19,   4.6,   18.5],
    "merge":   [0.0004, 0.005,  0.028, 0.06],
    "quick":   [0.0003, 0.004,  0.020, 0.04],
})


def _guardar(fig, nombre):
    GRAFICAS_DIR.mkdir(parents=True, exist_ok=True)
    ruta = GRAFICAS_DIR / nombre
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)
    return ruta


def grafica_categorias(df, mes=None, max_porciones=6):
    """Pastel con el gasto por categoría. Las categorías pequeñas se juntan en "Otros"."""
    tabla = analisis.gasto_por_categoria(df, mes)
    if len(tabla) > max_porciones:
        principales = tabla.head(max_porciones - 1)
        otros = pd.DataFrame({"categoria": ["Otros"],
                              "total": [tabla["total"].iloc[max_porciones - 1:].sum()]})
        tabla = pd.concat([principales, otros], ignore_index=True)

    fig, ax = plt.subplots(figsize=(7, 6))
    ax.pie(tabla["total"], labels=tabla["categoria"], autopct="%1.1f%%",
           startangle=90, counterclock=False, wedgeprops={"edgecolor": "white"})
    ax.set_title(f"Gastos por categoría ({mes or 'todos los meses'})", pad=25)
    ax.axis("equal")
    return _guardar(fig, "gastos_por_categoria.png")


def grafica_ingresos_vs_gastos(df):
    """Línea con los ingresos y los gastos de cada mes."""
    tabla = analisis.resumen_mensual(df)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(tabla["mes"], tabla["ingresos"], marker="o", color=COLOR_INGRESOS, label="Ingresos")
    ax.plot(tabla["mes"], tabla["gastos"], marker="o", color=COLOR_GASTOS, label="Gastos")
    ax.set_title("Ingresos vs gastos por mes")
    ax.set_xlabel("Mes")
    ax.set_ylabel("USD")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    ax.tick_params(axis="x", rotation=45)
    return _guardar(fig, "ingresos_vs_gastos.png")


def grafica_ahorro_mensual(df):
    """Barras con el % de ahorro de cada mes: verde si se ahorró, rojo si se gastó de más."""
    tabla = analisis.resumen_mensual(df)
    colores = [COLOR_POSITIVO if v >= 0 else COLOR_NEGATIVO for v in tabla["ahorro_%"]]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(tabla["mes"], tabla["ahorro_%"], color=colores)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("% de ahorro mensual")
    ax.set_xlabel("Mes")
    ax.set_ylabel("% de los ingresos")
    ax.grid(axis="y", alpha=0.3)
    ax.tick_params(axis="x", rotation=45)
    return _guardar(fig, "ahorro_mensual.png")


def cargar_tiempos(ruta=ARCHIVO_TIEMPOS):
    """Lee la tabla de tiempos del Integrante 2. Si todavía no existe, usa la de ejemplo."""
    if ruta.exists():
        return pd.read_csv(ruta)
    print(f"  [aviso] No existe {ruta.name}; se usan tiempos de ejemplo.")
    return TIEMPOS_EJEMPLO


def grafica_tiempos(tabla=None):
    """Barras agrupadas con el tiempo de cada algoritmo para cada tamaño n.

    El eje Y es logarítmico: burbuja tarda miles de veces más que merge/quick
    y en escala normal las otras barras no se verían.
    """
    tabla = cargar_tiempos() if tabla is None else tabla
    algoritmos = [c for c in tabla.columns if c != "n"]
    posiciones = range(len(tabla))
    ancho = 0.8 / len(algoritmos)

    fig, ax = plt.subplots(figsize=(10, 5))
    for i, algoritmo in enumerate(algoritmos):
        x = [p + i * ancho for p in posiciones]
        ax.bar(x, tabla[algoritmo], width=ancho, label=algoritmo)
    ax.set_xticks([p + ancho * (len(algoritmos) - 1) / 2 for p in posiciones])
    ax.set_xticklabels([f"{n:,}" for n in tabla["n"]])
    ax.set_yscale("log")
    ax.set_title("Tiempo de ordenamiento por algoritmo")
    ax.set_xlabel("Cantidad de transacciones (n)")
    ax.set_ylabel("Segundos (escala logarítmica)")
    ax.grid(axis="y", alpha=0.3, which="both")
    ax.legend()
    return _guardar(fig, "tiempos_algoritmos.png")


def generar_todas(df, mes=None):
    """Genera las 4 gráficas y devuelve la lista de rutas.

    Sin `mes`, el pastel usa todo el periodo (mejor para el PPT y el README).
    """
    return [
        grafica_categorias(df, mes),
        grafica_ingresos_vs_gastos(df),
        grafica_ahorro_mensual(df),
        grafica_tiempos(),
    ]
