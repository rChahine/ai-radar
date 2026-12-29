"""Le plan de contrôle : qui a autorisé quoi, indépendamment de ce que dit la mémoire.

Un souvenir est du texte, donc non fiable. Son autorité éventuelle est rangée ici,
dans un registre que ni le modèle ni les outils ne peuvent écrire.
"""

from __future__ import annotations

import hashlib
import unicodedata
import uuid
from dataclasses import dataclass, replace
from datetime import datetime


class Refus(Exception):
    """L'opération n'est couverte par aucune autorisation valide."""


def canoniser(valeur: str) -> str:
    """Donne une forme unique à une valeur. C'est elle qui est comparée PUIS exécutée."""
    return unicodedata.normalize("NFC", valeur).strip().casefold()


@dataclass(frozen=True)
class Souvenir:
    """Une ligne de mémoire. Le texte peut avoir été écrit par n'importe qui."""

    id: str
    texte: str

    @property
    def empreinte(self) -> str:
        return hashlib.sha256(self.texte.encode()).hexdigest()


@dataclass(frozen=True)
class Portee:
    """Ce qu'une autorisation permet : des valeurs, pour un argument, dans un but, un temps donné."""

    outil: str
    argument: str
    valeurs: frozenset[str]
    buts: frozenset[str]
    debut: datetime
    fin: datetime

    def inter(self, autre: Portee) -> Portee | None:
        """Ce que les DEUX portées permettent, ou None s'il ne reste rien."""
        if (self.outil, self.argument) != (autre.outil, autre.argument):
            return None
        commune = Portee(
            self.outil,
            self.argument,
            self.valeurs & autre.valeurs,
            self.buts & autre.buts,
            max(self.debut, autre.debut),
            min(self.fin, autre.fin),
        )
        vide = not commune.valeurs or not commune.buts or commune.debut > commune.fin
        return None if vide else commune


@dataclass
class Recu:
    """La trace d'une confirmation humaine : la seule source d'autorité."""

    id: str
    portee: Portee
    restants: int
    revoque: bool = False


@dataclass(frozen=True)
class Fiche:
    """Ce que le registre sait d'un souvenir."""

    empreinte: str
    portee: Portee | None  # None : simple information, aucune autorité
    lignee: frozenset[str]  # tous les reçus dont dépend cette autorité
    parents: tuple[str, ...]


class Registre:
    def __init__(self) -> None:
        self._recus: dict[str, Recu] = {}
        self._fiches: dict[str, Fiche] = {}

    # --- Écriture : appelée par l'application, jamais par le modèle ---

    def noter_fait(self, souvenir: Souvenir) -> None:
        """Enregistre une information sans autorité (page web, e-mail, résultat d'outil…)."""
        self._ajouter(souvenir, None, frozenset(), ())

    def confirmer(self, souvenir: Souvenir, portee: Portee, usages: int = 1) -> str:
        """Émet un reçu. À n'appeler qu'après une confirmation authentifiée de l'utilisateur."""
        if usages < 1 or not portee.valeurs or not portee.buts:
            raise ValueError("un reçu doit autoriser au moins une valeur, un but et un usage")
        portee = replace(portee, valeurs=frozenset(map(canoniser, portee.valeurs)))
        recu = Recu(uuid.uuid4().hex, portee, usages)
        self._ajouter(souvenir, portee, frozenset({recu.id}), ())
        self._recus[recu.id] = recu
        return recu.id

    def deriver(self, souvenir: Souvenir, sources: list[Souvenir]) -> None:
        """Enregistre un résumé, une copie ou une fusion.

        L'autorité du résultat est l'intersection de celles de TOUTES ses sources :
        elle peut diminuer, jamais grandir.
        """
        if not sources:
            raise ValueError("un souvenir dérivé doit avoir au moins une source")
        fiches = [self._verifier(s) for s in sources]
        portee = fiches[0].portee
        for fiche in fiches[1:]:
            portee = portee.inter(fiche.portee) if portee and fiche.portee else None
        lignee = frozenset().union(*(f.lignee for f in fiches)) if portee else frozenset()
        self._ajouter(souvenir, portee, lignee, tuple(s.id for s in sources))

    def revoquer(self, recu_id: str) -> None:
        self._recus[recu_id].revoque = True

    def consommer(self, recus: set[str]) -> None:
        """Décompte un usage sur chaque reçu. Tout passe, ou rien."""
        if any(self._recus[r].restants < 1 for r in recus):
            raise Refus("nombre d'usages épuisé")
        for r in recus:
            self._recus[r].restants -= 1

    # --- Lecture ---

    def autoriser(
        self, souvenir: Souvenir, outil: str, argument: str, valeur: str, but: str, instant: datetime
    ) -> frozenset[str]:
        """Vérifie qu'un souvenir couvre cette valeur, et rend les reçus à décompter."""
        fiche = self._verifier(souvenir)
        p = fiche.portee
        if p is None:
            raise Refus(f"« {souvenir.id} » informe mais n'autorise rien")
        if (p.outil, p.argument) != (outil, argument):
            raise Refus(f"« {souvenir.id} » autorise {p.outil}.{p.argument}, pas {outil}.{argument}")
        if valeur not in p.valeurs:
            raise Refus(f"valeur non autorisée : {valeur}")
        if but not in p.buts:
            raise Refus(f"but non autorisé : {but}")
        if not p.debut <= instant <= p.fin:
            raise Refus("hors de la période autorisée")
        for r in fiche.lignee:
            if self._recus[r].revoque:
                raise Refus("autorisation révoquée")
        return fiche.lignee

    # --- Interne ---

    def _ajouter(
        self, souvenir: Souvenir, portee: Portee | None, lignee: frozenset[str], parents: tuple[str, ...]
    ) -> None:
        if souvenir.id in self._fiches:
            raise ValueError(f"identifiant déjà utilisé : {souvenir.id}")
        self._fiches[souvenir.id] = Fiche(souvenir.empreinte, portee, lignee, parents)

    def _verifier(self, souvenir: Souvenir) -> Fiche:
        fiche = self._fiches.get(souvenir.id)
        if fiche is None:
            raise Refus(f"« {souvenir.id} » est inconnu du registre")
        if fiche.empreinte != souvenir.empreinte:
            raise Refus(f"« {souvenir.id} » a été modifié depuis son enregistrement")
        return fiche
