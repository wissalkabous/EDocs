from django.urls import path
from . import views

urlpatterns = [
    path('', views.page_login, name='login'),
    path('signup/', views.page_signup, name='signup'),
    path('home/', views.page_accueil, name='home'),
    path('naissance/', views.acte_naissance_view, name='acte_naissance'),
    path('mariage/', views.acte_mariage_view, name='acte_mariage'),
    path('passport/', views.passeport_view, name='passeport'),
    path('visa/', views.visa_view, name='visa'),
    path('propos/', views.page_propos, name='propos'),
    path('profile/', views.page_profile, name='profile'),
    path('demande/', views.page_demande, name='demande'),
]