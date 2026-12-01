from pathlib import Path

import customtkinter as ctk
from tkinter import filedialog
from exportation import Exportation
from Interface.formulaire import Formulaire
from Interface.jeu import FenetreJeu
from Interface.resultats import Resultats
from chargeur_donnees import ChargeurDonnees
from risk_calculator import CalculateurRisque
from graphiques import Graphiques

#Classe App, arrange et presente l'interface pratique.
class App (ctk.CTk):
    def __init__(self):
        super().__init__()

        #importation et nettoyage des données
        donnees = ChargeurDonnees("data/export.csv").charger()
        self.donnees = donnees
        self.calculateur = CalculateurRisque(donnees)
        self.graphiques = Graphiques(donnees)

        #condition initiales
        self.title("CartoCrime 1.0")
        self.geometry("1200x700")
        self.minsize(400, 300)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)


        # Chaque méthode crée la figure Matplotlib de son onglet.
        figures = {
            "Jour × heure": self.graphiques.carte_chaleur(),
            "Par heure": self.graphiques.par_heure(),
            "Par secteur": self.graphiques.par_secteur(),
            "Par lieu": self.graphiques.par_lieu(),
            "Par âge": self.graphiques.par_age(),
        }
        
        #Création des panneau formulaire et résultats
        self.left_panel = Formulaire(self, on_analyser=self.analyser)
        self.right_panel  = Resultats(self, figures)     
        self.left_panel.grid(row=0, column=0, sticky="ns", padx=15, pady=15)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=(0, 15), pady=15)
        self.bouton_export = ctk.CTkButton(
            self.left_panel, text="Exporter le rapport", state="disabled"
        )
        self.bouton_export.grid(column=0, padx=20, pady=10)

        self.fenetre_jeu = None
        self.bouton_jouer = ctk.CTkButton(
            self.left_panel, text="Jouer", command=self.ouvrir_jeu
        )
        self.bouton_jouer.grid(column=0, padx=20, pady=10)

        # Relie le curseur au bouton et applique la règle dès le démarrage.
        self.left_panel.on_heure_change = self.actualiser_bouton_jouer
        self.actualiser_bouton_jouer(int(self.left_panel.heure.get()))

    def actualiser_bouton_jouer(self, heure):
        # Le jeu est disponible de 6 h à 18 h inclusivement.
        etat = "normal" if 6 <= heure <= 18 else "disabled"
        self.bouton_jouer.configure(state=etat)

    def ouvrir_jeu(self):
        if self.fenetre_jeu is not None and self.fenetre_jeu.winfo_exists():
            self.fenetre_jeu.lift()
            return

        # Lit les choix au moment du clic et arrête si l'âge est invalide.
        parametres = self.left_panel.lire_scenario()
        if parametres is None:
            return

        dossier_photos = Path(__file__).resolve().parents[1] / "photos_secteurs"
        secteurs = self.donnees["secteur"].dropna().unique()
        self.fenetre_jeu = FenetreJeu(self, dossier_photos, secteurs, self.calculateur, parametres)

    #fonction d'analyse du scénario
    def analyser(self, scenario):
        try:
            resultat = self.calculateur.calculer_indice(scenario)
            top = self.calculateur.top_crimes(scenario)
            figure = self.graphiques.carte_chaleur(scenario)
            self.right_panel.afficher(resultat, top, figure)
            self.bouton_export.configure(
                state="normal",
                command=lambda: self.exporter_rapport(scenario, resultat, top)
            )
        except ValueError as e:
            print("Erreur :", e)

    def exporter_rapport(self, scenario, resultat, top):
        chemin = filedialog.asksaveasfilename(
            title="Enregistrer le rapport",
            initialfile="rapport_cartocrime.txt",
            defaultextension=".txt",
            filetypes=[("Fichier texte", "*.txt")]
        )
        if chemin:
            Exportation().exporter(chemin, scenario, resultat, top, self.donnees)