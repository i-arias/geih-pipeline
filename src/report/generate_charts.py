"""Genera los graficos del README a partir de las tablas de curated.

Los PNG salen a docs/ y se versionan: son documentacion, no datos. La
gracia de que sea un script y no capturas de pantalla es que cualquiera
puede regenerarlos con `python -m src.report.generate_charts`.
"""
from decimal import Decimal

import matplotlib.pyplot as plt
import pandas as pd

from src.config import DOCS_DIR
from src.load.load_geih import get_connection
from src.report import style
from src.utils.logging import get_logger

logger = get_logger(__name__)

SOURCE_NOTE = "Fuente: DANE, Gran Encuesta Integrada de Hogares 2025. Ponderado por factor de expansión."


def _read(conn, query: str) -> pd.DataFrame:
    """Lee a DataFrame por cursor.

    No se usa pd.read_sql porque pandas solo soporta oficialmente
    SQLAlchemy y emite un warning con una conexion psycopg2 cruda; no
    vale agregar SQLAlchemy como dependencia solo para esto.
    """
    with conn.cursor() as cur:
        cur.execute(query)
        columns = [description[0] for description in cur.description]
        rows = cur.fetchall()

    df = pd.DataFrame(rows, columns=columns)
    # Postgres devuelve numeric como Decimal; matplotlib necesita float.
    for column in df.columns:
        if len(df) and isinstance(df[column].iloc[0], Decimal):
            df[column] = df[column].astype(float)
    return df


def _ranked_barh(df, value_column: str, title: str, subtitle: str, label_format,
                 source: str = SOURCE_NOTE):
    """Barras horizontales ordenadas, una sola serie y un solo color.

    Se etiqueta la punta de cada barra y por eso se elimina el eje x: con
    todos los valores ya visibles, el eje solo agregaria tinta que repite
    lo que las etiquetas dicen.
    """
    df = df.sort_values(value_column)
    fig, ax = plt.subplots(figsize=(8.2, 6.4))

    ax.barh(df["ciudad"], df[value_column], height=style.BAR_HEIGHT, color=style.SERIES_1)

    max_value = df[value_column].max()
    for city, value in zip(df["ciudad"], df[value_column]):
        ax.text(value + max_value * 0.015, city, label_format(value),
                va="center", ha="left", fontsize=9.5, color=style.TEXT_SECONDARY)

    ax.set_xlim(0, max_value * 1.16)
    ax.set_xticks([])
    ax.tick_params(axis="y", labelsize=10.5)
    style.strip_chrome(ax, keep_left_spine=False)
    style.add_titles(fig, title, subtitle, source)
    fig.subplots_adjust(top=0.88, bottom=0.06, left=0.16, right=0.98)
    return fig


def chart_desempleo(conn):
    df = _read(conn, """
        select ciudad, avg(tasa_desempleo) as tasa
        from curated.tasa_desempleo group by ciudad
    """)
    return _ranked_barh(
        df, "tasa",
        "Tasa de desempleo por ciudad",
        "Promedio de los 12 meses de 2025",
        lambda v: f"{v:.1f}%",
    )


def chart_informalidad(conn):
    df = _read(conn, """
        select ciudad, avg(tasa_informalidad) as tasa
        from curated.tasa_informalidad group by ciudad
    """)
    return _ranked_barh(
        df, "tasa",
        "Tasa de informalidad por ciudad",
        "Promedio de los 12 meses de 2025 (aproximación por tamaño de empresa)",
        lambda v: f"{v:.1f}%",
        source=SOURCE_NOTE + " Aproximación, no la cifra oficial del DANE.",
    )


def chart_brecha(conn):
    df = _read(conn, """
        select ciudad, avg(brecha_salarial_pct) as brecha
        from curated.brecha_salarial group by ciudad
    """)
    return _ranked_barh(
        df, "brecha",
        "Brecha salarial por sexo, por ciudad",
        "Cuánto menos gana en promedio una mujer que un hombre, en % del ingreso masculino",
        lambda v: f"{v:.1f}%",
    )


