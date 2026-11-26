from django.urls import path
from simulador import views
urlpatterns=[path('',views.home),path('api/',views.api)]
