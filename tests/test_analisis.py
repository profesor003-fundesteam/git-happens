"""
Pruebas de analisis.py con un DataFrame pequeño hecho a mano.
Ejecutar desde la carpeta del proyecto:   python -m pytest tests/test_analisis.py
"""
import pandas as pd

from src import analisis


def datos_prueba():
    filas = [
        # fecha, categoria, monto, tipo
        ("2018-07-01", "Salario", 500.0, "Ingresos"),
        ("2018-07-02", "Hogar", 300.0, "Gastos"),
        ("2018-07-03", "Comida", 2.0, "Gastos"),
        ("2018-07-04", "Comida", 3.0, "Gastos"),
        ("2018-07-05", "Comida", 4.0, "Gastos"),
        ("2018-08-01", "Salario", 400.0, "Ingresos"),
        ("2018-08-02", "Hogar", 300.0, "Gastos"),
        ("2018-08-03", "Transporte", 200.0, "Gastos"),
    ]
    df = pd.DataFrame(filas, columns=["fecha", "categoria", "monto", "tipo"])
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["modo"] = "Efectivo"
    df["descripcion"] = ""
    df["origen"] = "Original"
    return df


def test_resumen_mensual():
    r = analisis.resumen_mensual(datos_prueba())
    assert list(r["mes"]) == ["2018-07", "2018-08"]
    julio = r.iloc[0]
    assert julio["ingresos"] == 500 and julio["gastos"] == 309
    assert julio["balance"] == 191
    agosto = r.iloc[1]
    assert agosto["balance"] == -100
    assert agosto["ahorro_%"] == -25.0


def test_gasto_por_categoria():
    tabla = analisis.gasto_por_categoria(datos_prueba(), "2018-08")
    assert list(tabla["categoria"]) == ["Hogar", "Transporte"]
    assert round(tabla["porcentaje"].sum()) == 100


def test_gastos_hormiga():
    tabla = analisis.gastos_hormiga(datos_prueba())
    assert list(tabla["mes"]) == ["2018-07"]
    assert tabla.iloc[0]["cantidad"] == 3
    assert tabla.iloc[0]["total"] == 9


def test_detectar_atipicos():
    df = datos_prueba()
    # 20 gastos normales de comida y uno muy alto
    normales = pd.DataFrame({"fecha": pd.to_datetime(["2018-08-10"] * 20), "categoria": "Comida",
                             "monto": 10.0, "tipo": "Gastos", "modo": "Efectivo",
                             "descripcion": "", "origen": "Original"})
    alto = normales.head(1).assign(monto=150.0)
    df = pd.concat([df, normales, alto], ignore_index=True)
    atipicos = analisis.detectar_atipicos(df)
    assert len(atipicos) == 1
    assert atipicos.iloc[0]["monto"] == 150


def test_movimientos():
    df = datos_prueba()
    gastos_julio = analisis.movimientos(df, mes="2018-07", tipo="Gastos")
    assert len(gastos_julio) == 4
    assert list(gastos_julio["monto"]) == [300, 4, 3, 2]          # de mayor a menor
    assert len(analisis.movimientos(df, mes="2018-08", categoria="Hogar")) == 1
    assert len(analisis.movimientos(df, mes="2018-07", solo_hormiga=True)) == 3


def test_resumen_para_ia():
    d = analisis.resumen_para_ia(datos_prueba(), "2018-08")
    assert d["mes"] == "2018-08"
    assert d["gastos"] == 500
    assert list(d["top_categorias"]) == ["Hogar", "Transporte"]
    assert set(d) == {"mes", "ingresos", "gastos", "ahorro_%", "top_categorias",
                      "gastos_hormiga", "atipicos"}