def chart_ingreso_por_sexo(conn):
    """Barras agrupadas: dos series, asi que lleva leyenda obligatoria."""
    df = _read(conn, """
        select ciudad, sexo, avg(ingreso_promedio) as ingreso
        from curated.ingreso_laboral_sexo group by ciudad, sexo
    """)
    wide = df.pivot(index="ciudad", columns="sexo", values="ingreso")
    wide = wide.sort_values("Hombre")

    fig, ax = plt.subplots(figsize=(8.6, 7.0))
    positions = range(len(wide))
    offset = style.GROUPED_BAR_HEIGHT / 2 + 0.012  # el hueco separa, no un borde

    for series_name, color, sign in (("Hombre", style.SERIES_1, +1), ("Mujer", style.SERIES_2, -1)):
        ax.barh([p + sign * offset for p in positions], wide[series_name],
                height=style.GROUPED_BAR_HEIGHT, color=color, label=series_name)

    max_value = wide.max().max()
    for i, city in enumerate(wide.index):
        for series_name, sign in (("Hombre", +1), ("Mujer", -1)):
            value = wide.loc[city, series_name]
            ax.text(value + max_value * 0.015, i + sign * offset, f"{value / 1e6:.2f}M",
                    va="center", ha="left", fontsize=8.5, color=style.TEXT_SECONDARY)

    ax.set_yticks(list(positions))
    ax.set_yticklabels(wide.index, fontsize=10.5)
    ax.set_xlim(0, max_value * 1.18)
    ax.set_xticks([])
    style.strip_chrome(ax, keep_left_spine=False)

    # Leyenda arriba del area de datos: abajo a la derecha quedaba a la
    # misma altura que la ultima ciudad y competia con sus barras.
    legend = ax.legend(loc="lower left", bbox_to_anchor=(0, 1.015),
                       frameon=False, fontsize=10, ncol=2, handlelength=1.2,
                       handleheight=0.9, columnspacing=1.6)
    for text in legend.get_texts():
        text.set_color(style.TEXT_SECONDARY)

    style.add_titles(
        fig,
        "Ingreso laboral promedio por ciudad y sexo",
        "Millones de pesos mensuales, promedio de los 12 meses de 2025",
        SOURCE_NOTE,
    )
    # Mas margen arriba que en los graficos de una sola serie: aca hay que
    # dejar sitio para la leyenda entre el subtitulo y las barras.
    fig.subplots_adjust(top=0.84, bottom=0.05, left=0.16, right=0.98)
    return fig


def chart_desempleo_mensual(conn):
    """Small multiples: 13 ciudades no caben como 13 lineas en un solo eje.

    Trece colores categoricos serian indistinguibles bajo daltonismo; la
    respuesta correcta para tantas series es facetear, no generar hues.
    """
    df = _read(conn, "select ciudad, mes, tasa_desempleo from curated.tasa_desempleo")
    df["mes"] = df["mes"].astype(int)
    orden = df.groupby("ciudad")["tasa_desempleo"].mean().sort_values(ascending=False).index

    n_cols = 5
    fig, axes = plt.subplots(3, n_cols, figsize=(12.5, 6.4), sharex=True, sharey=True)
    y_max = df["tasa_desempleo"].max() * 1.15

    for position, (ax, ciudad) in enumerate(zip(axes.flat, orden)):
        serie = df[df["ciudad"] == ciudad].sort_values("mes")
        ax.plot(serie["mes"], serie["tasa_desempleo"], color=style.SERIES_1,
                linewidth=2, solid_capstyle="round", solid_joinstyle="round")
        ax.set_title(ciudad, fontsize=10.5, color=style.TEXT_PRIMARY, pad=6)
        ax.set_ylim(0, y_max)
        ax.set_xticks([1, 6, 12])
        ax.grid(axis="y", zorder=0)
        ax.set_axisbelow(True)
        style.strip_chrome(ax, keep_left_spine=False)

        # sharex solo muestra el eje en la ultima fila, pero las columnas
        # que se quedan sin panel abajo (13 ciudades en una grilla de 15)
        # quedarian sin ninguna referencia temporal: se fuerza la etiqueta
        # en el ultimo panel visible de cada columna.
        is_last_in_column = position + n_cols >= len(orden)
        if is_last_in_column:
            ax.set_xticklabels(["Ene", "Jun", "Dic"], fontsize=9)
            ax.tick_params(axis="x", labelbottom=True)

    for ax in axes.flat[len(orden):]:
        ax.set_visible(False)

    style.add_titles(
        fig,
        "Evolución mensual del desempleo, 2025",
        "Una ciudad por panel, ordenadas de mayor a menor desempleo promedio. Escala compartida.",
        SOURCE_NOTE,
    )
    fig.subplots_adjust(top=0.82, bottom=0.08, left=0.05, right=0.98, hspace=0.42, wspace=0.18)
    return fig


CHARTS = {
    "desempleo_por_ciudad.png": chart_desempleo,
    "desempleo_mensual.png": chart_desempleo_mensual,
    "informalidad_por_ciudad.png": chart_informalidad,
    "ingreso_por_sexo.png": chart_ingreso_por_sexo,
    "brecha_salarial.png": chart_brecha,
}


def generate_all() -> None:
    style.apply_base_style()
    conn = get_connection()
    try:
        for filename, builder in CHARTS.items():
            fig = builder(conn)
            path = DOCS_DIR / filename
            style.save(fig, path)
            logger.info("Generado %s", path.relative_to(DOCS_DIR.parent))
    finally:
        conn.close()
    logger.info("Listo: %d graficos en %s", len(CHARTS), DOCS_DIR)


if __name__ == "__main__":
    generate_all()
