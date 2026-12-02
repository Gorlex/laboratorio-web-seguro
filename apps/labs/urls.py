from django.urls import path
from . import views

app_name = 'labs'

urlpatterns = [
    path('xss-stored/iniciar/', views.iniciar_laboratorio_view, {'lab_id': 'xss-stored'}, name='iniciar'),
    path('<slug:lab_id>/finalizar/', views.finalizar_laboratorio_view, name='finalizar'),
    path('<slug:lab_id>/actividad/', views.registrar_actividad_view, name='actividad'),
    path("validar-resultado/", views.validar_resultado_view, name="validar_resultado"),
]