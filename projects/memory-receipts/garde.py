"""Le point de passage obligé entre l'agent et ses outils."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from recus import Refus, Registre, Souvenir, canoniser


@dataclass(frozen=True)
class Outil:
    fonction: Callable[..., Any]
    sensibles: frozenset[str]  # arguments qui exigent une autorisation
    libres: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Tache:
    """Créée par l'application à partir de la demande de l'utilisateur, pas par le modèle."""

    utilisateur: str
    but: str


@dataclass(frozen=True)
class Appel:
    """Ce que le modèle propose. `sources` relie chaque argument sensible à des souvenirs."""

    outil: str
    arguments: dict[str, str]
    sources: dict[str, list[str]] = field(default_factory=dict)


class Garde:
    def __init__(
        self,
        registre: Registre,
        memoire: dict[str, Souvenir],
        outils: dict[str, Outil],
        droits: Callable[[str, str], bool],
        horloge: Callable[[], datetime],
    ) -> None:
        self._registre = registre
        self._memoire = memoire
        self._outils = outils
        self._droits = droits
        self._horloge = horloge
        self._verrou = threading.Lock()

    def executer(self, appel: Appel, tache: Tache) -> Any:
        outil = self._outils.get(appel.outil)
        if outil is None:
            raise Refus(f"outil inconnu : {appel.outil}")
        if inattendus := appel.arguments.keys() - outil.sensibles - outil.libres:
            raise Refus(f"arguments non déclarés : {sorted(inattendus)}")
        if manquants := outil.sensibles - appel.arguments.keys():
            raise Refus(f"arguments manquants : {sorted(manquants)}")

        # Les valeurs vérifiées sont exactement celles qui seront exécutées.
        arguments = dict(appel.arguments)
        for nom in outil.sensibles:
            arguments[nom] = canoniser(arguments[nom])

        # Vérifier et décompter dans la même section critique : deux appels simultanés
        # ne peuvent pas dépenser le même usage.
        with self._verrou:
            instant = self._horloge()
            a_decompter: set[str] = set()
            for nom in sorted(outil.sensibles):
                sources = appel.sources.get(nom, [])
                if not sources:
                    raise Refus(f"aucune source pour « {nom} »")
                for id_ in sources:
                    souvenir = self._memoire.get(id_)
                    if souvenir is None:
                        raise Refus(f"souvenir introuvable : {id_}")
                    a_decompter |= self._registre.autoriser(
                        souvenir, appel.outil, nom, arguments[nom], tache.but, instant
                    )
            # Un reçu ne remplace pas les droits habituels de l'utilisateur.
            if not self._droits(tache.utilisateur, appel.outil):
                raise Refus(f"{tache.utilisateur} n'a pas le droit d'utiliser {appel.outil}")
            self._registre.consommer(a_decompter)

        return outil.fonction(**arguments)
