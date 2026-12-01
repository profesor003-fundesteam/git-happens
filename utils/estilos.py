"""
estilos.py - Sistema de diseño de la interfaz (colores, CSS, componentes y gráficas)

Todas las páginas usan estas piezas para verse iguales. Si quieren cambiar
un color, cámbienlo aquí y en .streamlit/config.toml.
"""
from html import escape

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# Paleta
TINTA = "#101828"        # texto principal
GRIS = "#667085"         # texto secundario
BORDE = "#E4E7EC"
FONDO = "#F6F7F9"
MARINO = "#0B1B33"       # barra lateral / marca
ESMERALDA = "#0E7C66"    # color principal (acciones)
POSITIVO = "#12A150"     # ingresos, ahorro
NEGATIVO = "#E5484D"     # gastos, pérdidas
AZUL = "#3E7BFA"
AMBAR = "#F5A524"
CATEGORICOS = ["#0B1B33", "#0E7C66", "#3E7BFA", "#F5A524", "#E5484D", "#8B5CF6", "#14B8A6", "#94A3B8"]

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fecha_corta(f, hora=False):
    """datetime -> '20 sep 2018' (o '20 sep 2018 · 12:04')."""
    texto = f"{f.day:02d} {MESES[f.month - 1]} {f.year}"
    return f"{texto} · {f:%H:%M}" if hora else texto


FUENTE = "Inter, sans-serif"
FUENTE_TITULOS = "Manrope, Inter, sans-serif"


