"""
NutriEtudiant — questionnaire alimentation pour les étudiants de l'UTC.

Fonctionnement :
  - une question par écran, avec barre d'avancement ;
  - aucun score ni aucune note : chaque réponse peut simplement "ouvrir" un thème ;
  - à la fin seulement, un écran de recommandations regroupées par thème
    (conseils concrets + liens fiables).

Structure du fichier :
  1. PARAMÈTRES
  2. THÈMES      : conseils et liens affichés à la fin
  3. QUESTIONS   : vos 30 questions et les thèmes ouverts par chaque réponse
  4. LOGIQUE     : choix des thèmes à afficher, enregistrement des réponses
  5. ÉCRANS      : accueil, questions, recommandations, espace équipe
"""

import csv
import os
from collections import Counter
from datetime import datetime

import streamlit as st

# =============================================================================
# 1. PARAMÈTRES
# =============================================================================
ADMIN_CODE = "utc-alim-2026"   # code de l'espace équipe : à changer avant diffusion
RESPONSES_FILE = "reponses.csv"

st.set_page_config(page_title="NutriEtudiant", page_icon="🍎", layout="centered")

# =============================================================================
# 2. THÈMES
# conseils : toujours affichés quand le thème est ouvert
# liens    : (titre, url, description, "base" ou "plus")
#            "base" = affiché dès que le thème est ouvert
#            "plus" = affiché seulement si une réponse a ouvert le thème en "plus"
# =============================================================================
THEMES = {
    "petit_dej": {
        "titre": "🥣 Petit-déjeuner",
        "conseils": [
            "Il n'est pas obligatoire si tu n'as pas faim, mais il aide à éviter le coup de barre de fin de matinée.",
            "Une base simple : un produit céréalier (pain, flocons d'avoine), un produit laitier et un fruit.",
            "Version express : flocons d'avoine + yaourt + fruit, préparés la veille dans un pot.",
        ],
        "liens": [
            ("Composer un petit-déjeuner équilibré (Vidal)",
             "https://www.vidal.fr/sante/nutrition/organiser-repas/composer-petit-dejeuner/equilibrer.html",
             "Les éléments d'un petit-déjeuner complet.", "base"),
            ("Une journée rythmée par les repas (Manger Bouger)", "https://www.sante.fr/node/800439",
             "Comment répartir ses repas dans la journée.", "plus"),
        ],
    },
    "hydratation": {
        "titre": "💧 Hydratation",
        "conseils": [
            "L'eau est la seule boisson indispensable : environ 1,5 L par jour, plus en cas de sport ou de chaleur.",
            "Garde une gourde sur toi en cours et pendant tes révisions.",
            "La soif arrive tard : bois régulièrement sans attendre d'avoir soif.",
        ],
        "liens": [
            ("De l'eau à volonté (Vidal)",
             "https://www.vidal.fr/nutrition/equilibre-alimentaire-adulte/equilibrer-alimentation.html?pb=en-pratique",
             "Pourquoi et combien boire.", "base"),
        ],
    },
    "boissons": {
        "titre": "🥤 Sodas, café et boissons énergisantes",
        "conseils": [
            "Les boissons sucrées sont à limiter : au plus un verre par jour.",
            "Le café reste raisonnable jusqu'à 3 ou 4 tasses par jour ; évite-le en fin de journée pour bien dormir.",
            "Les boissons énergisantes sont très riches en caféine et en sucre : à éviter pendant les révisions et à ne jamais mélanger avec de l'alcool.",
        ],
        "liens": [
            ("Manger équilibré, ça veut dire quoi ? (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/se-faire-plaisir-en-mangeant-equilibre/"
             "manger-equilibre-ca-veut-dire-quoi-et-comment-y-arriver",
             "Les repères officiels, dont ceux sur les boissons sucrées.", "base"),
        ],
    },
    "fruits_legumes": {
        "titre": "🥦 Fruits et légumes",
        "conseils": [
            "Repère : au moins 5 portions par jour (1 portion = 1 pomme, 1 poignée de tomates cerises, 1 bol de soupe).",
            "Les surgelés et conserves nature sont aussi intéressants que le frais, moins chers et sans préparation ; choisis-les sans sauce ni sel ajouté.",
            "Un à chaque repas : une crudité, une soupe, un fruit en dessert, des légumes surgelés dans les pâtes.",
        ],
        "liens": [
            ("Équilibrer et varier son alimentation (Manger Bouger)", "https://www.sante.fr/node/799503",
             "Le repère des 5 fruits et légumes et comment l'atteindre.", "base"),
            ("Calendrier de saison (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/bien-manger-sans-se-ruiner/calendrier-de-saison",
             "Quels fruits et légumes acheter chaque mois, moins chers.", "plus"),
        ],
    },
    "proteines": {
        "titre": "🍳 Protéines et légumineuses",
        "conseils": [
            "Alterne : œufs, poisson, viande blanche, produits laitiers, tofu, légumineuses.",
            "Repères : viande rouge environ 500 g maximum par semaine, charcuterie 150 g maximum par semaine.",
            "Légumineuses (lentilles, pois chiches, haricots) au moins 2 fois par semaine : pas chères, rassasiantes, prêtes en 5 min en conserve.",
        ],
        "liens": [
            ("Pourquoi manger plus de légumineuses ? (ADEME)",
             "https://agirpourlatransition.ademe.fr/particuliers/conso/alimentation/pourquoi-faut-manger-plus-legumineuses",
             "Bonnes pour la santé, le budget et la planète.", "base"),
        ],
    },
    "feculents": {
        "titre": "🍝 Féculents",
        "conseils": [
            "Les féculents ne font pas grossir en soi : ce sont ta principale source d'énergie, le cerveau fonctionne au glucose.",
            "Un féculent à chaque repas, dont au moins un complet par jour (pain complet, riz complet, pâtes complètes, quinoa).",
            "Les versions complètes rassasient plus longtemps et donnent une énergie plus régulière.",
        ],
        "liens": [
            ("Manger équilibré, ça veut dire quoi ? (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/se-faire-plaisir-en-mangeant-equilibre/"
             "manger-equilibre-ca-veut-dire-quoi-et-comment-y-arriver",
             "Les repères sur les féculents et les produits céréaliers.", "base"),
        ],
    },
    "laitiers_graisses": {
        "titre": "🧀 Produits laitiers et bonnes graisses",
        "conseils": [
            "Repère : 2 produits laitiers par jour (yaourt, fromage blanc, lait, fromage) ou des alternatives enrichies en calcium.",
            "Privilégie les huiles de colza, de noix et d'olive.",
            "Une petite poignée de fruits à coque non salés par jour (noix, amandes, noisettes).",
        ],
        "liens": [
            ("Choisir des aliments sains et plus écologiques (ADEME)",
             "https://agirpourlatransition.ademe.fr/particuliers/mieux-consommer/alimentation/choisir-aliments-sains-ecologiques",
             "Repères sur les bonnes graisses, les fruits à coque et les légumineuses.", "base"),
        ],
    },
    "sucre_snacks": {
        "titre": "🍫 Grignotage et produits sucrés",
        "conseils": [
            "Pour une petite faim : fruit, yaourt, tartine, poignée de noix ou d'amandes non salées.",
            "Garde gâteaux et bonbons pour le plaisir ponctuel plutôt que comme réflexe quotidien.",
            "Grignoter souvent est fréquemment le signe d'un repas trop léger ou sauté juste avant.",
        ],
        "liens": [
            ("Se faire plaisir en mangeant équilibré (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/se-faire-plaisir-en-mangeant-equilibre",
             "Se faire plaisir sans déséquilibrer son alimentation.", "base"),
        ],
    },
    "sel_transformes": {
        "titre": "🧂 Sel et produits ultra-transformés",
        "conseils": [
            "Le sel vient surtout des produits industriels : plats préparés, chips, charcuterie, pain, fromages. L'OMS recommande moins de 5 g par jour.",
            "Les plats ultra-transformés sont souvent plus gras, sucrés et salés : garde-les pour dépanner.",
            "Goûte avant de saler, et remplace une partie du sel par des épices et des herbes.",
        ],
        "liens": [
            ("Qu'est-ce que le Nutri-Score ? (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/s-informer-sur-les-produits-qu-on-achete/"
             "choisir-ses-produits-avec-le-nutri-score/qu-est-ce-que-le-nutri-score",
             "Repérer en un coup d'œil les produits les plus salés, sucrés ou gras.", "base"),
        ],
    },
    "cuisine": {
        "titre": "⏱️ Cuisiner vite et maison",
        "conseils": [
            "Formule simple : 1 féculent + 1 légume + 1 protéine = un repas équilibré en moins de 20 min.",
            "Bases rapides : pâtes ou riz (5 à 20 min), œufs (5 à 10 min), lentilles en conserve, légumes surgelés.",
            "Cuisine en lots : 1 à 2 h le week-end pour plusieurs repas, à garder 3 jours au frigo ou au congélateur.",
        ],
        "liens": [
            ("Recettes « En 2-2 » (Manger Bouger)", "https://www.mangerbouger.fr/recettes-en-2-2",
             "6 recettes rapides et pas chères pensées pour les jeunes.", "base"),
            ("Cuisiner maison (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/se-faire-plaisir-en-mangeant-equilibre/cuisiner-maison",
             "Pourquoi et comment cuisiner soi-même.", "base"),
            ("Le batch cooking : cuisinez moins, mangez mieux (INC)", "https://www.inc-conso.fr/node/19418",
             "Le principe de la cuisine en lots.", "plus"),
            ("Frigo Magic", "https://www.frigomagic.com",
             "Des recettes avec ce qu'il te reste dans le frigo.", "plus"),
        ],
    },
    "rythme": {
        "titre": "🕐 Rythme des repas",
        "conseils": [
            "Sauter un repas fait baisser l'attention et pousse à grignoter plus tard.",
            "Les jours de révision, prévois un repas transportable : sandwich, salade de pâtes en boîte, wrap.",
            "Un dîner pas trop lourd ni trop tardif aide à mieux dormir.",
        ],
        "liens": [
            ("Une journée rythmée par les repas (Manger Bouger)", "https://www.sante.fr/node/800439",
             "Comment organiser ses repas dans la journée.", "base"),
            ("Restaurants universitaires du Crous", "https://www.cnous.fr",
             "Un repas complet à petit prix entre deux cours.", "base"),
        ],
    },
    "plaisir": {
        "titre": "😋 Prendre le temps de manger",
        "conseils": [
            "Manger sans écran aide à savourer et à sentir quand on n'a plus faim.",
            "Mâcher lentement : il faut une vingtaine de minutes pour ressentir la satiété.",
            "Manger accompagné (colocs, amis) rend le repas plus agréable ; et aucun aliment n'est interdit, c'est l'habitude qui compte.",
        ],
        "liens": [
            ("Se faire plaisir en mangeant équilibré (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/se-faire-plaisir-en-mangeant-equilibre",
             "Bien manger et se régaler ne sont pas incompatibles.", "base"),
        ],
    },
    "budget": {
        "titre": "💶 Bien manger avec un petit budget",
        "conseils": [
            "Le restaurant universitaire du Crous reste le repas complet le moins cher.",
            "Surgelés, conserves nature, légumineuses, œufs et fruits de saison : équilibrés et peu chers.",
            "Une liste de courses avant de partir évite les achats impulsifs et le gaspillage.",
        ],
        "liens": [
            ("Restaurants universitaires du Crous", "https://www.cnous.fr",
             "Repas complet à prix réduit (tarif à 1 € selon conditions).", "base"),
            ("La Fabrique à menus (Manger Bouger)", "https://www.mangerbouger.fr/manger-mieux/la-fabrique-a-menus/",
             "Menus de la semaine et liste de courses générés automatiquement.", "base"),
            ("Pimzi", "https://pimzi.app/", "Repas de la semaine selon ton budget et ton magasin.", "base"),
            ("Too Good To Go", "https://www.toogoodtogo.com/fr", "Invendus des commerces à prix très réduit.", "plus"),
            ("Agoraé (épiceries solidaires étudiantes)", "https://agorae-paris-saclay.fr/",
             "Produits à 10–30 % du prix du marché.", "plus"),  # TODO : lien Compiègne
        ],
    },
    "etiquettes": {
        "titre": "🏷️ Lire les étiquettes",
        "conseils": [
            "Le Nutri-Score (de A à E) sert à comparer des produits d'un même rayon.",
            "Les ingrédients sont listés du plus au moins présent : si le sucre arrive en premier, c'est surtout du sucre.",
            "Une liste d'ingrédients courte et compréhensible est souvent bon signe.",
        ],
        "liens": [
            ("Qu'est-ce que le Nutri-Score ? (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/s-informer-sur-les-produits-qu-on-achete/"
             "choisir-ses-produits-avec-le-nutri-score/qu-est-ce-que-le-nutri-score",
             "Comprendre le logo de A à E.", "base"),
            ("Yuka", "https://yuka.io", "Scanne un produit pour voir sa composition.", "base"),
        ],
    },
    "energie": {
        "titre": "⚡ Énergie et coups de barre",
        "conseils": [
            "Les coups de barre viennent souvent d'un repas sauté, d'un repas trop sucré ou d'un manque de sommeil.",
            "Des repas réguliers avec des féculents complets et des protéines donnent une énergie plus stable.",
            "Si la fatigue est fréquente ou dure, parles-en à un médecin, par exemple au service de santé universitaire.",
        ],
        "liens": [
            ("Une journée rythmée par les repas (Manger Bouger)", "https://www.sante.fr/node/800439",
             "Répartir ses repas pour garder de l'énergie.", "base"),
        ],
    },
    "saison": {
        "titre": "🌱 Saison et écologie",
        "conseils": [
            "Un fruit ou légume de saison est souvent moins cher, plus goûteux et a moins d'impact sur la planète.",
            "Un légume hors saison cultivé sous serre chauffée ou importé par avion pèse beaucoup plus lourd en CO₂.",
            "Remplacer une partie de la viande par des légumineuses réduit aussi l'impact de ton assiette.",
        ],
        "liens": [
            ("Calendrier de saison et simulateur carbone (ADEME)",
             "https://agirpourlatransition.ademe.fr/particuliers/mieux-consommer/alimentation/calendrier-fruits-legumes-saison",
             "Ce qui est de saison chaque mois et son empreinte carbone.", "base"),
            ("Manger plus durable, est-ce forcément plus cher ? (Manger Bouger)",
             "https://www.mangerbouger.fr/manger-mieux/bien-manger-sans-se-ruiner/"
             "bien-manger-en-preservant-la-planete-sans-se-ruiner-c-est-possible/"
             "manger-plus-durable-c-est-forcement-plus-cher",
             "Non, et voici comment.", "plus"),
        ],
    },
    "complements": {
        "titre": "💊 Compléments alimentaires",
        "conseils": [
            "Une alimentation variée couvre en général tous les besoins.",
            "Sans avis médical, les compléments peuvent être inutiles, voire risqués (surdosage, interactions avec des médicaments).",
            "En cas de doute, demande conseil à un médecin ou à un pharmacien.",
        ],
        "liens": [],
    },
}

