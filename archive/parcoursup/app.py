"""Application de démonstration : Parcoursup 2023, le bac fait-il la différence ?

Lancement :  streamlit run app.py

Design repris du IBM Carbon Design System (tokens du thème White, palettes de
visualisation de données, typographie IBM Plex Sans) :
https://carbondesignsystem.com/
"""

import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import parcoursup as ps

# --- Design : tokens Carbon --------------------------------------------------------------
# https://carbondesignsystem.com/elements/color/tokens/ (thème White)
TEXT_PRIMARY = "#161616"
TEXT_SECONDARY = "#525252"
LAYER_01 = "#f4f4f4"
BORDER_SUBTLE = "#c6c6c6"
BORDER_STRONG = "#8d8d8d"
GRID = "#e0e0e0"  # layer-accent-01
INTERACTIVE = "#0f62fe"
SUPPORT_SUCCESS = "#24a148"
SUPPORT_ERROR = "#da1e28"

# Palette catégorielle Carbon (https://carbondesignsystem.com/data-visualization/color-palettes/)
# Purple 70, Teal 50, Magenta 70, Cyan 50 : sous-ensemble validé pour le daltonisme.
COULEURS_PROFILS = {
    "Bac général": "#6929c4",
    "Bac techno": "#009d9a",
    "Bac pro": "#9f1853",
    "Boursiers": "#1192e8",
}

# Palette divergente Carbon « Red–Cyan » : rouge = désavantagé (R < 1), cyan = favorisé (R > 1)
DIVERGENTE = [
    "#750e13", "#a2191f", "#da1e28", "#fa4d56", "#ff8389", "#ffb3b8", "#ffd7d9", "#fff1f1",
    "#e5f6ff", "#bae6ff", "#82cfff", "#33b1ff", "#1192e8", "#0072c3", "#00539a", "#003a6d",
]
ECHELLE_R = [[i / (len(DIVERGENTE) - 1), c] for i, c in enumerate(DIVERGENTE)]
R_MIN, R_MAX = 0.5, 1.5

FONT = "IBM Plex Sans, Helvetica Neue, Arial, sans-serif"

CSS = f"""
<style>
.block-container {{ padding-top: 2rem; max-width: 1200px; }}
.cds-eyebrow {{ font-size: .75rem; line-height: 1rem; letter-spacing: .32px; color: {TEXT_SECONDARY};
               text-transform: none; margin-bottom: .25rem; }}
.cds-display {{ font-size: 2.625rem; line-height: 3.125rem; font-weight: 300; color: {TEXT_PRIMARY}; margin: 0 0 .5rem; }}
.cds-lead {{ font-size: 1rem; line-height: 1.5rem; color: {TEXT_SECONDARY}; max-width: 46rem; }}
.cds-tile {{ background: {LAYER_01}; padding: 1rem; height: 100%; border-left: 3px solid var(--accent); }}
.cds-tile .label {{ font-size: .75rem; line-height: 1rem; color: {TEXT_SECONDARY}; letter-spacing: .32px; }}
.cds-tile .value {{ font-size: 2rem; line-height: 2.5rem; font-weight: 300; color: {TEXT_PRIMARY}; }}
.cds-tile .helper {{ font-size: .75rem; line-height: 1rem; color: {TEXT_SECONDARY}; }}
.cds-tag {{ display: inline-block; font-size: .75rem; line-height: 1rem; padding: .125rem .5rem;
           border-radius: 1rem; margin-top: .5rem; }}
.cds-tag.red {{ background: #ffd7d9; color: #750e13; }}
.cds-tag.cyan {{ background: #bae6ff; color: #003a6d; }}
.cds-tag.gray {{ background: #e0e0e0; color: #161616; }}
.cds-hero {{ font-size: 5.25rem; line-height: 5.5rem; font-weight: 300; color: {TEXT_PRIMARY}; }}
</style>
"""


