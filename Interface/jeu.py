from math import ceil
from pathlib import Path
from random import choice
from time import monotonic
import customtkinter as ctk
from PIL import Image, ImageOps


class FenetreJeu(ctk.CTkToplevel):
    """Affiche les deux photos d'un secteur pendant une manche."""

    def __init__(self, parent, dossier_photos, secteurs):
        super().__init__(parent)
        self.title("CartoCrimeGuesser")
        self.geometry("780x540")
        self.minsize(780, 540)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.fermer)

        self.dossier_photos = Path(dossier_photos)
        self.secteurs = secteurs
        self.photos = []
        self.rappel = None

        self.etat = ctk.CTkLabel(self, text="")
        self.etat.pack(pady=(12, 4))
        self.vue = ctk.CTkLabel(self, text="")
        self.vue.pack(expand=True)

        navigation = ctk.CTkFrame(self, fg_color="transparent")
        navigation.pack(pady=12)
        self.precedent = ctk.CTkButton(
            navigation, text="Précédent", command=lambda: self.afficher_photo(0)
        )
        self.precedent.pack(side="left", padx=8)
        self.suivant = ctk.CTkButton(
            navigation, text="Suivant", command=lambda: self.afficher_photo(1)
        )
        self.suivant.pack(side="left", padx=8)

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

            self.secteur = choice(list(paires))
            for chemin in paires[self.secteur]:
                with Image.open(chemin) as fichier:
                    photo = ImageOps.exif_transpose(fichier)
                    photo.thumbnail((720, 400))
                    self.photos.append(ctk.CTkImage(photo, size=photo.size))
        except OSError:
            self.terminer("Impossible de lire les photos du secteur.")
            return

        self.afficher_photo(0)
        self.fin = monotonic() + 30
        self.actualiser_chrono()

    def afficher_photo(self, numero):
        self.vue.configure(image=self.photos[numero], text="")
        self.precedent.configure(state="normal" if numero == 1 else "disabled")
        self.suivant.configure(state="normal" if numero == 0 else "disabled")

    def actualiser_chrono(self):
        self.rappel = None
        secondes = ceil(self.fin - monotonic())
        if secondes <= 0:
            self.terminer("Temps écoulé !")
            return

        self.etat.configure(text=f"Explore le secteur · {secondes} s")
        self.rappel = self.after(200, self.actualiser_chrono)

    def terminer(self, message):
        self.vue.configure(image=None, text=message)
        self.etat.configure(text="")
        self.precedent.configure(state="disabled")
        self.suivant.configure(state="disabled")

    def fermer(self):
        if self.rappel is not None:
            self.after_cancel(self.rappel)
        self.destroy()
