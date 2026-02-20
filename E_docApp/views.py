from django.shortcuts import render

# Create your views here.
def page_login(request):
    return render(request, "login.html")

def page_signup(request):
    return render(request, "signup.html")

def visa_view(request):
    context = {'document_type': 'visa'}
    return render(request, 'visa.html', context) # Assurez-vous d'avoir ce template

def visa_view(request):
    context = {'document_type': 'visa'}
    return render(request, 'visa.html', context) # Assurez-vous d'avoir ce template

def page_accueil(request):
    return render(request, "acceuil.html")

def page_propos(request):
    return render(request, "propos.html")

def acte_naissance_view(request):
    # Ceci est la page où l'utilisateur commencera sa demande
    # Plus tard, cette vue appellera le Serveur RPC
    context = {'document_type': 'Acte de Naissance'}
    return render(request, 'acte_naissance.html', context) # Assurez-vous d'avoir ce template

# Nouvelle vue pour Acte de Mariage
def acte_mariage_view(request):
    context = {'document_type': 'Acte de Mariage'}
    return render(request, 'acte_mariage.html', context) # Assurez-vous d'avoir ce template

# Nouvelle vue pour Passeport
def passeport_view(request):
    context = {'document_type': 'passeport'}
    return render(request, 'passeport.html', context) # Assurez-vous d'avoir ce template

# Nouvelle vue pour visa
def visa_view(request):
    context = {'document_type': 'visa'}
    return render(request, 'visa.html', context) # Assurez-vous d'avoir ce template

def page_profile(request):
    return render(request, 'profile.html') # Assurez-vous d'avoir ce template

def page_demande(request):
    return render(request, 'demande.html') # Assurez-vous d'avoir ce template