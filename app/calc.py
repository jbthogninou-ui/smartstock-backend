from tkinter import *

# logique 
def get_entry(window,entry):
    entry = Entry(window)
is_true = True
while is_true:

    # Demande de saisir
    a = float(input('Entrez a:'))
    b = float(input('Entrez b:'))

    # affichage des options 
    print('1-Multiplication x')
    print('2-Addition +')
    print('3-Soustraction -')
    print('4-Division °/.')
    print('5-Reinput')
    print('0-Stop')

    # Rétrocontrole du choix
    choix = int(input('choisis une option:'))
    while choix not in range(0,5):
        print("choix invalide")
        choix = int(input("choisis à nouveau:"))

    # Gestion des choix
    if choix ==1:
        print(a*b)
    elif choix ==2:
        print(a+b)
    elif choix==3:
        print(a-b)
    elif choix == 4:
        try:
            print(a/b)
        except ZeroDivisionError as e:
            print(e)
    elif choix == 0:
        is_true = False
    

