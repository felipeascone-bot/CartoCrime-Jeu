# Ces outils servent à gérer le chrono, les dossiers et le tirage des secteurs.
from math import ceil
from pathlib import Path
from random import choice
from time import monotonic
# CustomTkinter affiche le jeu et Pillow prépare les photos.
import customtkinter as ctk
from PIL import Image, ImageOps
# Le CSV garde les scores, et le canevas sert à afficher la carte dans la fenêtre.
import csv
from constantes import JOURS, SEXES 
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# Toutes les parties utilisent le même fichier de scores sur cet ordinateur.
FICHIERS_SCORES = Path.home() / "CartoCrimeGuesser_scores.csv"

class FenetreJeu(ctk.CTkToplevel):
    """Affiche les deux photos d'un secteur pendant une manche."""

    def __init__(self, parent, dossier_photos, secteurs, calculateur, parametres):
        super().__init__(parent)
        # On donne une taille de départ à la fenêtre de jeu.
        self.title("CartoCrimeGuesser")
        self.geometry("780x540")
        self.minsize(780, 540)
        # La croix ferme la fenêtre en passant par la méthode qui arrête le chrono.
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.fermer)

        # On récupère les choix du formulaire et le calculateur du projet de groupe.
        self.parametres = parametres
        self.calculateur = calculateur
        self.dossier_photos = Path(dossier_photos)
        self.secteurs = secteurs
        # Au début de la partie, la liste des photos est vide et le score est à zéro.
        self.photos = []
        self.rappel = None
        self.score = 0

        # Le premier texte affiche le chrono. Le deuxième emplacement sert à la photo.
        self.etat = ctk.CTkLabel(self, text="")
        self.etat.pack(pady=(12, 4))
        self.vue = ctk.CTkLabel(self, text="")
        self.vue.pack(expand=True)

        # Les boutons pour changer de photo sont regroupés dans la même barre.
        navigation = ctk.CTkFrame(self, fg_color="transparent")
        self.navigation = navigation
        # Le bouton apparaît une fois la réponse révélée.
        self.bouton_carte = ctk.CTkButton(
                    self.navigation,
                    text="Voir la carte de chaleur",
                    command=self.ouvrir_carte_manche,
                )
        # Précédent ramène à la première photo du secteur.
        self.precedent = ctk.CTkButton(
            navigation, text="Précédent", command=lambda: self.afficher_photo(0)
        )
        self.precedent.pack(side="left", padx=8)
        # Suivant montre la deuxième photo du même secteur.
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

        # Le mode facile est sélectionné par défaut.
        self.selecteur_mode = ctk.CTkSegmentedButton(
            self.menu_mode, values=["Facile", "Difficile"]
        )
        self.selecteur_mode.set("Facile")
        self.selecteur_mode.pack(padx=24, pady=12)

        # Le chrono démarre seulement quand le joueur clique sur Commencer.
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
        # On enlève le menu et on affiche les boutons de navigation.
        self.menu_mode.destroy()
        self.navigation.pack(pady=12)
        self.demarrer()

    def trouver_paires(self):
        # Chaque secteur jouable aura une paire de photos dans ce dictionnaire.
        paires = {}
        suffixes = {".png", ".jpg", ".jpeg"}
        # On cherche un dossier au nom de chaque secteur.
        for secteur in self.secteurs:
            dossier = self.dossier_photos / secteur
            if not dossier.is_dir():
                continue
            fichiers = {}
            # On garde les fichiers image et on utilise leur nom sans extension comme clé.
            for photo in sorted(dossier.iterdir()):
                if photo.is_file() and photo.suffix.lower() in suffixes:
                    fichiers.setdefault(photo.stem, photo)
            # Il faut une photo nommée 1 et une autre nommée 2 pour jouer dans ce secteur.
            if "1" in fichiers and "2" in fichiers:
                paires[secteur] = (fichiers["1"], fichiers["2"])
        return paires

    def demarrer(self):
        try:
            # On vérifie qu’il y a des photos disponibles avant de tirer un secteur.
            paires = self.trouver_paires()
            if not paires:
                self.terminer("Ajoute les photos 1 et 2 dans un dossier de secteur.")
                return

            # Tire un secteur différent à chaque manche.
            disponibles = sorted(set(paires) - self.secteurs_joues)
            self.secteur = choice(disponibles)
            self.secteurs_joues.add(self.secteur)
            # On charge les deux photos du secteur tiré.
            for chemin in paires[self.secteur]:
                with Image.open(chemin) as fichier:
                    # On corrige leur orientation et on les réduit en gardant leurs proportions.
                    photo = ImageOps.exif_transpose(fichier)
                    photo.thumbnail((720, 400))
                    self.photos.append(ctk.CTkImage(photo, size=photo.size))
        # Si une photo est illisible, on affiche un message dans la fenêtre.
        except OSError:
            self.terminer("Impossible de lire les photos du secteur.")
            return

        # Copie les choix du joueur et remplace le secteur par celui tiré.
        self.scenario = {**self.parametres, "secteur": self.secteur}

        # Réutilise le calculateur de CartoCrime pour obtenir la réponse.
        self.resultat = self.calculateur.calculer_indice(self.scenario)

        # Affiche la réponse dans le terminal pour vérifier le calcul.
        print(self.secteur, self.resultat.indice, self.resultat.categorie)

        # La première photo s’affiche avant le départ des 60 secondes.
        self.afficher_photo(0)
        self.fin = monotonic() + 60
        # Le mode choisi détermine comment le joueur peut répondre.
        if self.mode == "Facile":
            self.afficher_choix_faciles()
        else:
            self.afficher_choix_difficile()
        self.actualiser_chrono()
        
    def afficher_photo(self, numero):
        # Les indices 0 et 1 correspondent aux photos 1 et 2.
        self.vue.configure(image=self.photos[numero], text="")
        # On active seulement le bouton qui mène à l’autre photo.
        self.precedent.configure(state="normal" if numero == 1 else "disabled")
        self.suivant.configure(state="normal" if numero == 0 else "disabled")

    def actualiser_chrono(self):
        # On arrondit vers le haut pour afficher 1 s pendant la dernière fraction de seconde.
        self.rappel = None
        secondes = ceil(self.fin - monotonic())
        if secondes <= 0:
            # Ferme les contrôles du mode utilisé quand le temps expire.
            if self.mode == "Facile":
                self.choix_faciles.destroy()
            else:
                self.choix_difficile.destroy()
            # Quand le temps est écoulé, on bloque la navigation et la manche vaut zéro.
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
        # On revérifie le temps dans 200 ms pour que les boutons restent utilisables.
        self.rappel = self.after(200, self.actualiser_chrono)

    def afficher_choix_difficile(self):
        # Regroupe les contrôles du mode difficile pour les masquer en fin de manche.
        self.choix_difficile = ctk.CTkFrame(self)
        # On réserve de la place pour la saisie avant de placer la photo.
        self.choix_difficile.pack(side="bottom", before=self.vue, pady=8)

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

        # Cette ligne sous le champ sert à afficher les erreurs de saisie.
        self.message_indice = ctk.CTkLabel(self.choix_difficile, text="")
        # Réserve la place du champ de réponse avant de placer la photo.
        self.message_indice.pack()

    def verifier_indice(self):
        # Convertit les deux écritures possibles en nombre décimal.
        texte = self.saisie_indice.get().strip().replace(",", ".")
        # Si le texte ne donne pas un nombre, le joueur peut réessayer.
        try:
            estimation = float(texte)
        except ValueError:
            self.message_indice.configure(text="Entre un nombre, par exemple 1,08.")
            return

        # On accepte seulement une estimation finie et supérieure ou égale à zéro.
        if not 0 <= estimation < float("inf"):
            self.message_indice.configure(text="Entre un indice positif ou nul.")
            return

        # Compare la réponse à l’indice affiché au joueur, arrondi au centième.
        cible = self.resultat.indice
        # Un écart de 0,25 garde la moitié des points. À 0,50 ou plus, la précision vaut zéro.
        ecart = abs(estimation - cible)
        precision = max(0, 1 - ecart / 0.50)

        # Combine la précision et le temps restant pour donner jusqu’à 1000 points.
        secondes = max(0, min(60, self.fin - monotonic()))
        # Deux secondes de grâce pour taper, puis la précision ajuste le score.
        temps_bonifie = min(60, secondes + 2)
        points = round(1000 * precision * temps_bonifie / 60) if secondes > 0 else 0
        # On ajoute les points de cette manche au total de la partie.
        self.score += points

        # Arrête le chrono et ferme les contrôles de la manche.
        if self.rappel is not None:
            self.after_cancel(self.rappel)
            self.rappel = None
        # On enlève le champ de réponse et on bloque les boutons de photo.
        self.choix_difficile.destroy()
        self.precedent.configure(state="disabled")
        self.suivant.configure(state="disabled")
        self.etat.configure(text="")

        # Le résultat montre l’estimation envoyée, ou indique que le temps est écoulé.
        verdict = f"Ton estimation : {estimation:.2f}×" if secondes > 0 else "Temps écoulé !"
        self.afficher_resultat(verdict, points)

    def afficher_choix_faciles(self):
        # Place les trois choix sous les boutons de navigation.
        self.choix_faciles = ctk.CTkFrame(self, fg_color="transparent")
        self.choix_faciles.pack(pady=(0, 12))

        # On crée un bouton pour chacun des trois niveaux de risque.
        for categorie in ("faible", "moyen", "élevé"):
            bouton = ctk.CTkButton(
                self.choix_faciles,
                text=categorie.capitalize(),
                # Chaque bouton garde sa propre catégorie pour la vérifier au clic.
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
        # Les choix disparaissent une fois la réponse envoyée.
        self.choix_faciles.destroy()
        self.precedent.configure(state="disabled")
        self.suivant.configure(state="disabled")
        
        # Une bonne réponse rapporte la fraction des 60 secondes restantes.
        categorie = self.resultat.categorie
        bonne_reponse = choix == categorie
        # Une bonne réponse dans la première seconde vaut 1000 points.
        temps_bonifie = min(60, temps_restant + 1)
        # Une erreur ou un clic après la limite donne zéro point.
        points = round(1000 * temps_bonifie / 60) if bonne_reponse and temps_restant > 0 else 0
        self.score += points

        verdict = "Bonne réponse !" if bonne_reponse else "Raté !"
        # Affiche le résultat sur un fond sombre au centre de la fenêtre.
        self.afficher_resultat(verdict, points)

    def terminer(self, message):
        # Si les photos manquent, le message prend la place de la photo.
        self.vue.configure(image=None, text=message)
        self.etat.configure(text="")
        self.precedent.configure(state="disabled")
        self.suivant.configure(state="disabled")

    def afficher_bouton_manche(self):
        # Place le bouton sous le résultat.
        # Après le troisième secteur, le bouton permet de terminer la partie.
        if len(self.secteurs_joues) == 3:
            self.bouton_manche.configure(text="Terminer la partie")
        # On place le bouton sous le résultat et on le ramène au premier plan.
        self.bouton_manche.place(relx=0.5, rely=0.78, anchor="center")
        self.bouton_manche.lift()

    def manche_suivante(self):
        # À la troisième manche, seul le mode difficile propose de sauvegarder le score.
        if len(self.secteurs_joues) == 3:
            if self.mode == "Difficile":
                self.enregistrer_score()
            self.fermer()
            return
        
        # On cache le bouton de la carte avant de passer au prochain secteur.
        self.bouton_carte.pack_forget()

        # Retire le résultat et les anciennes photos avant le nouveau tirage.
        self.bouton_manche.place_forget()
        # On enlève le panneau de résultat de la manche précédente.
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

        # Le canevas affiche la figure Matplotlib dans la fenêtre de la carte.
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
        # On centre le résultat sur la photo et on rend la carte accessible.
        self.panneau_resultat.place(relx=0.5, rely=0.5, anchor="center")
        self.bouton_carte.pack(side="left", padx=8)
        self.afficher_bouton_manche()

    def afficher_classement(self):
        # Relit les scores sauvegardés à chaque ouverture.
        chemin = FICHIERS_SCORES
        scores = []
        # Au premier lancement, le fichier de scores peut encore être absent.
        if chemin.is_file():
            with chemin.open("r", newline="", encoding="utf-8") as fichier:
                # Le CSV contient du texte. On convertit le score en entier pour le tri.
                for ligne in csv.DictReader(fichier):
                    scores.append((ligne["pseudo"], int(ligne["score"])))

        # Trie selon le score numérique, du plus élevé au plus bas.
        scores.sort(key=lambda partie: partie[1], reverse=True)

        # Affiche le classement dans une fenêtre qu'on peut fermer pour revenir.
        fenetre = ctk.CTkToplevel(self)
        fenetre.title("Classement du mode difficile")
        fenetre.geometry("420x360")
        fenetre.transient(self)

        # La liste peut défiler quand plusieurs parties ont été enregistrées.
        liste = ctk.CTkScrollableFrame(fenetre, label_text="Classement · Difficile")
        liste.pack(fill="both", expand=True, padx=16, pady=16)

        # Si la liste est vide, on l’indique au joueur.
        if not scores:
            ctk.CTkLabel(liste, text="Aucun score enregistré.").pack(pady=12)

        # On numérote les parties à partir de 1 en suivant l’ordre du classement.
        for rang, (pseudo, score) in enumerate(scores, start=1):
            texte = f"{rang}.  {pseudo} — {score} / 3000"
            ctk.CTkLabel(liste, text=texte, anchor="w").pack(fill="x", padx=10)

        # Retour ferme la fenêtre du classement et ramène au menu.
        ctk.CTkButton(
            fenetre, text="Retour", command=fenetre.destroy
        ).pack(pady=(0, 12))

    def enregistrer_score(self):
        # Demande un pseudo à la fin de la partie. Annuler permet de quitter.
        dialogue = ctk.CTkInputDialog(title="Classement", text="Ton pseudo :")
        pseudo = dialogue.get_input()
        # Si le joueur annule ou laisse son pseudo vide, on quitte sans enregistrer.
        if not pseudo or not pseudo.strip():
            return

        # Ajoute une ligne au CSV pour chaque partie difficile enregistrée.
        chemin = FICHIERS_SCORES
        # Le mode d’ouverture « a » ajoute la nouvelle partie à la fin du fichier.
        with chemin.open("a", newline="", encoding="utf-8") as fichier:
            auteur = csv.writer(fichier)
            # On écrit les noms des colonnes seulement si le fichier est vide.
            if fichier.tell() == 0:
                auteur.writerow(["pseudo", "score"])
            auteur.writerow([pseudo.strip(), self.score])

    def fermer(self):
        # On annule le rappel du chrono avant de fermer la fenêtre.
        if self.rappel is not None:
            self.after_cancel(self.rappel)
        self.destroy()
