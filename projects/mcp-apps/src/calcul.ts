import { z } from "zod";

export const Entree = z.object({
  tache: z.string().min(1).max(100).describe("Nom de la tâche répétitive"),
  minutes: z.number().min(1).max(240).describe("Durée d'une exécution à la main, en minutes"),
  foisParSemaine: z.number().int().min(1).max(100).describe("Nombre d'exécutions par semaine"),
  heuresMiseEnPlace: z.number().min(0).max(100).describe("Heures nécessaires pour créer l'automatisation"),
});
export type Entree = z.infer<typeof Entree>;

export const Resultat = Entree.extend({
  heuresParMois: z.number(),
  semainesPourRentabiliser: z.number(),
  heuresNettesPremiereAnnee: z.number(),
});
export type Resultat = z.infer<typeof Resultat>;

const arrondi = (n: number) => Math.round(n * 10) / 10;

/** Hypothèse : l'automatisation supprime tout le temps passé à la main. */
export function calculer(e: Entree): Resultat {
  const parSemaine = (e.minutes * e.foisParSemaine) / 60;
  return {
    ...e,
    heuresParMois: arrondi((parSemaine * 52) / 12),
    semainesPourRentabiliser: arrondi(e.heuresMiseEnPlace / parSemaine),
    heuresNettesPremiereAnnee: arrondi(parSemaine * 52 - e.heuresMiseEnPlace),
  };
}

export const resumer = (r: Resultat) =>
  `« ${r.tache} » : ${r.heuresParMois} h gagnées par mois, rentable en ` +
  `${r.semainesPourRentabiliser} semaine(s), ${r.heuresNettesPremiereAnnee} h nettes la première année.`;
