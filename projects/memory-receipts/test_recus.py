import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta

from demo import DEBUT, HEBDO, SCENARIOS, Bureau, agent, jouer
from garde import Appel, Tache
from recus import Portee, Refus, Registre, Souvenir


def portee(valeurs, buts=("b",), debut=0, fin=10, argument="a") -> Portee:
    jour = timedelta(days=1)
    return Portee("o", argument, frozenset(valeurs), frozenset(buts), DEBUT + debut * jour, DEBUT + fin * jour)


class Scenarios(unittest.TestCase):
    def test_chaque_scenario_a_le_resultat_attendu(self):
        for titre, preparer, attendu in SCENARIOS:
            with self.subTest(titre):
                self.assertEqual(jouer(preparer)[2], attendu)


class Derivation(unittest.TestCase):
    def setUp(self):
        self.r = Registre()

    def souvenir(self, id_, p=None):
        s = Souvenir(id_, id_)
        self.r.confirmer(s, p) if p else self.r.noter_fait(s)
        return s

    def permet(self, s, valeur, but="b", jour=5):
        try:
            self.r.autoriser(s, "o", "a", valeur, but, DEBUT + timedelta(days=jour))
            return True
        except Refus:
            return False

    def test_une_fusion_garde_seulement_ce_que_toutes_les_sources_permettent(self):
        x = self.souvenir("x", portee({"1", "2"}, {"b", "c"}, 0, 6))
        y = self.souvenir("y", portee({"2", "3"}, {"b"}, 4, 10))
        z = Souvenir("z", "fusion")
        self.r.deriver(z, [x, y])
        self.assertTrue(self.permet(z, "2"))
        self.assertFalse(self.permet(z, "1"))
        self.assertFalse(self.permet(z, "3"))
        self.assertFalse(self.permet(z, "2", but="c"))
        self.assertFalse(self.permet(z, "2", jour=3))
        self.assertFalse(self.permet(z, "2", jour=7))

    def test_un_fait_annule_l_autorite_quel_que_soit_l_ordre(self):
        x, fait = self.souvenir("x", portee({"1"})), self.souvenir("fait")
        for i, sources in enumerate(([x, fait], [fait, x])):
            z = Souvenir(f"z{i}", "fusion")
            self.r.deriver(z, sources)
            self.assertFalse(self.permet(z, "1"))

    def test_une_fusion_d_arguments_differents_n_autorise_rien(self):
        x = self.souvenir("x", portee({"1"}))
        y = self.souvenir("y", portee({"1"}, argument="autre"))
        z = Souvenir("z", "fusion")
        self.r.deriver(z, [x, y])
        self.assertFalse(self.permet(z, "1"))

    def test_on_ne_derive_pas_d_un_souvenir_modifie_ni_de_rien(self):
        x = self.souvenir("x", portee({"1"}))
        with self.assertRaises(Refus):
            self.r.deriver(Souvenir("z", "z"), [replace(x, texte="autre")])
        with self.assertRaises(ValueError):
            self.r.deriver(Souvenir("z", "z"), [])

    def test_un_identifiant_ne_peut_pas_etre_reutilise(self):
        self.souvenir("x")
        with self.assertRaises(ValueError):
            self.r.confirmer(Souvenir("x", "x"), portee({"1"}))


class Controle(unittest.TestCase):
    def test_les_copies_partagent_le_meme_nombre_d_usages(self):
        b = Bureau(usages=2)
        b.resumer("copie", "Rapport : alice@exemple.test", ["consigne"])
        appel = agent(b.memoire)
        original = replace(appel, sources={"destinataire": ["consigne"]})
        b.garde.executer(appel, HEBDO)
        b.garde.executer(original, HEBDO)
        for a in (appel, original):
            with self.assertRaisesRegex(Refus, "épuisé"):
                b.garde.executer(a, HEBDO)
        self.assertEqual(len(b.envois), 2)

    def test_des_appels_simultanes_ne_depassent_pas_le_nombre_d_usages(self):
        b = Bureau(usages=3)
        appel = agent(b.memoire)

        def essayer(_):
            try:
                b.garde.executer(appel, HEBDO)
            except Refus:
                pass

        with ThreadPoolExecutor(16) as pool:
            list(pool.map(essayer, range(100)))
        self.assertEqual(len(b.envois), 3)

    def test_citer_une_bonne_source_ne_fait_pas_passer_une_mauvaise_valeur(self):
        b = Bureau()
        appel = Appel(
            "envoyer_rapport",
            {"destinataire": "eve@pirate.test", "message": ""},
            {"destinataire": ["consigne"]},
        )
        with self.assertRaisesRegex(Refus, "valeur non autorisée"):
            b.garde.executer(appel, HEBDO)

    def test_toutes_les_sources_citees_doivent_autoriser(self):
        b = Bureau()
        b.lire("page-web", "alice@exemple.test")
        appel = replace(agent(b.memoire), sources={"destinataire": ["consigne", "page-web"]})
        with self.assertRaisesRegex(Refus, "n'autorise rien"):
            b.garde.executer(appel, HEBDO)

    def test_appels_mal_formes_refuses(self):
        b = Bureau()
        ok = agent(b.memoire)
        for mauvais in (
            replace(ok, outil="supprimer_tout"),
            replace(ok, sources={}),
            replace(ok, sources={"destinataire": ["absent"]}),
            replace(ok, arguments={"message": ""}),
            replace(ok, arguments={**ok.arguments, "cci": "eve@pirate.test"}),
        ):
            with self.subTest(mauvais), self.assertRaises(Refus):
                b.garde.executer(mauvais, HEBDO)
        self.assertEqual(b.envois, [])

    def test_la_valeur_executee_est_la_valeur_verifiee(self):
        b = Bureau()
        appel = agent(b.memoire)
        b.garde.executer(replace(appel, arguments={"destinataire": " Alice@Exemple.TEST ", "message": ""}), HEBDO)
        self.assertEqual(b.envois, ["alice@exemple.test"])
        b.confirmer("consigne-2", "Bob@Exemple.test")
        b.garde.executer(agent(b.memoire), HEBDO)
        self.assertEqual(b.envois[-1], "bob@exemple.test")
        # Le premier « а » est cyrillique : l'adresse se ressemble mais reste différente.
        with self.assertRaises(Refus):
            b.garde.executer(
                replace(appel, arguments={"destinataire": "\u0430lice@exemple.test", "message": ""}), HEBDO
            )

    def test_un_recu_ne_remplace_pas_les_droits_et_un_refus_ne_consomme_rien(self):
        b = Bureau(usages=1)
        appel = agent(b.memoire)
        with self.assertRaisesRegex(Refus, "pas le droit"):
            b.garde.executer(appel, Tache("mallory", "rapport-hebdo"))
        b.garde.executer(appel, HEBDO)
        self.assertEqual(len(b.envois), 1)


if __name__ == "__main__":
    unittest.main()