# CSS global
CSS = f"""
<style>
/* Contenido centrado con aire, como un panel financiero */
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1240px; }}
[data-testid="stHeader"] {{ background: transparent; }}

/* Cifras alineadas (todas las cifras ocupan el mismo ancho) */
[data-testid="stMetricValue"], .fa-num {{
    font-family: {FUENTE_TITULOS}; font-variant-numeric: tabular-nums; letter-spacing: -0.02em;
}}

/* Indicadores como tarjetas */
[data-testid="stMetric"] {{
    background: #FFFFFF; border: 1px solid {BORDE}; border-radius: 14px;
    padding: 18px 20px 16px; box-shadow: 0 1px 2px rgba(16,24,40,.04);
}}
[data-testid="stMetricLabel"] p {{
    font-size: .78rem; font-weight: 600; text-transform: uppercase;
    letter-spacing: .06em; color: {GRIS};
}}
[data-testid="stMetricValue"] {{ font-size: 1.75rem; color: {TINTA}; }}
/* Indicadores dentro de una tarjeta (es.tarjeta): sin doble borde */
[class*="st-key-tarjeta"] [data-testid="stMetric"] {{
    border: none; box-shadow: none; padding: 4px 0; background: transparent;
}}
[data-testid="stSidebar"] [data-testid="stMetric"] {{
    background: rgba(255,255,255,.04); border-color: #1E3558; box-shadow: none;
}}
[data-testid="stSidebar"] [data-testid="stMetricValue"] {{ color: #FFFFFF; }}
[data-testid="stSidebar"] [data-testid="stMetricLabel"] p {{ color: #9AA8C1; }}


/* Pestañas */
.stTabs [data-baseweb="tab-list"] {{ gap: 1.5rem; border-bottom: 1px solid {BORDE}; }}
.stTabs [data-baseweb="tab"] {{ padding: .6rem 0; font-weight: 600; color: {GRIS}; }}
.stTabs [aria-selected="true"] {{ color: {TINTA}; }}

/* Botones */
.stButton button, .stFormSubmitButton button, .stDownloadButton button {{ font-weight: 600; }}

/* Encabezado de página */
.fa-eyebrow {{ font-size: .78rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
              color: {ESMERALDA}; margin-bottom: .25rem; }}
.fa-title {{ font-family: {FUENTE_TITULOS}; font-weight: 800; font-size: 2.1rem; color: {TINTA};
            letter-spacing: -0.03em; line-height: 1.15; margin: 0; }}
.fa-sub {{ color: {GRIS}; font-size: 1rem; margin-top: .4rem; max-width: 760px; }}
.fa-header {{ margin-bottom: 1.4rem; }}

/* Títulos de sección */
.fa-section {{ display: flex; align-items: baseline; justify-content: space-between; margin: 1.6rem 0 .6rem; }}
.fa-section h3 {{ font-family: {FUENTE_TITULOS}; font-weight: 700; font-size: 1.15rem; margin: 0; color: {TINTA}; }}
.fa-section span {{ color: {GRIS}; font-size: .85rem; }}

/* Lista de movimientos */
.fa-list {{ display: flex; flex-direction: column; }}
.fa-row {{ display: flex; align-items: center; gap: .85rem; padding: .7rem .2rem; border-bottom: 1px solid #F0F2F5; }}
.fa-row:last-child {{ border-bottom: none; }}
.fa-ico {{ width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center;
          font-weight: 700; font-size: .95rem; flex-shrink: 0; }}
.fa-ico.in {{ background: #E7F6EE; color: {POSITIVO}; }}
.fa-ico.out {{ background: #FDECEC; color: {NEGATIVO}; }}
.fa-txt {{ flex: 1; min-width: 0; }}
.fa-txt b {{ display: block; font-weight: 600; color: {TINTA}; font-size: .93rem;
            white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.fa-txt small {{ color: {GRIS}; font-size: .8rem; }}
.fa-amt {{ font-family: {FUENTE_TITULOS}; font-weight: 700; font-variant-numeric: tabular-nums; font-size: .95rem; }}
.fa-amt.in {{ color: {POSITIVO}; }}
.fa-amt.out {{ color: {TINTA}; }}

/* Etiquetas de estado */
.fa-chip {{ display: inline-flex; align-items: center; gap: .35rem; padding: .22rem .6rem; border-radius: 999px;
           font-size: .78rem; font-weight: 600; }}
.fa-chip.ok {{ background: #E7F6EE; color: #0B7A3B; }}
.fa-chip.wip {{ background: #FEF4E4; color: #A15C07; }}
.fa-modules {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: .6rem; }}
.fa-module {{ background: #FFFFFF; border: 1px solid {BORDE}; border-radius: 12px; padding: .8rem 1rem; }}
.fa-module b {{ display: block; font-size: .9rem; color: {TINTA}; margin-bottom: .1rem; }}
.fa-module small {{ color: {GRIS}; display: block; margin-bottom: .45rem; }}

/* Lista etiqueta-valor */
.fa-kvs {{ display: flex; flex-direction: column; }}
.fa-kv {{ display: flex; justify-content: space-between; padding: .55rem 0; border-bottom: 1px solid #F0F2F5; }}
.fa-kv:last-child {{ border-bottom: none; }}
.fa-kv span {{ color: {GRIS}; font-size: .9rem; }}
.fa-kv b {{ color: {TINTA}; font-size: .98rem; }}

/* Logo del menú lateral */
[data-testid="stSidebarHeader"] img {{ height: 2.1rem; max-width: 100%; }}

/* Marca en la barra lateral */
.fa-brand {{ display: flex; align-items: center; gap: .6rem; padding: .2rem 0 1rem; }}
.fa-brand-name {{ font-family: {FUENTE_TITULOS}; font-weight: 800; font-size: 1.25rem; color: #FFFFFF; letter-spacing: -0.02em; }}
.fa-brand-tag {{ color: #9AA8C1; font-size: .75rem; margin-top: -2px; }}
.fa-side-note {{ color: #9AA8C1; font-size: .78rem; line-height: 1.4; }}

/* Tarjeta de aviso "en desarrollo" */
.fa-wip {{ border: 1px dashed #F2C27B; background: #FFFAF2; border-radius: 12px; padding: .9rem 1rem;
          color: #7A4A06; font-size: .9rem; }}
.fa-wip b {{ color: #A15C07; }}
</style>
"""

def aplicar_estilos():
    st.html(CSS)


# Componentes
def encabezado(titulo, subtitulo="", eyebrow=""):
    st.html(f"""
    <div class="fa-header">
      {f'<div class="fa-eyebrow">{escape(eyebrow)}</div>' if eyebrow else ''}
      <h1 class="fa-title">{escape(titulo)}</h1>
      {f'<div class="fa-sub">{subtitulo}</div>' if subtitulo else ''}
    </div>""")


def tarjeta(nombre, **kwargs):
    """Contenedor con borde. Los indicadores dentro se ven planos (sin tarjeta dentro de tarjeta)."""
    return st.container(border=True, key=f"tarjeta_{nombre}", **kwargs)


