"""
analisis.py - Análisis con pandas y gráficas con matplotlib.
Responsable: Integrante 4

Entrada : DataFrame de transacciones (gestor.dataframe() / datos.a_dataframe()).
          Columnas: fecha, modo, categoria, monto, tipo, descripcion, origen.
          El monto siempre es positivo; la columna "tipo" dice si es ingreso o gasto.
          Tabla de tiempos de los algoritmos (ordenamiento.comparar, Integrante 2).
Proceso : agrupar por mes y por categoría, buscar atípicos y gastos hormiga,
          y dibujar las gráficas.
Salida  : tablas (DataFrame) para el menú y el dashboard, diccionarios
          (estadisticas y resumen_para_ia) y PNG en outputs/graficas/.
"""
import matplotlib
matplotlib.use("Agg")            # guarda los PNG sin abrir ventanas
import matplotlib.pyplot as plt
import pandas as pd

from src.config import TIPO_GASTO, TIPO_INGRESO, GRAFICAS_DIR, REPORTES_DIR

LIMITE_HORMIGA = 5.0     # un gasto "hormiga" cuesta menos de $5
MIN_VECES_HORMIGA = 3    # y se repite al menos 3 veces en el mes (misma categoría)


# ================================================================
#  ANÁLISIS
# ================================================================

# Ayudantes
def _con_mes(df):
    """Copia del DataFrame con una columna 'mes' en formato 'AAAA-MM'."""
    df = df.copy()
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["mes"] = df["fecha"].dt.strftime("%Y-%m")
    return df


def _gastos(df, mes=None):
    """Solo las filas de gastos (opcionalmente de un mes)."""
    df = _con_mes(df)
    gastos = df[df["tipo"] == TIPO_GASTO]
    if mes is not None:
        gastos = gastos[gastos["mes"] == mes]
    return gastos


def ultimo_mes(df):
    """El mes más reciente que aparece en los datos, o None si está vacío."""
    if df.empty:
        return None
    return _con_mes(df)["mes"].max()


# Resúmenes
def resumen_mensual(df):
    """Ingresos, gastos, balance y % de ahorro de cada mes (ordenado del más antiguo al más nuevo).

    % de ahorro = balance / ingresos * 100. Si en el mes no hubo ingresos queda en 0.
    """
    df = _con_mes(df)
    tabla = (df.pivot_table(index="mes", columns="tipo", values="monto",
                            aggfunc="sum", fill_value=0)
               .reindex(columns=[TIPO_INGRESO, TIPO_GASTO], fill_value=0)
               .rename(columns={TIPO_INGRESO: "ingresos", TIPO_GASTO: "gastos"})
               .reset_index())
    tabla.columns.name = None
    tabla["balance"] = tabla["ingresos"] - tabla["gastos"]
    tabla["ahorro_%"] = (tabla["balance"] / tabla["ingresos"].where(tabla["ingresos"] > 0) * 100).fillna(0)
    return tabla.sort_values("mes").round(2).reset_index(drop=True)


def gasto_por_categoria(df, mes=None):
    """Total, promedio, cantidad y % del total por categoría de gasto (de mayor a menor)."""
    gastos = _gastos(df, mes)
    tabla = (gastos.groupby("categoria")["monto"]
                   .agg(total="sum", promedio="mean", cantidad="count")
                   .reset_index())
    total_general = tabla["total"].sum()
    tabla["porcentaje"] = tabla["total"] / total_general * 100 if total_general else 0.0
    return tabla.sort_values("total", ascending=False).round(2).reset_index(drop=True)


def detectar_atipicos(df):
    """Gastos que superan la media + 2 desviaciones estándar de SU categoría.

    Se compara cada gasto con los de su propia categoría porque $300 es normal
    en "Hogar" (alquiler) pero muy raro en "Comida".
    """
    gastos = _gastos(df)
    por_categoria = gastos.groupby("categoria")["monto"]
    media = por_categoria.transform("mean")
    desviacion = por_categoria.transform("std").fillna(0)   # std es NaN si la categoría tiene 1 gasto
    limite = media + 2 * desviacion
    atipicos = gastos[gastos["monto"] > limite].copy()
    atipicos["limite"] = limite[atipicos.index].round(2)
    columnas = ["fecha", "categoria", "monto", "limite", "descripcion"]
    return atipicos[columnas].sort_values("monto", ascending=False).reset_index(drop=True)


def _filas_hormiga(df, limite=LIMITE_HORMIGA, min_veces=MIN_VECES_HORMIGA):
    """Cada gasto hormiga por separado (con su columna 'mes')."""
    pequenos = _gastos(df)
    pequenos = pequenos[pequenos["monto"] < limite]
    veces = pequenos.groupby(["mes", "categoria"])["monto"].transform("count")
    return pequenos[veces >= min_veces]