# =============================================================================
# 3. QUESTIONS
# (texte, options, thème, ouvertures)
# ouvertures : pour chaque option, dans l'ordre :
#   "plus" = ouvre le thème avec toutes ses ressources
#   "base" = ouvre le thème avec ses ressources essentielles
#   None   = n'ouvre rien
# =============================================================================
QUESTIONS = [
    ("Prends-tu un petit-déjeuner le matin ?",
     ["Jamais", "Rarement", "Souvent", "Tous les jours"],
     "petit_dej", ["plus", "base", None, None]),
    ("Que manges-tu principalement au petit-déjeuner ?",
     ["Rien / Café seul", "Sucré (biscuits, céréales industrielles)", "Mixte (fruit + produit laitier/pain)",
      "Complet (avoine, œufs, fruits, oléagineux)"],
     "petit_dej", ["plus", "base", None, None]),
    ("Combien d'eau bois-tu par jour ?",
     ["Moins d'un litre", "Entre 1L et 1.5L", "Environ 2L", "Plus de 2L"],
     "hydratation", ["plus", "base", None, None]),
    ("Consommes-tu des boissons sucrées ou sodas ?",
     ["Plusieurs fois par jour", "Une fois par jour", "Quelques fois par semaine", "Rarement/Jamais"],
     "boissons", ["plus", "base", None, None]),
    ("Bois-tu beaucoup de café ou de boissons énergisantes ?",
     ["Oui, très souvent", "Oui, modérément", "Rarement", "Jamais"],
     "boissons", ["plus", None, None, None]),
    ("À quelle fréquence manges-tu des légumes ?",
     ["Jamais/Rarement", "1 fois par jour", "2 fois par jour", "À chaque repas"],
     "fruits_legumes", ["plus", "base", None, None]),
    ("À quelle fréquence manges-tu des fruits frais ?",
     ["Jamais/Rarement", "1 fois par jour", "2 fois par jour", "3 fois ou plus"],
     "fruits_legumes", ["plus", "base", None, None]),
    ("Préfères-tu les légumes frais ou en conserve/surgelés ?",
     ["Uniquement conserve", "Surtout conserve", "Mixte", "Surtout frais"],
     "fruits_legumes", ["base", None, None, None]),
    ("Quelle est ta source principale de protéines ?",
     ["Produits transformés (saucissons, nuggets)", "Viande rouge/Charcuterie",
      "Mixte (Poisson, Œufs, Viande blanche)", "Légumineuses et protéines végétales"],
     "proteines", ["plus", "base", None, None]),
    ("Pour tes féculents, que choisis-tu ?",
     ["Blancs (pâtes blanches, riz blanc)", "Mélange", "Complets/Intégraux (riz complet, quinoa)",
      "Je n'en mange presque pas"],
     "feculents", ["base", None, None, "plus"]),
    ("À quelle fréquence manges-tu des légumineuses (lentilles, pois chiches, haricots) ?",
     ["Jamais", "Rarement", "1 à 2 fois par semaine", "Plusieurs fois par semaine"],
     "proteines", ["plus", "base", None, None]),
    ("Sautes-tu souvent des repas (ex: déjeuner sauté pour réviser) ?",
     ["Tous les jours", "Souvent", "Parfois", "Jamais"],
     "rythme", ["plus", "base", None, None]),
    ("Combien de repas cuisinés 'maison' fais-tu par semaine ?",
     ["0 à 2", "3 à 5", "6 à 10", "Plus de 10"],
     "cuisine", ["plus", "base", None, None]),
    ("Manges-tu souvent devant un écran (PC, téléphone) ?",
     ["Toujours", "Souvent", "Parfois", "Rarement"],
     "plaisir", ["plus", "base", None, None]),
    ("Prends-tu le temps de mâcher lentement ?",
     ["Non, je mange très vite", "Parfois", "Souvent", "Toujours"],
     "plaisir", ["plus", "base", None, None]),
    ("À quelle fréquence manges-tu des gâteaux/bonbons ?",
     ["Plusieurs fois par jour", "Une fois par jour", "Quelques fois par semaine", "Rarement"],
     "sucre_snacks", ["plus", "base", None, None]),
    ("Que manges-tu quand tu as une petite faim entre les repas ?",
     ["Chips/Bonbons", "Barres chocolatées", "Fruits/Yaourt", "Amandes/Noix"],
     "sucre_snacks", ["plus", "base", None, None]),
    ("Consommes-tu des produits ultra-transformés (plats surgelés prêts à manger) ?",
     ["Quotidiennement", "3-4 fois par semaine", "1-2 fois par semaine", "Rarement"],
     "sel_transformes", ["plus", "base", None, None]),
    ("Est-ce que ton budget influence fortement la qualité de tes achats ?",
     ["Oui, je mange mal car c'est moins cher", "Oui, mais j'essaie de choisir le meilleur", "Un peu",
      "Non, pas du tout"],
     "budget", ["plus", "base", None, None]),
    ("Sais-tu lire les étiquettes nutritionnelles (Nutri-Score, etc.) ?",
     ["Non, je ne regarde pas", "Je regarde sans comprendre", "Je comprends les bases", "Je analyse tout"],
     "etiquettes", ["plus", "base", None, None]),
    ("Ressens-tu des coups de barre l'après-midi ?",
     ["Systématiquement", "Souvent", "Parfois", "Rarement"],
     "energie", ["plus", "base", None, None]),
    ("Comment évaluerais-tu ton niveau d'énergie global ?",
     ["Très bas", "Bas", "Moyen", "Élevé"],
     "energie", ["plus", "base", None, None]),
    ("Consommes-tu des produits laitiers ou alternatives enrichies en calcium ?",
     ["Jamais", "Rarement", "Souvent", "Tous les jours"],
     "laitiers_graisses", ["plus", "base", None, None]),
    ("Manges-tu des graisses saines (avocat, huile d'olive, noix) ?",
     ["Jamais", "Rarement", "Souvent", "Tous les jours"],
     "laitiers_graisses", ["plus", "base", None, None]),
    ("Consommes-tu assez de sel (plats industriels, chips) ?",
     ["Beaucoup trop", "Plutôt beaucoup", "Modérément", "Très peu"],
     "sel_transformes", ["plus", "base", None, None]),
    ("Est-ce que tu manges des fruits de saison ?",
     ["Je ne sais pas ce que c'est", "Rarement", "Souvent", "Toujours"],
     "saison", ["plus", "base", None, None]),
    ("Prends-tu des compléments alimentaires sans avis médical ?",
     ["Oui, beaucoup", "Oui, un peu", "Rarement", "Jamais"],
     "complements", ["plus", "base", None, None]),
    ("Te sens-tu satisfait de ton alimentation actuelle ?",
     ["Pas du tout", "Plutôt non", "Plutôt oui", "Tout à fait"],
     "plaisir", ["plus", "base", None, None]),
    ("Bois-tu assez d'eau lors de tes séances de sport ou d'études ?",
     ["Non, j'oublie", "Parfois", "Souvent", "Oui, toujours"],
     "hydratation", ["plus", "base", None, None]),
    ("Manges-tu un dîner léger pour mieux dormir ?",
     ["Jamais", "Rarement", "Souvent", "Toujours"],
     "rythme", ["base", None, None, None]),
]

