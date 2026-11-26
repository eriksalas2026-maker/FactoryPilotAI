from django.db import migrations,models
class Migration(migrations.Migration):
    initial=True
    dependencies=[]
    operations=[migrations.CreateModel(name='Modelo',fields=[('id',models.AutoField(primary_key=True,serialize=False)),('nombre',models.CharField(max_length=120,unique=True)),('datos',models.JSONField())])]
