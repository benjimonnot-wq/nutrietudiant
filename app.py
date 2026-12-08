"""
NutriEtudiant — questionnaire alimentation pour les étudiants de l'UTC.

Fonctionnement :
  - une question par écran, avec barre d'avancement et retour en arrière ;
  - questions à choix unique ou à choix multiples ;
  - une question peut être sautée selon une réponse précédente (ex. : café) ;
  - aucun score ni aucune note : une réponse peut simplement "ouvrir" un thème ;
  - à la fin seulement, un écran de recommandations regroupées par thème
    (conseils concrets + liens fiables).

Structure du fichier :
  1. PARAMÈTRES
  2. THÈMES      : conseils et liens affichés à la fin
  3. QUESTIONS   : les 31 questions et les thèmes ouverts par chaque réponse
  4. LOGIQUE     : navigation, choix des thèmes, enregistrement des réponses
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
SEPARATEUR = " | "             # sépare les réponses multiples dans le CSV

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
            "Version express : flocons d'avoine, yaourt et fruit, préparés la veille dans un pot.",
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
            "L'eau est la seule boisson indispensable : environ 1,5 L par jour, davantage en cas de sport ou de chaleur.",
            "Garde une gourde sur toi en cours, pendant tes révisions et au sport.",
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
            "Au-delà de 3 à 4 cafés par jour, la caféine peut nuire au sommeil et à la concentration ; évite-la en fin de journée.",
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
            "Alterne : œufs, poisson, volaille, produits laitiers, tofu, légumineuses.",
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
            "Les féculents ne font pas grossir en soi : ce sont ta principale source d'énergie, et le cerveau fonctionne au glucose.",
            "Un féculent à chaque repas, dont au moins un complet par jour (pain complet, riz complet, pâtes complètes, flocons d'avoine).",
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
            "Les plats tout prêts et le fast-food sont souvent plus gras, sucrés et salés : garde-les pour dépanner.",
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
            "Un dîner pas trop copieux ni trop tardif aide à mieux dormir.",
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

# Phrase affichée après « Pourquoi ce thème ? » pour expliquer l'intérêt des conseils et des liens
BUTS = {
    "petit_dej": "Un petit-déjeuner adapté peut t'aider à tenir jusqu'au déjeuner sans coup de barre.",
    "hydratation": "Bien t'hydrater aide à rester concentré·e et à limiter la fatigue.",
    "boissons": "Ces repères t'aident à garder le plaisir de ces boissons tout en limitant leurs effets sur ton sommeil et ton énergie.",
    "fruits_legumes": "Il existe des façons simples et pas chères d'en manger un peu plus.",
    "proteines": "Varier tes sources de protéines est bon pour ta santé, ton budget et la planète.",
    "feculents": "Bien choisir tes féculents t'aide à avoir une énergie plus régulière dans la journée.",
    "laitiers_graisses": "Ces aliments apportent du calcium et des bonnes graisses utiles au quotidien.",
    "sucre_snacks": "Quelques alternatives simples peuvent te caler sans te priver.",
    "sel_transformes": "Quelques réflexes permettent de garder ces produits pour dépanner sans qu'ils deviennent la base de tes repas.",
    "cuisine": "Cuisiner peut être rapide et simple, même avec peu de temps ou de matériel.",
    "rythme": "Des repas plus réguliers aident à garder ton énergie et ta concentration.",
    "plaisir": "Prendre un peu plus de temps pour manger aide à mieux savourer et à mieux écouter ta faim.",
    "budget": "Plusieurs solutions existent pour bien manger sans dépenser plus.",
    "etiquettes": "Quelques repères suffisent pour comparer les produits en quelques secondes.",
    "energie": "L'alimentation fait partie des leviers simples pour retrouver un peu d'énergie.",
    "saison": "Manger de saison est souvent moins cher, plus goûteux et meilleur pour la planète.",
    "complements": "L'idée est simplement de t'assurer que ce que tu prends t'est vraiment utile.",
}

# =============================================================================
# 3. QUESTIONS
# Choix unique :
#   "ouvertures" = pour chaque option, dans l'ordre :
#       "plus" = ouvre le thème avec toutes ses ressources
#       "base" = ouvre le thème avec ses ressources essentielles
#       None   = n'ouvre rien
# Choix multiples ("multiple": True) :
#   "regle" = fonction qui reçoit la liste des réponses cochées
#             et renvoie "plus", "base" ou None
# "condition" (facultatif) = la question n'est posée que si la fonction renvoie True
# =============================================================================

# --- Options des questions à choix multiples (utilisées dans les règles) ---
PROT_ROUGE = "Viande rouge (bœuf, porc, agneau)"
PROT_VOLAILLE = "Volaille (poulet, dinde)"
PROT_TRANSFO = "Viande transformée (nuggets, cordons bleus, saucisses, charcuterie)"
PROT_POISSON = "Poisson ou fruits de mer"
PROT_OEUFS = "Œufs"
PROT_LAITIERS = "Produits laitiers (yaourt, fromage, fromage blanc)"
PROT_LEGUMINEUSES = "Légumineuses (lentilles, pois chiches, haricots)"
PROT_VEGETAL = "Tofu ou autres protéines végétales"
PROT_AUCUN = "Aucun de ces aliments"

FEC_PATES = "Pâtes blanches"
FEC_RIZ = "Riz blanc"
FEC_PAIN = "Pain blanc, baguette"
FEC_COMPLETS = "Pâtes, riz ou pain complets"
FEC_CEREALES = "Quinoa, boulgour, sarrasin, semoule"
FEC_PDT = "Pommes de terre"
FEC_AVOINE = "Flocons d'avoine"
FEC_AUCUN = "Aucun de ces aliments"

SNK_CHIPS = "Chips, biscuits apéritif"
SNK_BONBONS = "Bonbons"
SNK_BARRES = "Barres chocolatées, biscuits, viennoiseries"
SNK_FRUITS = "Fruits"
SNK_LAITIERS = "Yaourt, fromage blanc, fromage"
SNK_COQUE = "Fruits à coque (amandes, noix, noisettes)"
SNK_TARTINE = "Tartine, pain"
SNK_RIEN = "Je ne mange pas entre les repas"


# Chaque règle renvoie (niveau, raison) : la raison est affichée à l'étudiant
# pour expliquer pourquoi le thème lui est proposé.
def regle_proteines(coches: list):
    sources = set(coches) - {PROT_AUCUN}
    if len(sources) <= 1:
        return "plus", "tu manges peu de sources de protéines différentes dans la semaine"
    if PROT_TRANSFO in sources:
        return "base", "tu manges de la viande transformée (nuggets, saucisses, charcuterie) chaque semaine"
    if len(sources) == 2:
        return "base", "tes protéines viennent surtout de deux types d'aliments"
    return None, None


def regle_feculents(coches: list):
    feculents = set(coches) - {FEC_AUCUN}
    if len(feculents) <= 1:
        return "plus", "tu manges peu de féculents différents dans la semaine"
    if not feculents & {FEC_COMPLETS, FEC_AVOINE}:
        return "base", "tu ne manges pas encore de féculents complets"
    return None, None


def regle_grignotage(coches: list):
    choix = set(coches) - {SNK_RIEN}
    peu_equilibres = {SNK_CHIPS, SNK_BONBONS, SNK_BARRES}
    if choix and choix <= peu_equilibres:
        return "plus", "tes petites faims se règlent surtout avec des chips, des bonbons ou des barres chocolatées"
    if choix & peu_equilibres:
        return "base", "il t'arrive de grignoter des chips, des bonbons ou des barres chocolatées"
    return None, None


QUESTIONS = [
    {"id": "Q1", "texte": "Prends-tu un petit-déjeuner le matin ?",
     "options": ["Jamais", "Rarement", "Souvent", "Tous les jours"],
     "theme": "petit_dej", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q2", "texte": "Que manges-tu principalement au petit-déjeuner ?",
     "options": ["Rien ou café seul",
                 "Sucré (biscuits, viennoiseries, céréales industrielles)",
                 "Seulement un produit laitier (lait, yaourt, fromage blanc)",
                 "Seulement du salé (œufs, jambon, fromage)",
                 "Mixte (pain ou céréales + produit laitier ou fruit)",
                 "Complet (avoine, œufs, fruits, oléagineux)"],
     "theme": "petit_dej", "ouvertures": ["plus", "base", "base", "base", None, None]},

    {"id": "Q3", "texte": "Combien d'eau bois-tu par jour ?",
     "options": ["Moins d'un litre", "Entre 1 L et 1,5 L", "Environ 2 L", "Plus de 2 L"],
     "theme": "hydratation", "ouvertures": ["plus", None, None, None]},

    {"id": "Q4", "texte": "Consommes-tu des boissons sucrées ou des sodas ?",
     "options": ["Plusieurs fois par jour", "Une fois par jour", "Quelques fois par semaine", "Rarement ou jamais"],
     "theme": "boissons", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q5", "texte": "Bois-tu du café ou des boissons énergisantes ?",
     "options": ["Oui", "Non, rarement ou jamais"],
     "theme": "boissons", "ouvertures": [None, None]},

    {"id": "Q6", "texte": "Combien de cafés ou de boissons énergisantes bois-tu par jour, au total ?",
     "options": ["Moins d'un par jour", "1 à 2 par jour", "3 à 4 par jour", "Plus de 4 par jour"],
     "theme": "boissons", "ouvertures": [None, None, "base", "plus"],
     "condition": lambda r: r.get("Q5") == "Oui"},

    {"id": "Q7", "texte": "À quelle fréquence manges-tu des légumes ?",
     "options": ["Jamais ou rarement", "1 fois par jour", "2 fois par jour", "À chaque repas"],
     "theme": "fruits_legumes", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q8", "texte": "À quelle fréquence manges-tu des fruits frais ?",
     "options": ["Jamais ou rarement", "1 fois par jour", "2 fois par jour", "3 fois ou plus"],
     "theme": "fruits_legumes", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q9", "texte": "Sous quelle forme manges-tu le plus souvent tes légumes ?",
     "options": ["Je n'en mange presque pas",
                 "Dans des plats tout prêts (pizza, lasagnes, poêlées préparées)",
                 "En conserve", "Surgelés", "Frais",
                 "Un peu de tout (frais, surgelés, conserves)"],
     "theme": "fruits_legumes", "ouvertures": ["plus", "base", None, None, None, None]},

    {"id": "Q10", "texte": "Parmi ces aliments, lesquels manges-tu au moins une fois par semaine ?",
     "multiple": True,
     "options": [PROT_ROUGE, PROT_VOLAILLE, PROT_TRANSFO, PROT_POISSON, PROT_OEUFS,
                 PROT_LAITIERS, PROT_LEGUMINEUSES, PROT_VEGETAL, PROT_AUCUN],
     "theme": "proteines", "regle": regle_proteines},

    {"id": "Q11", "texte": "Parmi ces féculents, lesquels manges-tu au moins une fois par semaine ?",
     "multiple": True,
     "options": [FEC_PATES, FEC_RIZ, FEC_PAIN, FEC_COMPLETS, FEC_CEREALES, FEC_PDT, FEC_AVOINE, FEC_AUCUN],
     "theme": "feculents", "regle": regle_feculents},

    {"id": "Q12", "texte": "À quelle fréquence manges-tu des légumineuses (lentilles, pois chiches, haricots) ?",
     "options": ["Jamais", "Rarement", "1 à 2 fois par semaine", "Plusieurs fois par semaine"],
     "theme": "proteines", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q13", "texte": "Sautes-tu souvent des repas (ex. : déjeuner sauté pour réviser) ?",
     "options": ["Tous les jours", "Souvent", "Parfois", "Jamais"],
     "theme": "rythme", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q14", "texte": "Combien de repas cuisinés « maison » fais-tu par semaine ?",
     "options": ["0 à 2", "3 à 5", "6 à 10", "Plus de 10"],
     "theme": "cuisine", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q15", "texte": "Manges-tu souvent devant un écran (ordinateur, téléphone) ?",
     "options": ["Toujours", "Souvent", "Parfois", "Rarement"],
     "theme": "plaisir", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q16", "texte": "Prends-tu le temps de mâcher lentement ?",
     "options": ["Non, je mange très vite", "Parfois", "Souvent", "Toujours"],
     "theme": "plaisir", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q17", "texte": "À quelle fréquence manges-tu des gâteaux ou des bonbons ?",
     "options": ["Plusieurs fois par jour", "Une fois par jour", "Quelques fois par semaine", "Rarement", "Jamais"],
     "theme": "sucre_snacks", "ouvertures": ["plus", "base", None, None, None]},

    {"id": "Q18", "texte": "Que manges-tu quand tu as une petite faim entre les repas ?",
     "multiple": True,
     "options": [SNK_CHIPS, SNK_BONBONS, SNK_BARRES, SNK_FRUITS, SNK_LAITIERS, SNK_COQUE, SNK_TARTINE, SNK_RIEN],
     "theme": "sucre_snacks", "regle": regle_grignotage},

    {"id": "Q19", "texte": "À quelle fréquence manges-tu des plats tout prêts ou du fast-food ?",
     "aide": "Plats préparés du commerce, pizzas surgelées, nuggets, burgers, kebabs…",
     "options": ["Tous les jours", "3 à 4 fois par semaine", "1 à 2 fois par semaine",
                 "Moins d'une fois par semaine", "Jamais"],
     "theme": "sel_transformes", "ouvertures": ["plus", "base", None, None, None]},

    {"id": "Q20", "texte": "Est-ce que ton budget influence fortement la qualité de tes achats ?",
     "options": ["Oui, je mange mal car c'est moins cher", "Oui, mais j'essaie de choisir le meilleur",
                 "Un peu", "Non, pas du tout"],
     "theme": "budget", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q21", "texte": "Sais-tu lire les étiquettes nutritionnelles (Nutri-Score, etc.) ?",
     "options": ["Non, je ne regarde pas", "Je regarde sans comprendre", "Je comprends les bases", "J'analyse tout"],
     "theme": "etiquettes", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q22", "texte": "Ressens-tu des coups de barre l'après-midi ?",
     "options": ["Systématiquement", "Souvent", "Parfois", "Rarement"],
     "theme": "energie", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q23", "texte": "Comment évaluerais-tu ton niveau d'énergie global ?",
     "options": ["Très bas", "Bas", "Moyen", "Élevé"],
     "theme": "energie", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q24", "texte": "Consommes-tu des produits laitiers ou des alternatives enrichies en calcium ?",
     "options": ["Jamais", "Rarement", "Souvent", "Tous les jours"],
     "theme": "laitiers_graisses", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q25", "texte": "Manges-tu des graisses saines (avocat, huile d'olive, noix) ?",
     "options": ["Jamais", "Rarement", "Souvent", "Tous les jours"],
     "theme": "laitiers_graisses", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q26", "texte": "À quelle fréquence manges-tu des aliments considérés comme trop salés ?",
     "aide": "Chips, biscuits apéritif, charcuterie, plats industriels, sauces, sel ajouté dans l'assiette…",
     "options": ["Plusieurs fois par jour", "Une fois par jour", "Quelques fois par semaine", "Rarement ou jamais"],
     "theme": "sel_transformes", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q27", "texte": "Est-ce que tu manges des fruits et légumes de saison ?",
     "options": ["Je ne sais pas ce que c'est", "Rarement", "Souvent", "Toujours"],
     "theme": "saison", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q28", "texte": "Prends-tu des compléments alimentaires sans avis médical ?",
     "options": ["Oui, beaucoup", "Oui, un peu", "Rarement", "Jamais"],
     "theme": "complements", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q29", "texte": "Te sens-tu satisfait·e de ton alimentation actuelle ?",
     "options": ["Pas du tout", "Plutôt non", "Plutôt oui", "Tout à fait"],
     "theme": "plaisir", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q30", "texte": "As-tu de l'eau avec toi (gourde, bouteille) pendant tes cours, tes révisions ou tes séances de sport ?",
     "options": ["Jamais", "Rarement", "Souvent", "Toujours"],
     "theme": "hydratation", "ouvertures": ["plus", "base", None, None]},

    {"id": "Q31", "texte": "Comment est ton dîner en général ?",
     "options": ["Je saute souvent le dîner", "Très copieux ou pris très tard (après 22 h)",
                 "Normal, à une heure régulière", "Plutôt léger"],
     "theme": "rythme", "ouvertures": ["plus", "base", None, None]},
]

# Pour les questions à choix unique : pour chaque option, dans l'ordre,
# la phrase qui explique à l'étudiant pourquoi on lui propose le thème
# (None si l'option n'ouvre rien). Formulée sans jugement, après « Tu nous as dit que ».
RAISONS = {
    "Q1": ["tu ne prends jamais de petit-déjeuner", "tu prends rarement un petit-déjeuner", None, None],
    "Q2": ["tu ne prends rien ou seulement un café le matin", "ton petit-déjeuner est surtout sucré",
           "ton petit-déjeuner se limite à un produit laitier", "ton petit-déjeuner est uniquement salé",
           None, None],
    "Q3": ["tu bois moins d'un litre d'eau par jour", None, None, None],
    "Q4": ["tu bois des boissons sucrées plusieurs fois par jour", "tu bois une boisson sucrée chaque jour",
           None, None],
    "Q5": [None, None],
    "Q6": [None, None, "tu bois 3 à 4 cafés ou boissons énergisantes par jour",
           "tu bois plus de 4 cafés ou boissons énergisantes par jour"],
    "Q7": ["tu manges rarement des légumes", "tu manges des légumes une fois par jour", None, None],
    "Q8": ["tu manges rarement des fruits frais", "tu manges un fruit frais par jour", None, None],
    "Q9": ["tu manges peu de légumes", "tes légumes viennent surtout de plats tout prêts",
           None, None, None, None],
    "Q12": ["tu ne manges jamais de légumineuses", "tu manges rarement des légumineuses", None, None],
    "Q13": ["tu sautes un repas presque tous les jours", "tu sautes souvent des repas", None, None],
    "Q14": ["tu cuisines 0 à 2 repas maison par semaine", "tu cuisines 3 à 5 repas maison par semaine",
            None, None],
    "Q15": ["tu manges toujours devant un écran", "tu manges souvent devant un écran", None, None],
    "Q16": ["tu manges plutôt vite", "tu ne prends que parfois le temps de mâcher lentement", None, None],
    "Q17": ["tu manges des gâteaux ou des bonbons plusieurs fois par jour",
            "tu manges des gâteaux ou des bonbons chaque jour", None, None, None],
    "Q19": ["tu manges des plats tout prêts ou du fast-food tous les jours",
            "tu manges des plats tout prêts ou du fast-food 3 à 4 fois par semaine", None, None, None],
    "Q20": ["ton budget te pousse à choisir des produits moins équilibrés",
            "ton budget influence beaucoup tes achats", None, None],
    "Q21": ["tu ne regardes pas les étiquettes", "tu regardes les étiquettes sans toujours savoir les lire",
            None, None],
    "Q22": ["tu as un coup de barre presque tous les après-midi", "tu as souvent des coups de barre l'après-midi",
            None, None],
    "Q23": ["tu te sens très peu en énergie", "tu te sens plutôt peu en énergie", None, None],
    "Q24": ["tu ne consommes pas de produits laitiers ni d'alternatives enrichies en calcium",
            "tu consommes rarement des produits laitiers", None, None],
    "Q25": ["tu ne manges pas de graisses saines (huile d'olive, noix, avocat)",
            "tu manges rarement des graisses saines", None, None],
    "Q26": ["tu manges des aliments très salés plusieurs fois par jour",
            "tu manges des aliments très salés chaque jour", None, None],
    "Q27": ["la notion de produits de saison n'est pas encore claire pour toi",
            "tu manges rarement des fruits et légumes de saison", None, None],
    "Q28": ["tu prends beaucoup de compléments alimentaires sans avis médical",
            "tu prends quelques compléments alimentaires sans avis médical", None, None],
    "Q29": ["tu n'es pas du tout satisfait·e de ton alimentation", "tu n'es plutôt pas satisfait·e de ton alimentation",
            None, None],
    "Q30": ["tu n'as jamais d'eau avec toi en cours, en révision ou au sport",
            "tu as rarement de l'eau avec toi en cours, en révision ou au sport", None, None],
    "Q31": ["tu sautes souvent le dîner", "ton dîner est souvent copieux ou pris tard", None, None],
}

# =============================================================================
# 4. LOGIQUE
# =============================================================================
def est_posee(i: int, reponses: dict) -> bool:
    condition = QUESTIONS[i].get("condition")
    return condition is None or condition(reponses)


def suivante(i: int, reponses: dict) -> int:
    j = i + 1
    while j < len(QUESTIONS) and not est_posee(j, reponses):
        j += 1
    return j


def precedente(i: int, reponses: dict) -> int:
    j = i - 1
    while j >= 0 and not est_posee(j, reponses):
        j -= 1
    return j


def niveau_et_raison(q: dict, reponse):
    """Renvoie (niveau, raison) pour une réponse donnée."""
    if q.get("multiple"):
        return q["regle"](reponse)
    k = q["options"].index(reponse)
    return q["ouvertures"][k], RAISONS[q["id"]][k]


def themes_ouverts(reponses: dict):
    """Renvoie ({thème: "plus" ou "base"}, {thème: [raisons]}) pour les thèmes ouverts."""
    ouverts, raisons = {}, {}
    for i, q in enumerate(QUESTIONS):
        if q["id"] not in reponses or not est_posee(i, reponses):
            continue
        n, raison = niveau_et_raison(q, reponses[q["id"]])
        if n is None:
            continue
        if n == "plus" or q["theme"] not in ouverts:
            ouverts[q["theme"]] = n
        if raison and raison not in raisons.setdefault(q["theme"], []):
            raisons[q["theme"]].append(raison)
    return ouverts, raisons


def phrase_pourquoi(raisons: list) -> str:
    """« Tu nous as dit que A, que B et que C. »"""
    parties = [f"que {r}" for r in raisons]
    if len(parties) > 1:
        texte = ", ".join(parties[:-1]) + " et " + parties[-1]
    else:
        texte = parties[0]
    return f"Tu nous as dit {texte}."


def ordre_affichage(ouverts: dict) -> list:
    """Thèmes ouverts en "plus" d'abord, puis les autres, dans l'ordre des questions."""
    ordre_questions = list(dict.fromkeys(q["theme"] for q in QUESTIONS))
    return sorted(ouverts, key=lambda t: (ouverts[t] != "plus", ordre_questions.index(t)))


def en_texte(reponse) -> str:
    if reponse is None:
        return ""
    return SEPARATEUR.join(reponse) if isinstance(reponse, list) else reponse


def enregistrer(reponses: dict) -> None:
    nouveau = not os.path.exists(RESPONSES_FILE)
    with open(RESPONSES_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if nouveau:
            writer.writerow(["horodatage"] + [q["id"] for q in QUESTIONS])
        ligne = [datetime.now().isoformat(timespec="seconds")]
        for i, q in enumerate(QUESTIONS):
            ligne.append(en_texte(reponses.get(q["id"])) if est_posee(i, reponses) else "")
        writer.writerow(ligne)

# =============================================================================
# 5. ÉCRANS
# =============================================================================
if "etape" not in st.session_state:
    st.session_state.etape = -1          # -1 = accueil, len(QUESTIONS) = fin
    st.session_state.reponses = {}
    st.session_state.enregistre = False


def aller_a(etape: int) -> None:
    st.session_state.etape = etape


def repondre(i: int, reponse) -> None:
    st.session_state.reponses[QUESTIONS[i]["id"]] = reponse
    st.session_state.etape = suivante(i, st.session_state.reponses)


def recommencer() -> None:
    st.session_state.etape = -1
    st.session_state.reponses = {}
    st.session_state.enregistre = False


def ecran_accueil() -> None:
    st.title("🍎 NutriEtudiant")
    st.write(
        "Une trentaine de questions rapides sur tes habitudes alimentaires, une par écran (environ 5 minutes). "
        "À la fin, tu reçois des conseils concrets et des liens adaptés à tes réponses."
    )
    st.write("C'est **anonyme** et il n'y a ni note ni bonne ou mauvaise réponse : réponds simplement ce qui te ressemble.")
    st.button("Commencer", type="primary", on_click=aller_a, args=(0,), use_container_width=True)


def ecran_question(i: int) -> None:
    q = QUESTIONS[i]
    reponses = st.session_state.reponses
    posees = [j for j in range(len(QUESTIONS)) if est_posee(j, reponses)]
    position = posees.index(i)

    st.progress(position / len(posees))
    st.caption(f"Question {position + 1} sur {len(posees)}")
    st.subheader(q["texte"])
    if q.get("aide"):
        st.caption(q["aide"])

    if q.get("multiple"):
        st.write("*Plusieurs réponses possibles.*")
        deja = set(reponses.get(q["id"], []))
        coches = [o for j, o in enumerate(q["options"])
                  if st.checkbox(o, value=o in deja, key=f"{q['id']}_{j}")]
        if st.button("Suivant →", type="primary", use_container_width=True, key=f"{q['id']}_suivant"):
            if not coches:
                st.warning("Coche au moins une réponse.")
            else:
                repondre(i, coches)
                st.rerun()
    else:
        for option in q["options"]:
            st.button(option, key=f"{q['id']}_{option}", on_click=repondre, args=(i, option),
                      use_container_width=True)

    if i > 0:
        st.button("← Question précédente", on_click=aller_a, args=(precedente(i, reponses),))


def ecran_recommandations() -> None:
    reponses = st.session_state.reponses
    if not st.session_state.enregistre:
        enregistrer(reponses)
        st.session_state.enregistre = True

    st.progress(1.0)
    st.title("💡 Tes recommandations")

    ouverts, raisons = themes_ouverts(reponses)
    if not ouverts:
        st.write("Tes réponses suivent déjà les principaux repères. Pour aller plus loin :")
        ouverts = {"cuisine": "base"}
    else:
        st.write(
            "Voici des pistes sur les thèmes qui ressortent de tes réponses, "
            "avec des conseils simples et des liens fiables pour aller plus loin. "
            "Pour chaque thème, on t'explique pourquoi on te le propose."
        )

    for theme in ordre_affichage(ouverts):
        t = THEMES[theme]
        with st.container(border=True):
            st.subheader(t["titre"])
            if raisons.get(theme):
                st.info(f"💬 **Pourquoi ce thème ?** {phrase_pourquoi(raisons[theme])} {BUTS[theme]}")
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
        for q in QUESTIONS:
            compte = Counter()
            for l in lignes:
                valeur = l.get(q["id"], "")
                if valeur:
                    compte.update(valeur.split(SEPARATEUR) if q.get("multiple") else [valeur])
            with st.expander(f"{q['id']}. {q['texte']}"):
                for o in q["options"]:
                    st.write(f"{o} : {compte.get(o, 0)}")


espace_equipe()
etape = st.session_state.etape
if etape < 0:
    ecran_accueil()
elif etape < len(QUESTIONS):
    ecran_question(etape)
else:
    ecran_recommandations()
