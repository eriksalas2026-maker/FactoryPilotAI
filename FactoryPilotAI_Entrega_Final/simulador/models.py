from django.db import models
class Modelo(models.Model):
    nombre=models.CharField(max_length=120,unique=True)
    datos=models.JSONField()