# --- Données ------------------------------------------------------------------------------
@st.cache_data(show_spinner="Chargement des 13 869 formations…")
def donnees() -> pd.DataFrame:
    return ps.charger_donnees()


@st.cache_data
def geojson() -> dict:
    return json.loads(ps.GEOJSON.read_text(encoding="utf-8"))


# --- Aides graphiques ---------------------------------------------------------------------
def style_carbon(fig: go.Figure, hauteur: int = 360) -> go.Figure:
    """Applique les conventions des graphiques Carbon (Carbon Charts) à une figure Plotly."""
    fig.update_layout(
        height=hauteur,
        font={"family": FONT, "size": 12, "color": TEXT_PRIMARY},
        paper_bgcolor="white", plot_bgcolor="white",
        margin={"l": 8, "r": 8, "t": 32, "b": 8},
        hoverlabel={"bgcolor": TEXT_PRIMARY, "font": {"family": FONT, "color": "white", "size": 12},
                    "bordercolor": TEXT_PRIMARY},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0, "title": None},
    )
    fig.update_xaxes(gridcolor=GRID, linecolor=BORDER_STRONG, zeroline=False,
                     tickfont={"color": TEXT_SECONDARY})
    fig.update_yaxes(gridcolor=GRID, linecolor=BORDER_STRONG, zeroline=False,
                     tickfont={"color": TEXT_SECONDARY})
    return fig


def tag_R(r: float) -> str:
    if pd.isna(r):
        return '<span class="cds-tag gray">Effectif insuffisant</span>'
    if r < 0.95:
        return '<span class="cds-tag red">Désavantagé</span>'
    if r > 1.05:
        return '<span class="cds-tag cyan">Favorisé</span>'
    return '<span class="cds-tag gray">Proche de l\'égalité</span>'


def tuile(label: str, valeur: str, aide: str, couleur: str, tag: str = "") -> str:
    return (f'<div class="cds-tile" style="--accent:{couleur}"><div class="label">{label}</div>'
            f'<div class="value">{valeur}</div><div class="helper">{aide}</div>{tag}</div>')


def graphique_entonnoir(data: pd.DataFrame) -> go.Figure:
    """Part de chaque profil à chaque étape, une ligne par profil avec étiquette directe."""
    t = ps.entonnoir(data)
    fig = go.Figure()
    for profil, ligne in t.iterrows():
        couleur = COULEURS_PROFILS[profil]
        fig.add_trace(go.Scatter(
            x=list(t.columns), y=ligne.values, name=profil, mode="lines+markers",
            line={"color": couleur, "width": 2}, marker={"size": 8, "color": couleur,
                                                          "line": {"color": "white", "width": 2}},
            hovertemplate=f"<b>{profil}</b><br>%{{x}} : %{{y:.1f}} %<extra></extra>",
        ))
        dernier = ligne.dropna()
        if len(dernier):
            fig.add_annotation(x=dernier.index[-1], y=dernier.iloc[-1], text=f"{profil} {dernier.iloc[-1]:.1f} %",
                               xanchor="left", xshift=10, showarrow=False,
                               font={"color": TEXT_PRIMARY, "size": 12})
    style_carbon(fig, 380)
    fig.update_layout(margin={"r": 150}, hovermode="closest")
    fig.update_yaxes(title="Part du profil (%)", rangemode="tozero")
    return fig


