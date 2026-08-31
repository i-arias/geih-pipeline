"""Estilo visual compartido por todos los graficos del reporte.

Un solo lugar define paleta, tipografia y chrome, para que los graficos
se lean como un sistema y no como cuatro imagenes sueltas.

La paleta categorica (SERIES_1/SERIES_2) esta validada para daltonismo:
delta E 24.7 bajo protanopia y 33.6 en vision normal, muy por encima de
los umbrales de 8 y 15 respectivamente.
"""
import matplotlib
import matplotlib.pyplot as plt

# Superficie clara explicita (no transparente) a proposito: un PNG con
# fondo transparente se vuelve ilegible cuando GitHub lo muestra en modo
# oscuro, porque el texto oscuro queda sobre fondo oscuro.
SURFACE = "#fcfcfb"

TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
TEXT_MUTED = "#898781"
GRIDLINE = "#e1e0d9"

# Serie unica: un solo color plano. Colorear cada barra segun su valor
# duplicaria en el color lo que el largo de la barra ya dice.
SERIES_1 = "#2a78d6"
SERIES_2 = "#eb6834"

# Grosor de marca: se calcula en fraccion de banda para que el resultado
# renderizado quede en ~20-24px, que es el tope de la guia de estilo.
BAR_HEIGHT = 0.38
GROUPED_BAR_HEIGHT = 0.33

DPI = 150


def apply_base_style() -> None:
    """Configura matplotlib: tipografia del sistema y chrome recesivo."""
    matplotlib.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "text.color": TEXT_PRIMARY,
        "axes.labelcolor": TEXT_SECONDARY,
        "xtick.color": TEXT_MUTED,
        "ytick.color": TEXT_SECONDARY,
        "axes.edgecolor": GRIDLINE,
        # Hairline solida, nunca punteada: el punteado agrega ruido y se
        # lee como "umbral" cuando es solo una grilla.
        "grid.color": GRIDLINE,
        "grid.linewidth": 0.8,
        "grid.linestyle": "-",
        "figure.dpi": DPI,
        "savefig.dpi": DPI,
    })


def strip_chrome(ax, keep_left_spine: bool = True) -> None:
    """Deja solo la tinta que es dato: quita marco, ticks y sobrantes."""
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_visible(keep_left_spine)
    ax.spines["left"].set_color(GRIDLINE)
    ax.tick_params(axis="both", length=0)


def add_titles(fig, title: str, subtitle: str, source: str) -> None:
    """Titulo, subtitulo y linea de fuente, en tokens de texto.

    Los offsets se calculan en pulgadas y no en fraccion de figura: una
    fraccion fija cambia de tamano real segun la altura de cada grafico,
    y con eso el subtitulo terminaba encima de los descendentes del
    titulo.  Anclados con va="top" para que la separacion sea explicita.
    """
    height_in = fig.get_figheight()
    fig.text(0.02, 1 - 0.28 / height_in, title, ha="left", va="top",
             fontsize=15, fontweight="semibold", color=TEXT_PRIMARY)
    fig.text(0.02, 1 - 0.62 / height_in, subtitle, ha="left", va="top",
             fontsize=10.5, color=TEXT_SECONDARY)
    fig.text(0.02, 0.02, source, ha="left", va="bottom",
             fontsize=8.5, color=TEXT_MUTED)


def save(fig, path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.35)
    plt.close(fig)
