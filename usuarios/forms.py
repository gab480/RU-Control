from django import forms
from .models import Funcionario
from allauth.account.forms import SignupForm

class FuncionarioForm(forms.ModelForm):
    class Meta:
        model = Funcionario
        fields = ["name", "cpf", "email", "password", "profission"]



# class MyCustomSignupForm(SignupForm):

#     def save(self, request):

#         # Ensure you call the parent class's save.
#         # .save() returns a User object.
#         user = super().save(request)

#         # Add your own processing here.

#         # You must return the original result.
#         return user