# --- Onglet 1 : quiz ----------------------------------------------------------------------
QUESTIONS = [
    {"titre": "Un bac pro qui postule en BUT",
     "profil": "P", "filtre": lambda d: d[d["filiere"] == "BUT"],
     "explication": "Le BUT réserve des places aux bacs technologiques, pas aux bacs professionnels."},
    {"titre": "Un bac pro qui postule en BTS",
     "profil": "P", "filtre": lambda d: d[d["filiere"] == "BTS"],
     "explication": "Les BTS appliquent un quota de bacs professionnels."},
    {"titre": "Un bac général qui postule en IFSI (école d'infirmiers)",
     "profil": "G", "filtre": lambda d: d[d["filiere"] == "IFSI"],
     "explication": "Une filière ouverte à tous les bacs, mais les bacs généraux y sont nettement favorisés."},
    {"titre": "Un bac techno qui postule en Licence Accès Santé (L.AS)",
     "profil": "T", "filtre": lambda d: d[d["filiere"] == "Licence_Las"],
     "explication": "Les études de santé restent très peu accessibles aux bacs technologiques."},
    {"titre": "Un bac général qui postule en BTS Prothésiste dentaire",
     "profil": "G", "filtre": lambda d: d[d["specialite"] == "Prothésiste dentaire"],
     "explication": "La symétrie existe : dans certaines formations techniques, ce sont les bacs généraux qui sont désavantagés."},
    {"titre": "Un boursier qui postule en Île-de-France",
     "profil": "B", "filtre": lambda d: d[d["region"] == "Île-de-France"],
     "explication": "L'Île-de-France est la seule région où les boursiers sont légèrement désavantagés."},
]


def points(estimation: float, reel: float) -> int:
    """100 points pour une estimation exacte, 0 au-delà de 0,5 d'écart."""
    return max(0, round(100 - abs(estimation - reel) * 200))


def graphique_estimation(estimation: float, reel: float, couleur: str) -> go.Figure:
    fig = go.Figure()
    fig.add_vline(x=1, line={"color": BORDER_STRONG, "width": 1, "dash": "dash"})
    fig.add_annotation(x=1, y=1.35, text="Égalité (R = 1)", showarrow=False,
                       font={"color": TEXT_SECONDARY, "size": 12})
    fig.add_trace(go.Scatter(x=[estimation], y=[1], mode="markers+text", name="Votre estimation",
                             marker={"size": 16, "color": "white", "line": {"color": TEXT_PRIMARY, "width": 2}},
                             text=[f"Vous : {estimation:.2f}"], textposition="bottom center",
                             hovertemplate="Votre estimation : %{x:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[reel], y=[1], mode="markers+text", name="Réalité",
                             marker={"size": 16, "color": couleur, "line": {"color": "white", "width": 2}},
                             text=[f"Réalité : {reel:.2f}"], textposition="top center",
                             hovertemplate="Réalité : %{x:.2f}<extra></extra>"))
    style_carbon(fig, 180)
    fig.update_layout(showlegend=False, margin={"t": 8})
    fig.update_xaxes(range=[0, 2.6], title="R", dtick=0.25)
    fig.update_yaxes(visible=False, range=[0.5, 1.5])
    return fig


