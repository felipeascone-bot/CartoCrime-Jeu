from math import ceil
from pathlib import Path
from random import choice
from time import monotonic
import customtkinter as ctk
from PIL import Image, ImageOps
import csv
from constantes import JOURS, SEXES
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class FenetreJeu(ctk.CTkToplevel):
    """Affiche les deux photos d'un secteur pendant une manche."""

    def __init__(self, parent, dossier_photos, secteurs, calculateur, parametres):
        super().__init__(parent)
        self.title("CartoCrimeGuesser")
        self.geometry("780x540")
        self.minsize(780, 540)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.fermer)

        self.parametres = parametres
        self.calculateur = calculateur
        self.dossier_photos = Path(dossier_photos)
        self.secteurs = secteurs
        self.photos = []
        self.rappel = None
        self.score = 0

        self.etat = ctk.CTkLabel(self, text="")
        self.etat.pack(pady=(12, 4))
        self.vue = ctk.CTkLabel(self, text="")
        self.vue.pack(expand=True)

        navigation = ctk.CTkFrame(self, fg_color="transparent")
        self.navigation = navigation
        # Le bouton apparaît une fois la réponse révélée.
        self.bouton_carte = ctk.CTkButton(
                    self.navigation,
                    text="Voir la carte de chaleur",
                    command=self.ouvrir_carte_manche,
                )
        self.precedent = ctk.CTkButton(
            navigation, text="Précédent", command=lambda: self.afficher_photo(0)
        )
        self.precedent.pack(side="left", padx=8)
        self.suivant = ctk.CTkButton(
            navigation, text="Suivant", command=lambda: self.afficher_photo(1)
        )
        self.suivant.pack(side="left", padx=8)

        # Mémorise les secteurs joués et prépare le bouton de fin de manche.
        self.secteurs_joues = set()
        self.panneau_resultat = None
        self.bouton_manche = ctk.CTkButton(
            self, text="Manche suivante", command=self.manche_suivante
        )

        # Le joueur choisit son mode avant le départ du chrono.
        self.menu_mode = ctk.CTkFrame(self)
        self.menu_mode.place(relx=0.5, rely=0.5, anchor="center")

        self.selecteur_mode = ctk.CTkSegmentedButton(
            self.menu_mode, values=["Facile", "Difficile"]
        )
        self.selecteur_mode.set("Facile")
        self.selecteur_mode.pack(padx=24, pady=12)

        ctk.CTkButton(
            self.menu_mode, text="Commencer", command=self.commencer_partie
        ).pack(pady=(0, 12))

        # Ouvre le classement depuis le menu de départ.
        ctk.CTkButton(
            self.menu_mode,
            text="Classement",
            command=self.afficher_classement,
        ).pack(pady=(0, 12))

    def commencer_partie(self):
        # Garde le mode choisi pour toute la partie.
        self.mode = self.selecteur_mode.get()
        self.menu_mode.destroy()
        self.navigation.pack(pady=12)
        self.demarrer()

    def trouver_paires(self):
        paires = {}
        suffixes = {".png", ".jpg", ".jpeg"}
        for secteur in self.secteurs:
            dossier = self.dossier_photos / secteur
            if not dossier.is_dir():
                continue
            fichiers = {}
            for photo in sorted(dossier.iterdir()):
                if photo.is_file() and photo.suffix.lower() in suffixes:
                    fichiers.setdefault(photo.stem, photo)
            if "1" in fichiers and "2" in fichiers:
                paires[secteur] = (fichiers["1"], fichiers["2"])
        return paires

    def demarrer(self):
        try:
            paires = self.trouver_paires()
            if not paires:
                self.terminer("Ajoute les photos 1 et 2 dans un dossier de secteur.")
                return

            # Tire un secteur différent à chaque manche.
            disponibles = sorted(set(paires) - self.secteurs_joues)
            self.secteur = choice(disponibles)
            self.secteurs_joues.add(self.secteur)
            for chemin in paires[self.secteur]:
                with Image.open(chemin) as fichier:
                    photo = ImageOps.exif_transpose(fichier)
                    photo.thumbnail((720, 400))
                    self.photos.append(ctk.CTkImage(photo, size=photo.size))
        except OSError:
            self.terminer("Impossible de lire les photos du secteur.")
            return

        # Copie les choix du joueur et remplace le secteur par celui tiré.
        self.scenario = {**self.parametres, "secteur": self.secteur}

        # Réutilise le calculateur de CartoCrime pour obtenir la réponse.
        self.resultat = self.calculateur.calculer_indice(self.scenario)

        # Affiche la réponse dans le terminal pour vérifier le calcul.
        print(self.secteur, self.resultat.indice, self.resultat.categorie)

        self.afficher_photo(0)
        self.fin = monotonic() + 60
        if self.mode == "Facile":
            self.afficher_choix_faciles()
        else:
            self.afficher_choix_difficile()
            self.actualiser_chrono()
        
    def afficher_photo(self, numero):
        self.vue.configure(image=self.photos[numero], text="")
        self.precedent.configure(state="normal" if numero == 1 else "disabled")
        self.suivant.configure(state="normal" if numero == 0 else "disabled")

    def actualiser_chrono(self):
        self.rappel = None
        secondes = ceil(self.fin - monotonic())
        if secondes <= 0:
            # Ferme les contrôles du mode utilisé quand le temps expire.
            if self.mode == "Facile":
                self.choix_faciles.destroy()
            else:
                self.choix_difficile.destroy()
            self.precedent.configure(state="disabled")
            self.suivant.configure(state="disabled")
            self.etat.configure(text="")
            self.afficher_resultat("Temps écoulé !", 0)
            return
                
        # Retrouve les noms affichés dans le formulaire, comme « Lundi » et « Femme ».
        jour = JOURS[self.scenario["jour_semaine"]]
        sexe = next(nom for nom, code in SEXES.items() if code == self.scenario["sexe"])

        # Affiche le numéro de manche, le chrono et les paramètres du joueur.
        self.etat.configure(
            text=f"Manche {len(self.secteurs_joues)}/3 · {secondes} s\n"
                 f"{sexe} · {self.scenario['age']} ans · {jour} à {self.scenario['heure']} h"
        )
        self.rappel = self.after(200, self.actualiser_chrono)

    def afficher_choix_difficile(self):
        # Regroupe les contrôles du mode difficile pour les masquer en fin de manche.
        self.choix_difficile = ctk.CTkFrame(self)
        self.choix_difficile.pack(pady=8)

        # Le joueur entre l’indice CartoCrime qu’il pense avoir trouvé.
        self.saisie_indice = ctk.CTkEntry(
            self.choix_difficile,
            placeholder_text="Ton indice (ex. 1,08)",
            width=320,
            height=48,
            font=ctk.CTkFont(size=22),
        )
        self.saisie_indice.pack(padx=12, pady=8)

        # Entrée valide la réponse comme le bouton Valider.
        self.saisie_indice.bind("<Return>", lambda event: self.verifier_indice())
        self.saisie_indice.focus_set()
        # Le clic appelle la méthode qui vérifie la saisie du joueur.
        bouton = ctk.CTkButton(
            self.choix_difficile,
            text="Valider",
            command=self.verifier_indice,
        )
        bouton.pack(pady=4)

        self.message_indice = ctk.CTkLabel(self.choix_difficile, text="")
        # Réserve la place du champ de réponse avant de placer la photo.
        self.choix_difficile.pack(side="bottom", before=self.vue, pady=8)

    def verifier_indice(self):
        # Convertit les deux écritures possibles en nombre décimal.
        texte = self.saisie_indice.get().strip().replace(",", ".")
        try:
            estimation = float(texte)
        except ValueError:
            self.message_indice.configure(text="Entre un nombre, par exemple 1,08.")
            return

        if not 0 <= estimation < float("inf"):
            self.message_indice.configure(text="Entre un indice positif ou nul.")
            return

        # Compare la réponse à l’indice affiché au joueur, arrondi au centième.
        cible = round(self.resultat.indice, 2)
        ecart = abs(estimation - cible)
        precision = max(0, 1 - ecart / 0.50)

        # Combine la précision et le temps restant pour donner jusqu’à 1000 points.
        secondes = max(0, min(60, self.fin - monotonic()))
        points = round(1000 * precision * (secondes + 2) / 60)
        self.score += points

        # Arrête le chrono et ferme les contrôles de la manche.
        if self.rappel is not None:
            self.after_cancel(self.rappel)
            self.rappel = None
        self.choix_difficile.destroy()
        self.precedent.configure(state="disabled")
        self.suivant.configure(state="disabled")
        self.etat.configure(text="")

        verdict = f"Ton estimation : {estimation:.2f}×" if secondes > 0 else "Temps écoulé !"
        self.afficher_resultat(verdict, points)

    def afficher_choix_faciles(self):
        # Place les trois choix sous les boutons de navigation.
        self.choix_faciles = ctk.CTkFrame(self, fg_color="transparent")
        self.choix_faciles.pack(pady=(0, 12))

        for categorie in ("faible", "moyen", "élevé"):
            bouton = ctk.CTkButton(
                self.choix_faciles,
                text=categorie.capitalize(),
                command=lambda choix=categorie: self.verifier_choix_facile(choix),
            )
            bouton.pack(side="left", padx=6)

    def verifier_choix_facile(self, choix):
        # Mesure le temps restant au moment du clic.
        temps_restant = max(0, self.fin - monotonic())

        # Arrête le chrono et masque les photos.
        if self.rappel is not None:
            self.after_cancel(self.rappel)
            self.rappel = None
        self.choix_faciles.destroy()
        self.precedent.configure(state="disabled")
        self.suivant.configure(state="disabled")
        
        # Une bonne réponse rapporte la fraction des 60 secondes restantes.
        categorie = self.resultat.categorie
        bonne_reponse = choix == categorie
        points = round(1000 * (temps_restant + 1) / 60) if bonne_reponse else 0
        self.score += points

        verdict = "Bonne réponse !" if bonne_reponse else "Raté !"
        # Affiche le résultat sur un fond sombre au centre de la fenêtre.
        self.panneau_resultat = ctk.CTkLabel(
            self,
            text=f"{verdict}\n{self.secteur} · Risque {self.resultat.categorie}\n"
                 f"+{points} points · Total : {self.score}",
            font=ctk.CTkFont(size=30, weight="bold"),
            text_color="white",
            fg_color="#202020",
            corner_radius=16,
            padx=32,
            pady=20,
        )
        self.panneau_resultat.place(relx=0.5, rely=0.5, anchor="center")
        self.afficher_bouton_manche()

    def terminer(self, message):
        self.vue.configure(image=None, text=message)
        self.etat.configure(text="")
        self.precedent.configure(state="disabled")
        self.suivant.configure(state="disabled")

    def afficher_bouton_manche(self):
        # Place le bouton sous le résultat.
        if len(self.secteurs_joues) == 3:
            self.bouton_manche.configure(text="Terminer la partie")
        self.bouton_manche.place(relx=0.5, rely=0.78, anchor="center")
        self.bouton_manche.lift()

    def manche_suivante(self):
        if len(self.secteurs_joues) == 3:
            if self.mode == "Difficile":
                self.enregistrer_score()
            self.fermer()
            return
        
        self.bouton_carte.pack_forget()
                
        # Retire le résultat et les anciennes photos avant le nouveau tirage.
        self.bouton_manche.place_forget()
        if self.panneau_resultat is not None:
            self.panneau_resultat.destroy()
            self.panneau_resultat = None
        # Garde les anciennes photos en mémoire jusqu’à l’affichage de la nouvelle.
        anciennes_photos = self.photos
        self.photos = []
        self.demarrer()

    def ouvrir_carte_manche(self):
        # Réutilise la carte de chaleur du projet de groupe.
        figure = self.master.graphiques.carte_chaleur(self.scenario)

        # Affiche la carte dans une fenêtre qu'on peut fermer pour revenir au jeu.
        fenetre = ctk.CTkToplevel(self)
        fenetre.title(f"Carte de chaleur · {self.secteur}")
        fenetre.geometry("900x500")
        fenetre.transient(self)

        canevas = FigureCanvasTkAgg(figure, master=fenetre)
        canevas.draw()
        canevas.get_tk_widget().pack(fill="both", expand=True)

    def afficher_resultat(self, verdict, points):
        # Affiche le verdict et les points au centre de la photo.
        self.panneau_resultat = ctk.CTkLabel(
            self,
            text=f"{verdict}\n{self.secteur} · Risque {self.resultat.categorie}\n"
                 f"Indice CartoCrime : {self.resultat.indice:.2f}×\n"
                 f"+{points} points · Total : {self.score}",
            font=ctk.CTkFont(size=30, weight="bold"),
            text_color="white",
            fg_color="#202020",
            corner_radius=16,
            padx=32,
            pady=20,
        )
        self.panneau_resultat.place(relx=0.5, rely=0.5, anchor="center")
        self.bouton_carte.pack(side="left", padx=8)
        self.afficher_bouton_manche()
        self.bouton_carte.pack(side="left", padx=8)

    def afficher_classement(self):
        # Relit les scores sauvegardés à chaque ouverture.
        chemin = Path.home() / "CartoCrimeGuesser_scores.csv"
        scores = []
        if chemin.is_file():
            with chemin.open("r", newline="", encoding="utf-8") as fichier:
                for ligne in csv.DictReader(fichier):
                    scores.append((ligne["pseudo"], int(ligne["score"])))

        # Trie selon le score numérique, du plus élevé au plus bas.
        scores.sort(key=lambda partie: partie[1], reverse=True)

        # Affiche le classement dans une fenêtre qu'on peut fermer pour revenir.
        fenetre = ctk.CTkToplevel(self)
        fenetre.title("Classement du mode difficile")
        fenetre.geometry("420x360")
        fenetre.transient(self)

        liste = ctk.CTkScrollableFrame(fenetre, label_text="Classement · Difficile")
        liste.pack(fill="both", expand=True, padx=16, pady=16)

        if not scores:
            ctk.CTkLabel(liste, text="Aucun score enregistré.").pack(pady=12)

        for rang, (pseudo, score) in enumerate(scores, start=1):
            texte = f"{rang}.  {pseudo} — {score} / 3000"
            ctk.CTkLabel(liste, text=texte, anchor="w").pack(fill="x", padx=10)

        ctk.CTkButton(
            fenetre, text="Retour", command=fenetre.destroy
        ).pack(pady=(0, 12))

    def enregistrer_score(self):
        # Demande un pseudo à la fin de la partie. Annuler permet de quitter.
        dialogue = ctk.CTkInputDialog(title="Classement", text="Ton pseudo :")
        pseudo = dialogue.get_input()
        if not pseudo or not pseudo.strip():
            return

        # Ajoute une ligne au CSV pour chaque partie difficile enregistrée.
        chemin = Path.home() / "CartoCrimeGuesser_scores.csv"
        with chemin.open("a", newline="", encoding="utf-8") as fichier:
            auteur = csv.writer(fichier)
            if fichier.tell() == 0:
                auteur.writerow(["pseudo", "score"])
            auteur.writerow([pseudo.strip(), self.score])

    def fermer(self):
        if self.rappel is not None:
            self.after_cancel(self.rappel)
        self.destroy()
