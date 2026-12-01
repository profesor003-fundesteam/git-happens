"""Algoritmos del proyecto.
- Ordenamiento, búsqueda y comparación de tiempos - Integrante 2.
  Las funciones reciben una lista de objetos Transaccion. 
  No modifican la lista original.
- Optimización: mochila (PD) y ahorro voraz - Integrante 3.
"""
from datetime import date, datetime
from time import perf_counter
from decimal import Decimal
from random import Random
import pandas as pd
from collections.abc import Mapping

def _campo(transaccion, nombre):
    # Obtiene campo del objeto
    if isinstance(transaccion, Mapping):
        return transaccion[nombre]
    return getattr(transaccion, nombre)

def _fecha(valor):
    # Normaliza fecha
    if isinstance(valor, datetime):
        return valor
    
    if isinstance(valor, date):
        return datetime.combine(valor, datetime.min.time())
    return datetime.fromisoformat(str(valor))

def _clave(clave):
    #Convierte un nombre de campo en clave de ordenamiento
    if callable(clave):
        return clave
    if clave == "monto":
        return lambda t: Decimal(str(_campo(t, "monto")))
    if clave == "fecha":
        return lambda t: _fecha(_campo(t, "fecha"))
    if clave == "categoria":
        return lambda t: str(_campo(t, "categoria"))
    raise ValueError("La clave debe ser monto, fecha, categoria o una función.")

def _antes(a, b, desc):
    # Determina el sentido del ordenamiento
    return a > b if desc else a < b


def burbuja(lista, clave, desc=False):
    # Ordenamiento mediante intercambios adyacentes
    datos = list(lista)
    obtener_clave = _clave(clave)
    n = len(datos)

    for i in range(n - 1):
        intercambio = False

        for j in range(n - 1 - i):
            if _antes(
                obtener_clave(datos[j + 1]),
                obtener_clave(datos[j]),
                desc
            ):
                datos[j], datos[j + 1] = datos[j + 1], datos[j]
                intercambio = True
        # Finaliza si la lista ya está ordenada.
        if not intercambio:
            break
    return datos

def merge_sort(lista, clave, desc=False):
    # Ordenamiento por división y combinación
    obtener_clave = _clave(clave)

    def mezclar(izquierda, derecha):
        resultado = []
        i = j = 0

        while i < len(izquierda) and j < len(derecha):
            if _antes(
                obtener_clave(derecha[j]),
                obtener_clave(izquierda[i]),
                desc
            ):
                resultado.append(derecha[j])
                j += 1
            else:
                resultado.append(izquierda[i])
                i += 1

        resultado.extend(izquierda[i:])
        resultado.extend(derecha[j:])
        return resultado

    def ordenar(datos):
        if len(datos) <= 1:
            return datos
        mitad = len(datos) // 2
        izquierda = ordenar(datos[:mitad])
        derecha = ordenar(datos[mitad:])
        return mezclar(izquierda, derecha)
    return ordenar(list(lista))