def onglet_quiz(df: pd.DataFrame) -> None:
    etat = st.session_state
    etat.setdefault("q", 0)
    etat.setdefault("revele", False)
    etat.setdefault("scores", [])

    if etat.q >= len(QUESTIONS):
        total = sum(etat.scores)
        st.markdown(f'<div class="cds-eyebrow">Score final</div>'
                    f'<div class="cds-hero">{total} / {100 * len(QUESTIONS)}</div>', unsafe_allow_html=True)
        st.write("Les écarts les plus forts touchent les profils dont le bac ne correspond pas à la filière, "
                 "dans les deux sens, et les quotas les réduisent.")
        if st.button("Rejouer", type="primary"):
            etat.q, etat.revele, etat.scores = 0, False, []
            st.rerun()
        return

    q = QUESTIONS[etat.q]
    profil = ps.NOMS_PROFILS[q["profil"]]
    sel = q["filtre"](df)
    reel = float(ps.ratio_R(sel)[profil])
    couleur = COULEURS_PROFILS[profil]

    st.progress(etat.q / len(QUESTIONS), text=f"Question {etat.q + 1} sur {len(QUESTIONS)}")
    st.markdown(f'<div class="cds-eyebrow">Devinez le ratio R</div><h3 style="font-weight:400">{q["titre"]}</h3>',
                unsafe_allow_html=True)
    st.caption("R = part du profil parmi les propositions d'admission ÷ sa part parmi les candidats. "
               "R = 1 : égalité ; R < 1 : désavantagé ; R > 1 : favorisé.")

    estimation = st.slider("Votre estimation de R", 0.0, 2.5, 1.0, 0.05, key=f"est_{etat.q}",
                           disabled=etat.revele)

    if not etat.revele:
        if st.button("Révéler", type="primary"):
            etat.revele = True
            etat.scores.append(points(estimation, reel))
            st.rerun()
        return

    gauche, droite = st.columns([1, 2], gap="large")
    with gauche:
        st.markdown(f'<div class="cds-eyebrow">R réel</div><div class="cds-hero">{reel:.2f}</div>'
                    f'{tag_R(reel)}', unsafe_allow_html=True)
        st.markdown(f"**+{etat.scores[-1]} points**")
    with droite:
        st.plotly_chart(graphique_estimation(estimation, reel, couleur), width="stretch",
                        config={"displayModeBar": False})
        pc, pp = ps.parts(sel, "cand")[q["profil"]], ps.parts(sel, "prop")[q["profil"]]
        st.write(f"{profil} : **{pc:.1f} %** des candidats, mais **{pp:.1f} %** des propositions "
                 f"({len(sel)} formations). {q['explication']}")

    if st.button("Question suivante", type="primary"):
        etat.q += 1
        etat.revele = False
        st.rerun()


# --- Onglet 2 : explorer ------------------------------------------------------------------
def onglet_explorer(df: pd.DataFrame) -> None:
    c1, c2, c3, c4 = st.columns(4)
    filiere = c1.selectbox("Filière", ["Toutes"] + sorted(df["filiere"].unique()))
    sel = df if filiere == "Toutes" else df[df["filiere"] == filiere]
    specialites = sorted(sel["specialite"].dropna().unique())
    specialite = c2.selectbox("Spécialité", ["Toutes"] + specialites, disabled=filiere == "Toutes")
    region = c3.selectbox("Région", ["Toutes"] + sorted(df["region"].dropna().unique()))
    statut = c4.selectbox("Statut", ["Tous"] + sorted(df["statut"].dropna().unique()))

    if specialite != "Toutes":
        sel = sel[sel["specialite"] == specialite]
    if region != "Toutes":
        sel = sel[sel["region"] == region]
    if statut != "Tous":
        sel = sel[sel["statut"] == statut]

    if sel.empty:
        st.info("Aucune formation ne correspond à ces filtres.")
        return

    m1, m2, m3 = st.columns(3)
    m1.metric("Formations", f"{len(sel):,}".replace(",", " "))
    m2.metric("Candidats néo-bacheliers", f"{int(sel[['cand_G', 'cand_T', 'cand_P']].sum().sum()):,}".replace(",", " "))
    m3.metric("Propositions d'admission", f"{int(sel[['prop_G', 'prop_T', 'prop_P']].sum().sum()):,}".replace(",", " "))

    try:
        R = ps.ratio_R(sel)
    except ps.DonneesInsuffisantes as e:
        st.warning(str(e))
        return

    st.markdown("#### Ratio R par profil")
    cols = st.columns(4)
    for col, code in zip(cols, ps.PROFILS):
        nom = ps.NOMS_PROFILS[code]
        try:
            t = ps.test_profil(sel, code)
            signif = "significatif" if t["p"] < 0.05 else "non significatif"
            p_txt = "p < 0,001" if t["p"] < 0.001 else f"p = {t['p']:.3f}"
            aide = f"χ² : écart {signif} ({p_txt}) · effet {ps.force_effet(t['v'])} (V = {t['v']:.2f})"
            r = R[nom]
        except ps.DonneesInsuffisantes:
            aide, r = f"Moins de {ps.MIN_CANDIDATS} candidats : pas de test", float("nan")
        valeur = "—" if pd.isna(r) else f"{r:.2f}"
        col.markdown(tuile(nom, valeur, aide, COULEURS_PROFILS[nom], tag_R(r)), unsafe_allow_html=True)

    st.markdown("#### Entonnoir de sélection")
    st.plotly_chart(graphique_entonnoir(sel), width="stretch", config={"displayModeBar": False})

    with st.expander("Voir les données (tableau)"):
        st.dataframe(ps.entonnoir(sel).round(1), width="stretch")
        detail = sel[["etablissement", "commune", "specialite", "cand_G", "cand_T", "cand_P", "cand_B",
                      "prop_G", "prop_T", "prop_P", "prop_B"]].copy()
        for code in ps.PROFILS:
            detail[f"R {ps.NOMS_PROFILS[code]}"] = ps.R_formations(sel, code).round(2)
        st.dataframe(detail, width="stretch", hide_index=True)


