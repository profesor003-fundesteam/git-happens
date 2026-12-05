# FinanzApp
Tu presupuesto inteligente · Proyecto final del Módulo de Python - Samsung Innovation Campus
Grupo **git happens**

## Planteamiento del problema

Muchos estudiantes y jóvenes no saben con exactitud en qué se va su dinero. Los gastos
pequeños del día a día (un café, un pasaje, un snack) parecen insignificantes, pero
sumados a lo largo del mes representan una parte importante del presupuesto. A esto se
suman pagos recurrentes que se olvidan (streaming, plan del celular) y gastos grandes
inesperados que dejan el mes en negativo.

Sin una herramienta que organice los movimientos y los convierta en información clara,
es difícil responder preguntas básicas como: *¿cuánto ahorré este mes?*, *¿en qué
categoría gasto más?* o *¿me alcanza para comprar lo que quiero?*

## Objetivo

### General
Desarrollar una aplicación en Python que registre, analice y visualice las finanzas
personales de un usuario, y que le ayude a tomar mejores decisiones de gasto y ahorro.

### Específicos
- Registrar ingresos y gastos con validación de datos, y poder deshacer movimientos (pila)
  y programar pagos recurrentes (cola).
- Ordenar y buscar transacciones con algoritmos propios (burbuja, merge sort, quick sort
  y búsqueda binaria), comparando su rendimiento.
- Recomendar qué comprar con un presupuesto limitado (mochila con programación dinámica)
  y cómo repartir el ahorro entre metas (algoritmo voraz).
- Analizar los datos con pandas: resumen mensual, gastos por categoría, gastos atípicos
  y gastos hormiga.
- Presentar todo en gráficas y en una interfaz web interactiva, con consejos generados
  por inteligencia artificial.

## Herramientas

| Herramienta | Uso en el proyecto |
|---|---|
| **Python 3.12+** | Lenguaje principal |
| **pandas / numpy** | Limpieza de datos, resúmenes y estadísticas |
| **matplotlib** | Gráficas en PNG para la presentación |
| **Streamlit + Plotly** | Interfaz web con dashboard interactivo |
| **openpyxl** | Lectura del Excel original de transacciones |
| **Google Gemini** (`google-genai`) | Asesor financiero con IA |
| **python-dotenv** | Manejo seguro de la clave de la API |
| **pytest** | Pruebas automáticas |
| **Git / GitHub** | Trabajo colaborativo y control de versiones |

## Estructura del proyecto

```
git-happens/
├── main.py              # Menú de consola
├── Inicio.py            # Interfaz web (Streamlit)
├── pages/               # Páginas de la interfaz: Resumen, Dashboard, Registrar, Ordenar, Planificar, Asesor IA
├── src/
│   ├── config.py, modelos.py, datos.py, estructuras.py, gestor.py, menu.py   # Integrante 1
│   ├── ordenamiento.py  # Ordenamiento y tiempos (Integrante 2) + mochila y ahorro voraz (Integrante 3)
│   ├── asesor_ia.py     # Conexión con Gemini (Integrante 3)
│   └── analisis.py      # Análisis con pandas y gráficas (Integrante 4)
├── scripts/preparar_datos.py   # Convierte el Excel a transacciones.csv
├── data/                # Datos originales y procesados
└── tests/               # Pruebas con pytest
```

## Cómo ejecutarlo

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Interfaz web
streamlit run Inicio.py

# Menú de consola
python main.py

# Pruebas
python -m pytest tests
```

Para usar el asesor de IA, crea un archivo `.env` en la carpeta del proyecto con
`GEMINI_API_KEY=tu_clave`. Sin la clave, la app funciona igual y da consejos de respaldo.

## Resultados

Se analizaron **916 movimientos** (803 gastos y 113 ingresos) entre **noviembre 2016 y
septiembre 2018**.

- **Ahorro mensual:** 15 de 23 meses terminaron con ahorro positivo. Los peores fueron
  noviembre 2017 (-168 %) y diciembre 2017 (-98 %), causados por dos gastos atípicos
  de $1,420 en suscripciones y $1,135 en medicinas.
- **Categorías:** Hogar (24 %) y Suscripciones (18 %) concentran la mayor parte del gasto.
- **Gastos pequeños que suman:** la mitad de los gastos cuesta $2.50 o menos, pero el
  promedio es $14.88, porque unos pocos gastos grandes lo elevan. Los gastos hormiga
  (menos de $5 y repetidos) suman entre $10 y $58 al mes.
- **Gastos atípicos:** se detectaron 38 gastos por encima de la media + 2 desviaciones
  de su categoría.
- **Algoritmos:** con 916 transacciones, burbuja tarda 1.17 s, merge sort 0.024 s y
  quick sort 0.009 s, unas 130 veces más rápido que burbuja. Esto confirma en la práctica
  la diferencia entre O(n²) y O(n log n).
- **Recomendaciones:** con $70 y la lista de deseos, la mochila recomienda Libro ($15) +
  Audífonos ($40), con prioridad total 17 y un sobrante de $15.

La aplicación ofrece un **dashboard interactivo** donde, al hacer clic en una barra o
categoría, se ven los movimientos de ese mes o categoría, que se pueden ordenar por monto,
fecha o categoría.

## Equipo

| Angel Hernandez (Líder) | Arquitectura, datos, menú e interfaz |
| Sherlyn Caballero | Ordenamiento y rendimiento |
| Jonathan Lasso | Optimización e IA |
| Alicia Jaén | Análisis y visualización |
