
from tkinter import Tk, Button, Label


# On définit une classe qui dérive de la classe Tk (la classe de fenêtre).
class MyWindow(Tk):

    def __init__(self):
        # On appelle le constructeur parent
        super().__init__()

        # On positionne un premier label en (10, 10)
        first_label = Label(self, text="Label (10, 10)", fg="white", bg="#FF00FF")
        first_label.place(x=10, y=10)

        # Puis on positionne un second label en (50, 50)
        second_label = Label(self, text="Label (50, 50)", fg="white", bg="green")
        second_label.place(x=50, y=50)

        # Enfin on positionne un bouton en (90, 90)
        button = Button(self, text="Button (90, 90)", fg="black", bg="blue")
        button.place(x=90, y=90)

        # On dimensionne la fenêtre (300 pixels de large par 200 de haut).
        self.geometry("300x200")

        # On ajoute un titre à la fenêtre
        self.title("Hello")


# On crée notre fenêtre et on l'affiche
window = MyWindow()
window.mainloop()