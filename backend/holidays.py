"""
Jours fériés et de célébration en République Démocratique du Congo (RDC).

Sert à déterminer automatiquement le paramètre `evenement` (1 un jour férié,
0 sinon), afin d'appliquer le coefficient « événement particulier » sans saisie
manuelle.

On ne couvre que les fêtes à **date fixe** (les plus prévisibles). La liste est
facilement ajustable ci-dessous.
"""

from datetime import date


# (mois, jour) -> nom du jour férié en RDC.
JOURS_FERIES_RDC = {
    (1, 1): "Nouvel An",
    (1, 4): "Journée des Martyrs de l'Indépendance",
    (1, 16): "Journée des Héros nationaux (L.-D. Kabila)",
    (1, 17): "Journée des Héros nationaux (P. Lumumba)",
    (5, 1): "Fête du Travail",
    (5, 17): "Journée de la Libération",
    (6, 30): "Fête de l'Indépendance",
    (8, 1): "Fête des Parents",
    (12, 25): "Noël",
}


def holiday_name(d=None):
    """Nom du jour férié pour la date donnée, ou None si ce n'est pas un férié."""
    if d is None:
        d = date.today()
    return JOURS_FERIES_RDC.get((d.month, d.day))


def is_holiday(d=None):
    """True si la date est un jour férié en RDC."""
    return holiday_name(d) is not None


def get_evenement(d=None):
    """1 si jour férié / célébration, 0 sinon (valeur attendue par le modèle)."""
    return 1 if is_holiday(d) else 0
