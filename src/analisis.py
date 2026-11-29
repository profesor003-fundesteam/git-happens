"""
analisis.py - Resúmenes y estadísticas con pandas.
Responsable: Integrante 4

Entrada : DataFrame de transacciones (gestor.dataframe() / datos.a_dataframe()).
          Columnas: fecha, modo, categoria, monto, tipo, descripcion, origen.
          El monto siempre es positivo; la columna "tipo" dice si es ingreso o gasto.
Proceso : agrupar por mes y por categoría, buscar atípicos y gastos hormiga.
Salida  : tablas (DataFrame) para la opción 5 del menú y diccionarios
          (estadisticas y resumen_para_ia) para el menú y la IA.
"""
import pandas as pd

from src.config import TIPO_GASTO, TIPO_INGRESO

LIMITE_HORMIGA = 5.0     # un gasto "hormiga" cuesta menos de $5
MIN_VECES_HORMIGA = 3    # y se repite al menos 3 veces en el mes (misma categoría)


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


def gastos_hormiga(df, limite=LIMITE_HORMIGA, min_veces=MIN_VECES_HORMIGA):
    """Gastos pequeños (< limite) que se repiten en el mes, y cuánto suman.

    Devuelve una fila por mes: cantidad de gastos hormiga y su total.
    "Frecuente" = la categoría tiene al menos `min_veces` gastos pequeños ese mes.
    """
    pequenos = _gastos(df)
    pequenos = pequenos[pequenos["monto"] < limite]
    veces = pequenos.groupby(["mes", "categoria"])["monto"].transform("count")
    frecuentes = pequenos[veces >= min_veces]
    tabla = (frecuentes.groupby("mes")["monto"]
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
