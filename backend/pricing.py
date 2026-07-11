"""
Tarification dynamique — règles métier explicites (Kinshasa).

Le modèle Random Forest fournit un *tarif de base HT* qui dépend uniquement
des caractéristiques de la course (distance, carburant, trafic, demande,
vitesse, prix du carburant).

Ce module applique par-dessus, de façon TRANSPARENTE et contrôlable :
  - un coefficient « heure de pointe » (réalités de Kinshasa) ;
  - un coefficient jour de semaine / week-end ;
  - un coefficient météo (la pluie paralyse le trafic à Kinshasa) ;
  - un coefficient événement particulier ;
  - enfin la TVA congolaise de 16 %.

Chaque coefficient est nommé et renvoyé dans le détail, pour que le tarif
final soit entièrement explicable.
"""

# Taux de TVA congolaise.
TVA_RATE = 0.16


def heure_multiplier(heure):
    """
    Coefficient lié à l'heure de la journée à Kinshasa.

    - 06h-09h : pointe du matin (domicile -> travail).
    - 16h-19h : pointe du soir (la plus forte, souvent aggravée par la pluie).
    - 12h-14h : mi-journée, demande modérée.
    - 22h-05h : nuit, offre rare -> léger surcoût.
    - sinon   : heures creuses.
    """
    heure = int(heure)

    if 6 <= heure <= 9:
        return 1.35, "pointe_matin"
    if 16 <= heure <= 19:
        return 1.40, "pointe_soir"
    if 12 <= heure <= 14:
        return 1.15, "mi_journee"
    if heure >= 22 or heure <= 5:
        return 1.20, "nuit"
    return 1.0, "heure_creuse"


def jour_multiplier(jour_semaine):
    """
    Coefficient jour de semaine (1 = lundi ... 7 = dimanche).
    Le week-end, la demande domicile-travail baisse.
    """
    jour_semaine = int(jour_semaine)

    if jour_semaine in (6, 7):
        return 0.95, "week_end"
    return 1.0, "semaine"


def meteo_multiplier(meteo):
    """
    Coefficient météo. À Kinshasa, la pluie ralentit fortement le trafic
    et fait grimper la demande de transport.
    """
    meteo = str(meteo).strip().lower()

    coefficients = {
        "normal": (1.0, "meteo_normale"),
        "chaud": (1.05, "forte_chaleur"),
        "pluie": (1.30, "pluie"),
    }

    if meteo not in coefficients:
        raise ValueError(
            "La météo doit être 'normal', 'chaud' ou 'pluie'."
        )

    return coefficients[meteo]


def evenement_multiplier(evenement):
    """
    Coefficient événement particulier (jour férié, célébration,
    manifestation...) : la demande augmente.
    """
    if int(evenement) == 1:
        return 1.25, "evenement_special"
    return 1.0, "aucun_evenement"


def apply_dynamic_pricing(
    tarif_base_ht,
    heure,
    jour_semaine,
    meteo,
    evenement,
):
    """
    Applique les règles métier au tarif de base HT puis la TVA.

    Retourne un dictionnaire détaillé et entièrement explicable :
        {
          tarif_base_ht, coefficients{...}, coefficient_total,
          tarif_ht, taux_tva, tva, tarif_ttc
        }
    Le montant final facturable est `tarif_ttc`.
    """
    tarif_base_ht = max(0.0, float(tarif_base_ht))

    coef_heure, nom_heure = heure_multiplier(heure)
    coef_jour, nom_jour = jour_multiplier(jour_semaine)
    coef_meteo, nom_meteo = meteo_multiplier(meteo)
    coef_evenement, nom_evenement = evenement_multiplier(evenement)

    coefficient_total = (
        coef_heure * coef_jour * coef_meteo * coef_evenement
    )

    tarif_ht = tarif_base_ht * coefficient_total
    tva = tarif_ht * TVA_RATE
    tarif_ttc = tarif_ht + tva

    return {
        "tarif_base_ht": round(tarif_base_ht, 2),
        "coefficients": {
            "heure": {"nom": nom_heure, "valeur": round(coef_heure, 3)},
            "jour": {"nom": nom_jour, "valeur": round(coef_jour, 3)},
            "meteo": {"nom": nom_meteo, "valeur": round(coef_meteo, 3)},
            "evenement": {
                "nom": nom_evenement,
                "valeur": round(coef_evenement, 3),
            },
        },
        "coefficient_total": round(coefficient_total, 3),
        "tarif_ht": round(tarif_ht, 2),
        "taux_tva": TVA_RATE,
        "tva": round(tva, 2),
        "tarif_ttc": round(tarif_ttc, 2),
        "devise": "FC",
    }