# --- Onglet 3 : carte ---------------------------------------------------------------------
def onglet_carte(df: pd.DataFrame) -> None:
    c1, c2 = st.columns([2, 1])
    profil = c1.segmented_control("Profil", list(ps.NOMS_PROFILS.values()), default="Bac pro")
    filiere = c2.selectbox("Filière", ["Toutes"] + sorted(df["filiere"].unique()), index=2, key="filiere_carte")
    if profil is None:
        st.info("Choisissez un profil.")
        return

    sel = df[df["zone"] != "Autre"]
    if filiere != "Toutes":
        sel = sel[sel["filiere"] == filiere]
    code = next(k for k, v in ps.NOMS_PROFILS.items() if v == profil)
    t = ps.table_R(sel, "region")
    t["Candidats du profil"] = sel.groupby("region")[f"cand_{code}"].sum()
    t = t[t["Candidats du profil"] >= 100]  # même seuil que la heatmap du notebook

    gauche, droite = st.columns([3, 2], gap="large")
    with gauche:
        fig = go.Figure(go.Choropleth(
            geojson=geojson(), featureidkey="properties.nom", locations=t.index, z=t[profil],
            zmin=R_MIN, zmax=R_MAX, colorscale=ECHELLE_R, marker={"line": {"color": "white", "width": 1}},
            colorbar={"title": {"text": "R"}, "thickness": 12, "outlinewidth": 0},
            customdata=t["Formations"],
            hovertemplate="<b>%{location}</b><br>R = %{z:.2f}<br>%{customdata} formations<extra></extra>",
        ))
        fig.update_geos(fitbounds="locations", visible=False)
        style_carbon(fig, 520)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption("Rouge : profil désavantagé · Cyan : profil favorisé · Régions de moins de 100 candidats "
                   "du profil masquées. Les DROM figurent dans le tableau.")
    with droite:
        tableau = t[[profil, "Formations"]].sort_values(profil).rename(columns={profil: "R"}).rename_axis("Région")
        st.dataframe(tableau.style.format({"R": "{:.2f}"}), width="stretch", height=520)


# --- Page ---------------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(page_title="Parcoursup 2023 : le bac fait-il la différence ?", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="cds-eyebrow">R5.06 · Parcoursup 2023 · data.gouv.fr</div>'
        '<h1 class="cds-display">Le bac fait-il la différence ?</h1>'
        '<p class="cds-lead">À candidature égale, Parcoursup favorise-t-il les candidats dont le bac '
        'correspond à la filière ? Comparez la part de chaque profil parmi les candidats et parmi '
        'les propositions d\'admission.</p>', unsafe_allow_html=True)

    try:
        df = donnees()
    except (FileNotFoundError, ValueError) as e:
        st.error(str(e))
        st.stop()

    quiz, explorer, carte = st.tabs(["Quiz", "Explorer", "Carte"])
    with quiz:
        onglet_quiz(df)
    with explorer:
        onglet_explorer(df)
    with carte:
        onglet_carte(df)


main()