def quick_sort(lista, clave, desc=False):
    """Quick Sort: particiona por un pivote en tres grupos.
    Los elementos iguales al pivote conservan su orden original.
    Se usa una pila explícita para evitar el límite de recursión.
    """
    obtener_clave = _clave(clave)
    resultado = []
    pendientes = [(list(lista), False)]

    while pendientes:
        datos, resueltos = pendientes.pop()

        if resueltos or len(datos) <= 1:
            resultado.extend(datos)
            continue

        pivote = obtener_clave(datos[len(datos) // 2])
        anteriores, iguales, posteriores = [], [], []

        for transaccion in datos:
            valor = obtener_clave(transaccion)
            if _antes(valor, pivote, desc):
                anteriores.append(transaccion)
            elif _antes(pivote, valor, desc):
                posteriores.append(transaccion)
            else:
                iguales.append(transaccion)

        # La pila es LIFO
        pendientes.append((posteriores, False))
        pendientes.append((iguales, True))
        pendientes.append((anteriores, False))

    return resultado

def _es_gasto(transaccion):
    # Distingue gastos de ingresos mediante el campo tipo
    return str(_campo(transaccion, "tipo")).strip().casefold() == "gastos"

def busqueda_binaria(lista_ordenada, monto):
    """Devuelve un gasto con el monto indicado, o None si no existe.

    La lista debe estar previamente ordenada por monto ascendente.
    Si existen ingresos con ese monto, se revisan los empates hasta
    encontrar un gasto. Si hay varios gastos, devuelve el primero.
    """
    objetivo = Decimal(str(monto))
    obtener_monto = _clave("monto")
    izquierda = 0
    derecha = len(lista_ordenada)

    # Busca el primer índice con monto mayor o igual al objetivo.
    while izquierda < derecha:
        medio = (izquierda + derecha) // 2
        if obtener_monto(lista_ordenada[medio]) < objetivo:
            izquierda = medio + 1
        else:
            derecha = medio

    # Revisa solamente los registros con el monto buscado.
    while izquierda < len(lista_ordenada):
        transaccion = lista_ordenada[izquierda]
        if obtener_monto(transaccion) != objetivo:
            break
        if _es_gasto(transaccion):
            return transaccion
        izquierda += 1
    return None

def top_gastos(lista, n=10):
    # Devuelve hasta n gastos, del monto mayor al menor
    if not isinstance(n, int) or n < 0:
        raise ValueError("n debe ser un entero no negativo.")

    gastos = [t for t in lista if _es_gasto(t)]
    return merge_sort(gastos, "monto", desc=True)[:n]

def gastos_del_mes(lista, mes):
    """Devuelve los gastos de un mes, ordenados por fecha ascendente.
    mes debe ser una cadena con formato YYYY-MM (ejemplo: '2026-11').
    Se incluyen únicamente gastos del año y mes especificados.
    """
    if not isinstance(mes, str) or len(mes) != 7:
        raise ValueError("El mes debe tener el formato YYYY-MM.")

    try:
        periodo = datetime.strptime(mes, "%Y-%m")
    except ValueError as error:
        raise ValueError("El mes debe ser válido y tener formato YYYY-MM.") from error

    gastos = []
    for transaccion in lista:
        if _es_gasto(transaccion):
            fecha = _fecha(_campo(transaccion, "fecha"))
            if (fecha.year, fecha.month) == (periodo.year, periodo.month):
                gastos.append(transaccion)

    return merge_sort(gastos, "fecha")

# Comparación de rendimientos
def comparar(lista):
    """
    Compara los tiempos de ejecución con diferentes volúmenes
    de transacciones.
    Retorna un DataFrame con los tiempos en segundos.
    """
    if isinstance(lista, pd.DataFrame):
        lista = lista.to_dict("records")

    if len(lista) == 0:
        raise ValueError("La lista de transacciones está vacía.")

    total = len(lista)
    tamanos = [
        total // 4,
        total // 2,
        (total * 3) // 4,
        total
    ]

    algoritmos = {
        "burbuja": burbuja,
        "merge": merge_sort,
        "quick": quick_sort
    }
    resultados = []
    generador = Random(42)

    for n in tamanos:
        # Preparación de las transacciones
        datos = generador.sample(lista, n)
        # Resultado esperado para validar los algoritmos
        esperado = sorted(datos, key=_clave("monto"))
        fila = {"n": n}

        for nombre, algoritmo in algoritmos.items():
            # Medición del tiempo de ejecución
            inicio = perf_counter()
            ordenado = algoritmo(datos, "monto")
            fin = perf_counter()
            tiempo = fin - inicio

            # Validación del resultado
            assert ordenado == esperado, (
                f"Error en {nombre} con {n} registros"
            )
            fila[nombre] = tiempo

        resultados.append(fila)
    return pd.DataFrame(resultados)


# ================================================================
#  OPTIMIZACIÓN: mochila (PD) y ahorro voraz - Integrante 3
# ================================================================

def mochila(deseos, presupuesto):
    # Si no hay deseos o no hay dinero, devolvemos vacío de inmediato
    if not deseos or presupuesto <= 0:
        return [], 0, round(max(0.0, float(presupuesto)), 2)

    # Convertimos dólares a centavos enteros para poder usarlos como índices en la tabla
    presupuesto_centavos = int(round(presupuesto * 100))
    precios_centavos = [int(round(deseo.precio * 100)) for deseo in deseos]
    cantidad_deseos = len(deseos)

    # Creamos la tabla llena de ceros:
    # - Filas: representan los deseos (desde 0 hasta cantidad_deseos)
    # - Columnas: representan el dinero disponible en centavos (desde 0 hasta presupuesto_centavos)
    tabla_prioridades = [
        [0] * (presupuesto_centavos + 1)
        for _ in range(cantidad_deseos + 1)
    ]

    # Llenamos la tabla evaluando cada deseo con cada posible monto de dinero
    for num_deseo in range(1, cantidad_deseos + 1):
        precio_actual = precios_centavos[num_deseo - 1]
        prioridad_actual = deseos[num_deseo - 1].prioridad

        for centavos in range(presupuesto_centavos + 1):
            # Si el artículo cuesta más que el dinero disponible en esta columna, no se puede comprar
            if precio_actual > centavos:
                tabla_prioridades[num_deseo][centavos] = tabla_prioridades[num_deseo - 1][centavos]
            else:
                # Comparamos qué nos da más prioridad: no comprarlo vs comprarlo
                prioridad_sin_comprar = tabla_prioridades[num_deseo - 1][centavos]
                prioridad_comprando = (
                    tabla_prioridades[num_deseo - 1][centavos - precio_actual]
                    + prioridad_actual
                )
                tabla_prioridades[num_deseo][centavos] = max(
                    prioridad_sin_comprar, prioridad_comprando
                )

    # Reconstruimos qué deseos se eligieron recorriendo la tabla hacia atrás
    deseos_elegidos = []
    num_deseo = cantidad_deseos
    centavos_restantes = presupuesto_centavos

    while num_deseo > 0:
        # Si el valor cambió respecto a la fila de arriba, significa que sí compramos este deseo
        if tabla_prioridades[num_deseo][centavos_restantes] != tabla_prioridades[num_deseo - 1][centavos_restantes]:
            deseos_elegidos.append(deseos[num_deseo - 1])
            centavos_restantes -= precios_centavos[num_deseo - 1]
        num_deseo -= 1

    # Invertimos la lista para que queden en el mismo orden del archivo original
    deseos_elegidos.reverse()

    # Calculamos los resultados finales
    prioridad_total = tabla_prioridades[cantidad_deseos][presupuesto_centavos]
    total_gastado = sum(deseo.precio for deseo in deseos_elegidos)
    sobrante = round(presupuesto - total_gastado, 2)

    return deseos_elegidos, prioridad_total, sobrante

def plan_ahorro_voraz(sobrante, metas):
    # Si no hay metas registradas, devolvemos un diccionario vacío
    if not metas:
        return {}

    # Ordenamos las metas de mayor a menor prioridad para llenar primero las más importantes
    metas_ordenadas = sorted(metas, key=lambda meta: meta.prioridad, reverse=True)

    plan_asignacion = {}
    dinero_disponible = max(0.0, float(sobrante))

    # Recorremos cada meta y le asignamos lo que alcance del dinero disponible
    for meta in metas_ordenadas:
        # Si alcanza, cubrimos todo el monto objetivo; si no, le damos lo que quede (o 0)
        monto_asignado = min(dinero_disponible, meta.monto_objetivo)
        plan_asignacion[meta.nombre] = round(monto_asignado, 2)

        # Restamos lo que acabamos de asignar para las siguientes metas
        dinero_disponible = round(dinero_disponible - monto_asignado, 2)

    return plan_asignacion

