"""Style des graphiques : IBM Carbon Design System.

Couleurs : https://carbondesignsystem.com/data-visualization/color-palettes/ et
https://carbondesignsystem.com/elements/color/tokens/ (thème White).
Police : IBM Plex Sans (licence OFL), fournie dans assets/fonts/.
"""

from pathlib import Path

# Sous-ensemble de la palette catégorielle Carbon validé pour le daltonisme, ordre fixe
CATEGORIELLE = ["#6929c4", "#009d9a", "#9f1853", "#1192e8"]  # Purple 70, Teal 50, Magenta 70, Cyan 50
VOITURE, PILOTE, COVARIANCE, HASARD = "#6929c4", "#009d9a", "#9f1853", "#e0e0e0"
GRIS = "#8d8d8d"        # Gray 50
TEXTE = "#161616"       # text-primary
TEXTE_2 = "#525252"     # text-secondary
GRILLE = "#e0e0e0"      # layer-accent-01
FOND_2 = "#f4f4f4"      # layer-01

POLICES = Path(__file__).parent / "assets" / "fonts"


def style_matplotlib() -> None:
    """Applique le style Carbon à matplotlib."""
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    fichiers = list(POLICES.glob("*.ttf"))
    for police in fichiers:
        font_manager.fontManager.addfont(police)
    plt.rcParams.update({
        "figure.dpi": 110, "figure.facecolor": "white",
        "font.family": "IBM Plex Sans" if fichiers else "DejaVu Sans", "font.size": 10,
        "text.color": TEXTE, "axes.labelcolor": TEXTE_2, "xtick.color": TEXTE_2, "ytick.color": TEXTE_2,
        "axes.edgecolor": GRIS, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRILLE, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "axes.titlesize": 12, "axes.titlelocation": "left",
        "axes.prop_cycle": plt.cycler(color=CATEGORIELLE), "lines.linewidth": 2,
        "legend.frameon": False,
    })