# =============================================================================
# 4. LOGIQUE
# =============================================================================
def themes_ouverts(reponses: dict) -> dict:
    """{thème: "plus" ou "base"} pour les thèmes ouverts par les réponses."""
    ouverts = {}
    for i, (_, options, theme, ouvertures) in enumerate(QUESTIONS):
        niveau = ouvertures[options.index(reponses[i])]
        if niveau == "plus" or (niveau == "base" and theme not in ouverts):
            ouverts[theme] = niveau
    return ouverts


def ordre_affichage(ouverts: dict) -> list:
    """Thèmes ouverts en "plus" d'abord, puis les autres, dans l'ordre des questions."""
    ordre_questions = list(dict.fromkeys(theme for _, _, theme, _ in QUESTIONS))
    return sorted(ouverts, key=lambda t: (ouverts[t] != "plus", ordre_questions.index(t)))


def enregistrer(reponses: dict) -> None:
    nouveau = not os.path.exists(RESPONSES_FILE)
    with open(RESPONSES_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if nouveau:
            writer.writerow(["horodatage"] + [f"Q{i + 1}" for i in range(len(QUESTIONS))])
        writer.writerow([datetime.now().isoformat(timespec="seconds")] + [reponses[i] for i in range(len(QUESTIONS))])

# =============================================================================
# 5. ÉCRANS
# =============================================================================
if "etape" not in st.session_state:
    st.session_state.etape = -1          # -1 = accueil
    st.session_state.reponses = {}
    st.session_state.enregistre = False


def aller_a(etape: int) -> None:
    st.session_state.etape = etape


def repondre(i: int, option: str) -> None:
    st.session_state.reponses[i] = option
    st.session_state.etape = i + 1


def recommencer() -> None:
    st.session_state.etape = -1
    st.session_state.reponses = {}
    st.session_state.enregistre = False


def ecran_accueil() -> None:
    st.title("🍎 NutriEtudiant")
    st.write(
        f"{len(QUESTIONS)} questions rapides sur tes habitudes alimentaires, une par écran (environ 5 minutes). "
        "À la fin, tu reçois des conseils concrets et des liens adaptés à tes réponses."
    )
    st.write("C'est **anonyme** et il n'y a ni note ni bonne ou mauvaise réponse : réponds simplement ce qui te ressemble.")
    st.button("Commencer", type="primary", on_click=aller_a, args=(0,), use_container_width=True)


def ecran_question(i: int) -> None:
    texte, options, _, _ = QUESTIONS[i]
    st.progress(i / len(QUESTIONS))
    st.caption(f"Question {i + 1} sur {len(QUESTIONS)}")
    st.subheader(texte)
    for option in options:
        st.button(option, key=f"q{i}_{option}", on_click=repondre, args=(i, option), use_container_width=True)
    if i > 0:
        st.button("← Question précédente", on_click=aller_a, args=(i - 1,))


def ecran_recommandations() -> None:
    reponses = st.session_state.reponses
    if not st.session_state.enregistre:
        enregistrer(reponses)
        st.session_state.enregistre = True

    st.progress(1.0)
    st.title("💡 Tes recommandations")

    ouverts = themes_ouverts(reponses)
    if not ouverts:
        st.write("Tes réponses suivent déjà les principaux repères. Pour aller plus loin :")
        ouverts = {"cuisine": "base"}
    else:
        st.write(
            "Voici des pistes sur les thèmes qui ressortent de tes réponses, "
            "avec des conseils simples et des liens fiables pour aller plus loin."
        )

    for theme in ordre_affichage(ouverts):
        t = THEMES[theme]
        with st.container(border=True):
            st.subheader(t["titre"])
            for c in t["conseils"]:
                st.markdown(f"- {c}")
            liens = [l for l in t["liens"] if l[3] == "base" or ouverts[theme] == "plus"]
            if liens:
                st.markdown("**Pour aller plus loin :**")
                for titre, url, description, _ in liens:
                    st.markdown(f"- [{titre}]({url}) : {description}")

    st.button("Recommencer le questionnaire", on_click=recommencer)


def espace_equipe() -> None:
    with st.sidebar:
        st.subheader("Espace équipe")
        if st.text_input("Code d'accès", type="password") != ADMIN_CODE:
            return
        if not os.path.exists(RESPONSES_FILE):
            st.info("Aucune réponse pour l'instant.")
            return
        with open(RESPONSES_FILE, encoding="utf-8") as f:
            lignes = list(csv.DictReader(f))
        st.metric("Réponses reçues", len(lignes))
        with open(RESPONSES_FILE, "rb") as f:
            st.download_button("Télécharger les réponses (CSV)", f, file_name=RESPONSES_FILE)
        for i, (texte, options, _, _) in enumerate(QUESTIONS):
            compte = Counter(l[f"Q{i + 1}"] for l in lignes)
            with st.expander(f"Q{i + 1}. {texte}"):
                for o in options:
                    st.write(f"{o} : {compte.get(o, 0)}")


espace_equipe()
etape = st.session_state.etape
if etape < 0:
    ecran_accueil()
elif etape < len(QUESTIONS):
    ecran_question(etape)
else:
    ecran_recommandations()