def gastos_hormiga(df, limite=LIMITE_HORMIGA, min_veces=MIN_VECES_HORMIGA):
    """Gastos pequeños (< limite) que se repiten en el mes, y cuánto suman.

    Devuelve una fila por mes: cantidad de gastos hormiga y su total.
    "Frecuente" = la categoría tiene al menos `min_veces` gastos pequeños ese mes.
    """
    tabla = (_filas_hormiga(df, limite, min_veces)
             .groupby("mes")["monto"]
             .agg(cantidad="count", total="sum")
             .reset_index())
    return tabla.round(2)


def estadisticas(df):
    """Media, mediana, máximo, mínimo y desviación de los gastos, usando describe()."""
    descripcion = _gastos(df)["monto"].describe()
    return {
        "cantidad": int(descripcion["count"]),
        "media": round(float(descripcion["mean"]), 2),
        "mediana": round(float(descripcion["50%"]), 2),
        "maximo": round(float(descripcion["max"]), 2),
        "minimo": round(float(descripcion["min"]), 2),
        "desviacion": round(float(descripcion["std"]), 2),
    }


# Detalle (lo usa el dashboard cuando se hace clic en una gráfica)
def movimientos(df, mes=None, categoria=None, tipo=None, solo_hormiga=False):
    """Las transacciones que cumplen los filtros, de mayor a menor monto.

    Ej: movimientos(df, mes="2018-08", categoria="Comida", tipo="Gastos")
    """
    filas = _filas_hormiga(df) if solo_hormiga else _con_mes(df)
    if mes is not None:
        filas = filas[filas["mes"] == mes]
    if categoria is not None:
        filas = filas[filas["categoria"] == categoria]
    if tipo is not None:
        filas = filas[filas["tipo"] == tipo]
    columnas = ["fecha", "descripcion", "categoria", "tipo", "modo", "monto"]
    return filas[columnas].sort_values("monto", ascending=False).reset_index(drop=True)


# Diccionario para el Integrante 3
def resumen_para_ia(df, mes=None, top=3):
    """Diccionario corto con los datos de un mes. Nunca incluye transacciones sueltas.

    Ejemplo:
    {"mes": "2018-08", "ingresos": 525.0, "gastos": 818.48, "ahorro_%": -55.9,
     "top_categorias": {"Hogar": 210.3, "Comida": 180.5}, "gastos_hormiga": 42.6, "atipicos": 2}
    """
    mes = mes or ultimo_mes(df)
    resumen = resumen_mensual(df)
    fila = resumen[resumen["mes"] == mes]
    if fila.empty:
        ingresos = gastos = ahorro = 0.0
    else:
        fila = fila.iloc[0]
        ingresos, gastos, ahorro = fila["ingresos"], fila["gastos"], fila["ahorro_%"]

    categorias = gasto_por_categoria(df, mes).head(top)
    hormiga = gastos_hormiga(df)
    hormiga_mes = hormiga.loc[hormiga["mes"] == mes, "total"].sum()
    atipicos = detectar_atipicos(df)
    atipicos_mes = (pd.to_datetime(atipicos["fecha"]).dt.strftime("%Y-%m") == mes).sum()

    return {
        "mes": mes,
        "ingresos": round(float(ingresos), 2),
        "gastos": round(float(gastos), 2),
        "ahorro_%": round(float(ahorro), 1),
        "top_categorias": {c: round(float(t), 2) for c, t in zip(categorias["categoria"], categorias["total"])},
        "gastos_hormiga": round(float(hormiga_mes), 2),
        "atipicos": int(atipicos_mes),
    }


# ================================================================
#  GRÁFICAS (PNG para el PPT y el README)
# ================================================================
COLOR_INGRESOS = "#2a9d8f"
COLOR_GASTOS = "#e76f51"
COLOR_POSITIVO = "#2a9d8f"
COLOR_NEGATIVO = "#d62828"

# Tabla de tiempos de ordenamiento.comparar() guardada (columnas: n, burbuja, merge, quick)
ARCHIVO_TIEMPOS = REPORTES_DIR / "tiempos_algoritmos.csv"


def _guardar(fig, nombre):
    GRAFICAS_DIR.mkdir(parents=True, exist_ok=True)
    ruta = GRAFICAS_DIR / nombre
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)
    return ruta


def grafica_categorias(df, mes=None, max_porciones=6):
    """Pastel con el gasto por categoría. Las categorías pequeñas se juntan en "Otros"."""
    tabla = gasto_por_categoria(df, mes)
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
    tabla = resumen_mensual(df)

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
    tabla = resumen_mensual(df)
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
    """Tabla de tiempos del Integrante 2.

    Si ya se midió antes, la lee del CSV. Si no, la mide con ordenamiento.comparar()
    (tarda unos segundos por burbuja) y la guarda para la próxima vez.
    """
    if ruta.exists():
        return pd.read_csv(ruta)
    from src import datos, ordenamiento
    tabla = ordenamiento.comparar(datos.cargar_transacciones())
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(ruta, index=False)
    return tabla


def grafica_tiempos(tabla=None):
    """Barras agrupadas con el tiempo de cada algoritmo para cada tamaño n.

    El eje Y es logarítmico: burbuja tarda mucho más que merge/quick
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
