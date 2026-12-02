"""Application de démonstration : Formule 1, le pilote ou la voiture ?

Lancement :  streamlit run app.py

Trois onglets qui suivent le déroulé de l'oral :
1. Sondage : la salle estime la part de la voiture, puis le modèle répond.
2. Qui est le meilleur ? : classement des pilotes une fois la voiture retirée.
3. Et si… ? : n'importe quel pilote dans n'importe quelle voiture de la même époque.

Design repris du IBM Carbon Design System (https://carbondesignsystem.com/) ; le thème
Streamlit est dans .streamlit/config.toml, les couleurs dans carbon.py.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import carbon
import f1

FONT = "IBM Plex Sans, Helvetica Neue, Arial, sans-serif"
PERIODES = {
    "Ère hybride (2014-2024)": lambda d: d[d["year"] >= 2014],
    "Toutes époques (1950-2024)": lambda d: d,
}

CSS = f"""
<style>
.block-container {{ padding-top: 2rem; max-width: 1200px; }}
.cds-eyebrow {{ font-size: .75rem; line-height: 1rem; letter-spacing: .32px; color: {carbon.TEXTE_2}; margin-bottom: .25rem; }}
.cds-display {{ font-size: 2.625rem; line-height: 3.125rem; font-weight: 300; color: {carbon.TEXTE}; margin: 0 0 .5rem; }}
.cds-lead {{ font-size: 1rem; line-height: 1.5rem; color: {carbon.TEXTE_2}; max-width: 46rem; }}
.cds-hero {{ font-size: 5.25rem; line-height: 5.5rem; font-weight: 300; color: {carbon.TEXTE}; }}
.cds-tile {{ background: {carbon.FOND_2}; padding: 1rem; border-left: 3px solid var(--accent); height: 100%; }}
.cds-tile .label {{ font-size: .75rem; line-height: 1rem; color: {carbon.TEXTE_2}; letter-spacing: .32px; }}
.cds-tile .value {{ font-size: 2rem; line-height: 2.5rem; font-weight: 300; color: {carbon.TEXTE}; }}
.cds-tile .helper {{ font-size: .75rem; line-height: 1rem; color: {carbon.TEXTE_2}; }}
</style>
"""


# --- Données et modèles (calculés une fois) ----------------------------------------------
@st.cache_data(show_spinner="Chargement des résultats 1950-2024…")
def performance() -> pd.DataFrame:
    return f1.charger_performance()


@st.cache_resource(show_spinner="Estimation du modèle…")
def modele(periode: str) -> f1.ModeleEffetsFixes:
    return f1.ModeleEffetsFixes().ajuster(PERIODES[periode](performance()))


@st.cache_data(show_spinner="Décomposition par époque…")
def decomposition_epoques() -> pd.DataFrame:
    perf = performance()
    t = {ep: f1.ModeleEffetsFixes().ajuster(perf[perf["epoque"] == ep]).decomposition() for ep in f1.EPOQUES}
    t["Toutes époques"] = modele("Toutes époques (1950-2024)").decomposition()
    return pd.DataFrame(t).T


@st.cache_data
def titres() -> pd.Series:
    return f1.champions()


# --- Aides graphiques ---------------------------------------------------------------------
def style_carbon(fig: go.Figure, hauteur: int = 360) -> go.Figure:
    """Conventions des graphiques Carbon appliquées à une figure Plotly."""
    fig.update_layout(
        height=hauteur, font={"family": FONT, "size": 12, "color": carbon.TEXTE},
        paper_bgcolor="white", plot_bgcolor="white", margin={"l": 8, "r": 8, "t": 32, "b": 8},
        hoverlabel={"bgcolor": carbon.TEXTE, "font": {"family": FONT, "color": "white"}, "bordercolor": carbon.TEXTE},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0, "title": None},
    )
    fig.update_xaxes(gridcolor=carbon.GRILLE, linecolor=carbon.GRIS, zeroline=False, tickfont={"color": carbon.TEXTE_2})
    fig.update_yaxes(gridcolor=carbon.GRILLE, linecolor=carbon.GRIS, zeroline=False, tickfont={"color": carbon.TEXTE_2})
    return fig


def tuile(label: str, valeur: str, aide: str, couleur: str) -> str:
    return (f'<div class="cds-tile" style="--accent:{couleur}"><div class="label">{label}</div>'
            f'<div class="value">{valeur}</div><div class="helper">{aide}</div></div>')


SANS_BARRE = {"displayModeBar": False}


# --- Onglet 1 : sondage -------------------------------------------------------------------
def onglet_sondage() -> None:
    st.markdown('<h3 style="font-weight:400">Selon vous, quelle part du résultat d\'un pilote revient à sa voiture ?</h3>',
                unsafe_allow_html=True)
    st.caption("Hasard de la course retiré : on ne compare que ce qui vient de la voiture et ce qui vient du pilote.")
    estimation = st.slider("Part de la voiture (%)", 0, 100, 50, 5, key="sondage")
    if not st.toggle("Révéler la réponse du modèle", key="revele_sondage"):
        return

    dec = decomposition_epoques()
    reel = dec.at["Toutes époques", "Part relative de la voiture"] * 100
    gauche, droite = st.columns([1, 2], gap="large")
    with gauche:
        st.markdown(f'<div class="cds-eyebrow">Réponse du modèle (1950-2024)</div>'
                    f'<div class="cds-hero">{reel:.0f} %</div>', unsafe_allow_html=True)
        st.write(f"Votre estimation : **{estimation} %** (écart de {abs(estimation - reel):.0f} points). "
                 f"Le pilote compte pour **{100 - reel:.0f} %**.")
    with droite:
        rel = dec["Part relative de la voiture"].reindex(f1.EPOQUES + ["Toutes époques"]) * 100
        fig = go.Figure()
        fig.add_bar(y=rel.index, x=rel.values, orientation="h", name="Voiture", marker_color=carbon.VOITURE,
                    text=[f"Voiture {v:.0f} %" for v in rel.values], textposition="inside",
                    insidetextanchor="middle", textfont={"color": "white"},
                    hovertemplate="%{y} : voiture %{x:.0f} %<extra></extra>")
        fig.add_bar(y=rel.index, x=100 - rel.values, orientation="h", name="Pilote", marker_color=carbon.PILOTE,
                    text=[f"{100 - v:.0f} %" for v in rel.values], textposition="inside",
                    insidetextanchor="middle", textfont={"color": "white"},
                    hovertemplate="%{y} : pilote %{x:.0f} %<extra></extra>")
        fig.add_vline(x=estimation, line={"color": carbon.TEXTE, "width": 2, "dash": "dash"})
        fig.add_annotation(x=estimation, y=1.08, yref="paper", text=f"Vous : {estimation} %", showarrow=False,
                           font={"size": 12, "color": carbon.TEXTE})
        style_carbon(fig, 300)
        fig.update_layout(barmode="stack", showlegend=False, bargap=0.35, margin={"t": 40})
        fig.update_xaxes(range=[0, 101], tickvals=list(range(0, 101, 20)), title="% (hasard retiré)")
        fig.update_yaxes(autorange="reversed", showgrid=False)
        st.plotly_chart(fig, width="stretch", config=SANS_BARRE)

    with st.expander("Décomposition complète de la variance (avec le hasard)"):
        cols = ["Voiture", "Pilote", "Bons pilotes dans les bonnes voitures (2 Cov)", "Hasard et non expliqué"]
        st.dataframe((dec[cols] * 100).round(0).astype(int).astype(str) + " %", width="stretch")


# --- Onglet 2 : classement ----------------------------------------------------------------
def onglet_classement() -> None:
    c1, c2 = st.columns([2, 1])
    periode = c1.segmented_control("Période", list(PERIODES), default=list(PERIODES)[0], key="per_classement")
    min_courses = c2.number_input("Courses minimum", 20, 200, 50, 10)
    if periode is None:
        st.info("Choisissez une période.")
        return
    m = modele(periode)
    classement = m.classement_pilotes(min_courses).join(titres()).fillna({"titres": 0})
    classement["places"] = classement["effet_pilote"] * 19
    if len(classement) < 3:
        st.warning("Trop peu de pilotes avec ce seuil de courses.")
        return

    st.markdown('<h3 style="font-weight:400">Une fois la voiture retirée, qui est le meilleur pilote ?</h3>',
                unsafe_allow_html=True)
    candidats = sorted(classement.head(12).index)
    choix = st.selectbox("Votre pronostic pour la 1re place", ["—"] + candidats, key=f"prono_{periode}")
    if not st.toggle("Révéler le classement", key=f"revele_{periode}"):
        return

    premier = classement.index[0]
    if choix != "—":
        rang = classement.index.get_loc(choix) + 1
        (st.success if choix == premier else st.info)(
            f"{'Bien vu' if choix == premier else 'Raté'} : {choix} est {'1er' if rang == 1 else f'{rang}e'}, "
            f"avec {classement.at[choix, 'places']:+.1f} place(s). Le n°1 est {premier}.")

    top = classement.head(15).iloc[::-1]
    couleurs = [carbon.VOITURE if t > 0 else carbon.PILOTE for t in top["titres"]]
    fig = go.Figure(go.Bar(
        y=top.index + "  (" + top["periode"] + ")", x=top["places"], orientation="h", marker_color=couleurs,
        text=[f"+{p:.1f}" + (f" · {t:.0f} titre(s)" if t else "") for p, t in zip(top["places"], top["titres"])],
        textposition="outside", textfont={"color": carbon.TEXTE},
        customdata=top["courses"], hovertemplate="%{y}<br>%{x:+.1f} places · %{customdata} courses<extra></extra>",
    ))
    style_carbon(fig, 520)
    fig.update_xaxes(title="Places gagnées par rapport à un pilote moyen dans la même voiture (grille de 20)",
                     range=[0, top["places"].max() * 1.3])
    fig.update_yaxes(showgrid=False)
    st.plotly_chart(fig, width="stretch", config=SANS_BARRE)
    st.caption("Violet : champion du monde · Turquoise : jamais champion. Les pilotes voisins dans le classement "
               "ne sont pas significativement différents (voir modele.ipynb, section 6).")


# --- Onglet 3 : et si ? -------------------------------------------------------------------
def onglet_et_si() -> None:
    periode = st.segmented_control("Modèle", list(PERIODES), default=list(PERIODES)[0], key="per_etsi")
    if periode is None:
        st.info("Choisissez une période.")
        return
    m = modele(periode)
    pilotes = m.classement_pilotes().index.sort_values()
    voitures = m.effets_voitures_.index.to_series()
    saisons = sorted({int(v.rsplit(" ", 1)[1]) for v in voitures}, reverse=True)

    c1, c2, c3 = st.columns(3)
    defaut_pilote = "Max Verstappen" if "Max Verstappen" in pilotes else pilotes[0]
    pilote = c1.selectbox("Pilote", pilotes, index=list(pilotes).index(defaut_pilote))
    saison = c2.selectbox("Saison de la voiture", saisons)
    ecuries = sorted(v.rsplit(" ", 1)[0] for v in voitures if v.endswith(f" {saison}"))
    defaut_ecurie = ecuries.index("Williams") if "Williams" in ecuries else 0
    ecurie = c3.selectbox("Écurie", ecuries, index=defaut_ecurie)
    voiture = f"{ecurie} {saison}"

    try:
        score = m.predire(pilote, voiture)
    except KeyError as e:
        st.error(str(e))
        return
    position = f1.score_vers_position(score)
    eff_p, eff_v = m.effets_pilotes_[pilote], m.effets_voitures_[voiture]
    titulaires = m.donnees_[m.donnees_["voiture"] == voiture].groupby("pilote")["score"].agg(["mean", "size"])

    gauche, droite = st.columns([1, 2], gap="large")
    with gauche:
        st.markdown(f'<div class="cds-eyebrow">{pilote} dans la {voiture}</div>'
                    f'<div class="cds-hero">P{position:.0f}</div>', unsafe_allow_html=True)
        st.write(f"Position moyenne attendue : **{position:.1f}e** sur une grille de 20.")
        st.caption(f"Une course isolée varie d'environ ±{m.ecart_type_residus * 19:.0f} places autour de cette moyenne.")
    with droite:
        a, b = st.columns(2)
        a.markdown(tuile("Ce que vaut la voiture", f"P{f1.score_vers_position(min(max(eff_v, 0), 1)):.0f}",
                         "avec un pilote moyen", carbon.VOITURE), unsafe_allow_html=True)
        b.markdown(tuile("Ce qu'apporte le pilote", f"{eff_p * 19:+.1f} places",
                         "par rapport à un pilote moyen", carbon.PILOTE), unsafe_allow_html=True)

    # Grille : la prédiction face aux pilotes qui ont vraiment conduit cette voiture
    fig = go.Figure()
    for nom, l in titulaires.iterrows():
        pos = f1.score_vers_position(l["mean"])
        fig.add_trace(go.Scatter(x=[pos], y=[0], mode="markers+text", name=nom,
                                 marker={"size": 16, "color": "white", "line": {"color": carbon.GRIS, "width": 2}},
                                 text=[f"{nom} (réel)"], textposition="bottom center",
                                 textfont={"color": carbon.TEXTE_2, "size": 11},
                                 hovertemplate=f"{nom} : P%{{x:.1f}} en moyenne sur {l['size']} courses<extra></extra>"))
    fig.add_trace(go.Scatter(x=[position], y=[0], mode="markers+text", name=pilote,
                             marker={"size": 20, "color": carbon.VOITURE, "line": {"color": "white", "width": 2}},
                             text=[f"{pilote} (modèle)"], textposition="top center",
                             textfont={"color": carbon.TEXTE, "size": 12},
                             hovertemplate=f"{pilote} : P%{{x:.1f}} attendue<extra></extra>"))
    style_carbon(fig, 200)
    fig.update_layout(showlegend=False, margin={"t": 16, "b": 8})
    fig.update_xaxes(range=[20.5, 0.5], dtick=1, title="Position moyenne (grille de 20)")
    fig.update_yaxes(visible=False, range=[-1, 1])
    st.plotly_chart(fig, width="stretch", config=SANS_BARRE)
    st.caption("Points gris : pilotes qui ont vraiment conduit cette voiture (position moyenne réelle). "
               "Point violet : prédiction du modèle.")


# --- Page ---------------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(page_title="F1 : le pilote ou la voiture ?", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="cds-eyebrow">R5.06 · Formule 1, 1950-2024 · Kaggle</div>'
        '<h1 class="cds-display">Le pilote ou la voiture ?</h1>'
        '<p class="cds-lead">Un champion gagne-t-il dans n\'importe quelle voiture ? Une régression linéaire à '
        'effets fixes sépare, dans chaque résultat, ce qui revient au pilote et ce qui revient à sa voiture.</p>',
        unsafe_allow_html=True)
    try:
        performance()
    except (FileNotFoundError, ValueError) as e:
        st.error(str(e))
        st.stop()

    sondage, classement, et_si = st.tabs(["Sondage", "Qui est le meilleur ?", "Et si… ?"])
    with sondage:
        onglet_sondage()
    with classement:
        onglet_classement()
    with et_si:
        onglet_et_si()


main()
