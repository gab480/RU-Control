from django.db import models

# class Alunos(models.Model):
#     email = models.CharField(max_length=255)



class Funcionario(models.Model):

    profissions = (('Nut','Nutricionista'), ('Aux','Auxiliar de serviços gerais'), 
                   ('Ate','Atendente'), ('Coz','Cozinheiro'))

    name = models.CharField(max_length=255, blank=False, null=False)
    cpf = models.CharField(max_length=11, blank=False, null=False)
    email = models.CharField(max_length=255, blank=False, null=False)
    password = models.CharField(max_length=50, blank=False, null=False)
    profission = models.CharField(choices=profissions, blank=False, null=False)