def seccion(titulo, nota=""):
    st.html(f'<div class="fa-section"><h3>{escape(titulo)}</h3>'
            f'{f"<span>{escape(nota)}</span>" if nota else ""}</div>')


def marca_lateral():
    """Logo arriba del menú lateral (assets/logo.svg) e ícono cuando el menú está cerrado."""
    from src.config import BASE_DIR
    st.logo(str(BASE_DIR / "assets" / "logo.svg"), size="large",
            icon_image=str(BASE_DIR / "assets" / "icono.svg"))


def lista_datos(pares):
    """Lista de 'etiqueta ........ valor' (para resúmenes en columnas angostas)."""
    filas = "".join(f'<div class="fa-kv"><span>{escape(k)}</span><b class="fa-num">{escape(str(v))}</b></div>'
                    for k, v in pares)
    st.html(f'<div class="fa-kvs">{filas}</div>')


def lista_movimientos(transacciones, formato_moneda):
    """Lista estilo app bancaria: icono, descripción, categoría · fecha y monto."""
    filas = []
    for t in transacciones:
        clase = "in" if t.es_ingreso else "out"
        signo = "+" if t.es_ingreso else "−"
        titulo = escape(t.descripcion or t.categoria)
        inicial = escape(t.categoria[:1].upper())
        filas.append(
            f'<div class="fa-row"><div class="fa-ico {clase}">{inicial}</div>'
            f'<div class="fa-txt"><b>{titulo}</b><small>{escape(t.categoria)} · {fecha_corta(t.fecha)}</small></div>'
            f'<div class="fa-amt {clase}">{signo}{formato_moneda(t.monto)}</div></div>')
    st.html(f'<div class="fa-list">{"".join(filas)}</div>')


def chip(listo):
    return ('<span class="fa-chip ok">● Listo</span>' if listo
            else '<span class="fa-chip wip">● En desarrollo</span>')


def tarjetas_modulos(modulos):
    """modulos: lista de (integrante, nombre, listo)."""
    html = "".join(f'<div class="fa-module"><b>{escape(n)}</b><small>{escape(i)}</small>{chip(ok)}</div>'
                   for i, n, ok in modulos)
    st.html(f'<div class="fa-modules">{html}</div>')


def aviso_en_desarrollo(integrante, que):
    st.html(f'<div class="fa-wip"><b>{escape(que)}</b> está en desarrollo ({escape(integrante)}). '
            'Cuando su función esté lista, esta sección se activa sola.</div>')


# Plantilla de Plotly (todas las gráficas con el mismo estilo)
pio.templates["finanzapp"] = go.layout.Template(layout=dict(
    font=dict(family=FUENTE, size=13, color=TINTA),
    colorway=CATEGORICOS,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=8, r=8, t=16, b=8),
    hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=BORDE, font=dict(family=FUENTE, color=TINTA)),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text="",
                font=dict(color=GRIS)),
    xaxis=dict(showgrid=False, linecolor=BORDE, tickfont=dict(color=GRIS), title_text=""),
    yaxis=dict(gridcolor="#EEF1F5", zeroline=False, tickfont=dict(color=GRIS), title_text=""),
    bargap=0.35,
))
pio.templates.default = "plotly_white+finanzapp"


def etiquetas_espaciadas(fig, etiquetas, maximo=8):
    """Muestra solo algunas etiquetas del eje X para que no se encimen."""
    etiquetas = list(etiquetas)
    paso = max(1, -(-len(etiquetas) // maximo))
    fig.update_xaxes(tickmode="array", tickvals=etiquetas[::paso], ticktext=etiquetas[::paso], tickangle=0)


def mostrar_grafica(fig, alto=340, clave=None):
    """Dibuja la gráfica. Con `clave`, se puede hacer clic en ella y devuelve lo que se eligió."""
    fig.update_layout(height=alto)
    if clave is None:
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
        return None
    return st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False},
                           key=clave, on_select="rerun", selection_mode="points")


def punto_elegido(evento):
    """Primer punto en el que se hizo clic, o None si no hay ninguno."""
    try:
        puntos = evento["selection"]["points"]
    except (TypeError, KeyError):
        return None
    return puntos[0] if puntos else None
