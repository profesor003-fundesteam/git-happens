"""
asesor_ia.py - Consejos financieros y categorización usando Gemini.
Responsable: Integrante 3
"""

import os
from dotenv import load_dotenv
from google import genai

from src.config import CATEGORIAS_GASTO

# Cargamos las variables del archivo .env al iniciar el módulo
load_dotenv()
MODELOS_RESPALDO = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.7-flash",
    "gemini-4-hydrogen",
]

def _llamar_gemini(prompt):
    """Intenta obtener respuesta probando los modelos en orden si alguno está saturado."""
    cliente = _obtener_cliente()
    if cliente is None:
        return None

    for modelo in MODELOS_RESPALDO:
        if not modelo:
            continue
        try:
            respuesta = cliente.models.generate_content(
                model=modelo,
                contents=prompt,
            )
            if respuesta and respuesta.text:
                return respuesta.text.strip()
        except Exception:
            continue
    return None

def _obtener_cliente():
    """Creamos el cliente de Gemini si existe una API key configurada"""
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    if not GEMINI_API_KEY:
        return None
    return genai.Client(api_key=GEMINI_API_KEY)

def armar_prompt(resumen):
    """Construimos el mensaje para la IA usando solo el resumen"""
    mes = resumen.get("mes", "el mes actual")
    ingresos = resumen.get("ingresos", 0.0)
    gastos = resumen.get("gastos", 0.0)
    porcentaje_ahorro = resumen.get("ahorro_%", 0.0)
    top_categorias = resumen.get("top_categorias", {})
    gastos_hormiga = resumen.get("gastos_hormiga", 0.0)
    cantidad_atipicos = resumen.get("atipicos", 0)

    # Convertimos el diccionario de categorias a texto legible
    texto_categorias = ", ".join(
        f"{cat}: ${monto:.2f}" for cat, monto in top_categorias.items()
    ) or "Sin gastos registrados"

    prompt = (
        f"Eres un asesor financiero amigable para un estudiante universitario. "
        f"Analiza este resumen del mes {mes} y da 3 consejos breves, concretos y prácticos en español:\n"
        f"- Ingresos totales: ${ingresos:.2f}\n"
        f"- Gastos totales: ${gastos:.2f}\n"
        f"- Porcentaje de ahorro: {porcentaje_ahorro:.1f}%\n"
        f"- Principales categorías de gasto: {texto_categorias}\n"
        f"- Gastos hormiga del mes: ${gastos_hormiga:.2f}\n"
        f"- Gastos atípicos detectados: {cantidad_atipicos}\n\n"
        f"Responde con viñetas claras, tono cercano y sin usar jerga complicada."
    )
    return prompt

def _consejo_respaldo(resumen):
    """Plan B: generamos un consejo básico basado en reglas si la API de IA falla."""
    ingresos = resumen.get("ingresos", 0.0)
    gastos = resumen.get("gastos", 0.0)
    ahorro = resumen.get("ahorro_%", 0.0)
    hormiga = resumen.get("gastos_hormiga", 0.0)
    top_categorias = resumen.get("top_categorias", {})

    consejos = ["*(Modo respaldo: no se pudo conectar con la IA en este momento)*\n"]

    if gastos > ingresos:
        consejos.append(
            f"- **Alerta de presupuesto:** Gastaste más de lo que ingresaste (${gastos:.2f} vs ${ingresos:.2f}). "
            f"Prioriza reducir gastos no esenciales el próximo mes."
        )
    elif ahorro < 15:
        consejos.append(
            f"- **Ahorro bajo ({ahorro:.1f}%):** Intenta apartar al menos un 15% o 20% de tus ingresos apenas los recibas."
        )
    else:
        consejos.append(
            f"- **Buen ritmo de ahorro ({ahorro:.1f}%):** Mantén este hábito y asigna parte del sobrante a tus metas."
        )

    if top_categorias:
        mayor_categoria = next(iter(top_categorias))
        mayor_monto = top_categorias[mayor_categoria]
        consejos.append(
            f"- **Categoría principal:** Tu mayor gasto fue en **{mayor_categoria}** (${mayor_monto:.2f}). "
            f"Revisa si puedes fijar un tope semanal ahí."
        )

    if hormiga > 0:
        consejos.append(
            f"- **Ojo con los gastos hormiga:** Sumaste ${hormiga:.2f} en compras pequeñas repetidas. "
            f"Reducirlas a la mitad te ayudaría a ahorrar sin sentirlo."
        )

    return "\n".join(consejos)

def pedir_consejo(resumen):
    """Envía el resumen a Gemini y devuelve el consejo en texto. Usa Plan B si falla."""
    prompt = armar_prompt(resumen)
    respuesta = _llamar_gemini(prompt)
    return respuesta if respuesta else _consejo_respaldo(resumen)

def _categorizar_respaldo(descripcion):
    """Plan B: busca coincidencias simples por palabras clave si falla la API."""
    texto = descripcion.lower()
    categorias_disponibles = list(CATEGORIAS_GASTO)

    palabras_clave = {
        "comida": ["almuerzo", "cena", "desayuno", "café", "cafe", "pizza", "hamburguesa", "super", "restaurante"],
        "transporte": ["uber", "taxi", "bus", "metro", "gasolina", "pasaje"],
        "hogar": ["alquiler", "luz", "agua", "internet", "renta"],
        "salud": ["farmacia", "médico", "medico", "pastillas", "consulta"],
        "educación": ["libro", "curso", "universidad", "matricula", "copias"],
        "entretenimiento": ["cine", "netflix", "spotify", "juego", "concierto", "salida"],
    }

    for categoria in categorias_disponibles:
        claves = palabras_clave.get(categoria.lower(), [])
        if any(palabra in texto for palabra in claves):
            return categoria

    return categorias_disponibles[-1] if categorias_disponibles else "Otros"


def categorizar(descripcion):
    """Sugiere una categoría válida de CATEGORIAS_GASTO a partir de una descripción."""
    if not descripcion or not descripcion.strip():
        return list(CATEGORIAS_GASTO)[-1] if CATEGORIAS_GASTO else "Otros"

    lista_categorias = list(CATEGORIAS_GASTO)
    prompt = (
        f"Clasifica el siguiente gasto en UNA SOLA categoría de esta lista exacta: "
        f"{', '.join(lista_categorias)}.\n"
        f"Gasto: '{descripcion.strip()}'\n"
        f"Responde únicamente con el nombre exacto de la categoría, sin puntos ni explicaciones."
    )

    sugerida = _llamar_gemini(prompt)
    if sugerida:
        for categoria in lista_categorias:
            if categoria.lower() == sugerida.lower():
                return categoria

    return _categorizar_respaldo(descripcion)