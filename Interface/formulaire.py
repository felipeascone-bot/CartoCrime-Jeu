import customtkinter as ctk
from constantes import SECTEURS, JOURS, SEXES

#Classe gérant l'entrée de données, (Tout le panneau de gauche)
class Formulaire(ctk.CTkFrame):

    #Initialisation des éléments de base
    def __init__(self, master, on_analyser):
        super().__init__(master, corner_radius=15)
        # On garde la prochaine rangée libre et la fonction qui lance l’analyse.
        self.rangee = 2
        self.on_analyser = on_analyser
        # L'application pourra réagir aux changements d'heure.
        self.on_heure_change = None

        #Création des champs d'entrées
        ctk.CTkLabel(self, text="Scénario",  font = ("Segoe UI", 20, "bold")).grid(row = 1, column = 0, pady =(10, 0) )
        # On lit l’âge au clavier et le sexe avec les deux boutons.
        self.age = self._ajouter_champ("Âge", ctk.CTkEntry(self, placeholder_text="ex: 19"))
        self.sexe = self._ajouter_champ("Sexe", ctk.CTkSegmentedButton(self, values=list(SEXES.keys())))
        self.sexe.set("Femme")
        # Les jours et les secteurs viennent des listes communes au projet.
        self.jour = self._ajouter_champ("Jour", ctk.CTkOptionMenu(self, values=JOURS))
        self.secteur = self._ajouter_champ("Secteur", ctk.CTkOptionMenu(self, values=SECTEURS))
        
        #Label de l'entrée de l'heure
        self.label_heure = ctk.CTkLabel(self, text="Heure: 17h")
        self.label_heure.grid(row=self.rangee, column = 0, sticky = "w", padx = 20)
        self.rangee += 2

        #Slider de l'entrée de l'heure
        self.heure = ctk.CTkSlider(self, from_=0, to=23, number_of_steps=23, command=self._maj_heure)
        # On place le curseur à 17 h pour correspondre à l’heure affichée au départ.
        self.heure.set(17)
        self.heure.grid(row=self.rangee, column=0, sticky="ew", padx=20, pady=(0, 10))
        self.rangee += 2

        #Bouton d'erreur
        self.erreur = ctk.CTkLabel(self, text="", text_color="#e74c3c")
        self.erreur.grid(row=98, column=0, padx=20)

        # Analyser passe par _clic pour vérifier les choix du formulaire.
        ctk.CTkButton(self, text="Analyser", height=40, font=("Segoe UI", 15, "bold"), command=self._clic).grid(row=self.rangee, column=0, sticky="ew", padx=20, pady=(5, 20))

    #mise a jour de l'heure afficher lorsque glisse le slider.
    def _maj_heure(self, valeur):
        self.label_heure.configure(text=f"Heure : {int(valeur)}h")
        # Quand l’heure change, l’application peut activer ou désactiver le bouton Jouer.
        if self.on_heure_change is not None:
            self.on_heure_change(int(valeur))

    #Bouton d'entrée des paramètres
    def lire_scenario(self):
        #Validation des paramètres
        # Le joueur doit entrer un âge entier entre 1 et 100.
        try:
            age = int(self.age.get())
            if not 1 <= age <= 100:
                raise ValueError
        except ValueError:
            # On affiche l’erreur sous les champs et on arrête la lecture du scénario.
            self.erreur.configure(text="Âge invalide (entre 1 et 100)")
            return
        # Une saisie valide efface le message d’erreur précédent.
        self.erreur.configure(text="")


        #Construire le scénario puis le rendre accessible à app.py
        # Le calculateur utilise le numéro du jour et le code du sexe.
        scenario = {
            "secteur": self.secteur.get(),        # "Hollywood"
            "jour_semaine":JOURS.index(self.jour.get()),      # "Lundi -> 0"
            "heure": int(self.heure.get()),       # 17
            "age": age,                           # 19
            "sexe": SEXES[self.sexe.get()],       # "F"
        }

        # Retourne les choix du joueur.
        return scenario

    def _clic(self):
        # Au clic sur Analyser, lit les choix puis lance l'analyse.
        scenario = self.lire_scenario()
        # On lance l’analyse seulement si le formulaire a retourné un scénario.
        if scenario is not None:
            self.on_analyser(scenario)

    #fonctions pour afficher les champs
    def _ajouter_champ(self, titre, widget):
        #Place un label + son widget sur les 2 prochaines rangées, et retourne le widget.
        ctk.CTkLabel(self, text=titre).grid(row=self.rangee, column=0, sticky="w", padx=20)
        widget.grid(row=self.rangee + 1, column=0, sticky="ew", padx=20, pady=(0, 10))
        # On avance de deux rangées pour laisser la place au prochain champ.
        self.rangee += 2
        return widget
