from django.shortcuts import render, redirect
from usuarios.models import Funcionario
from usuarios.forms import FuncionarioForm
from django.contrib.auth.decorators import login_required

@login_required
def home(request):
    return render(request, 'gestao/home.html', {'current_page':'home'}) 

def hours(request):
    return render(request, 'gestao/hours.html', {'current_page':'hours'})

def pix(request):
    return render(request, 'gestao/pix.html', {'current_page':'pix'})

def lunch(request):
    return render(request, 'gestao/lunch.html', {'current_page':'lunch'})

def dinner(request):
    return render(request, 'gestao/dinner.html', {'current_page':'dinner'})

def login(request):
    return render(request, 'gestao/login.html', {'current_page':'login'})

def register(request):
    if request.method == 'GET':
        profissions = Funcionario.profissions
        return render(request, 'gestao/register.html', {'current_page':'register', 'profissions' : profissions})
    if request.method == 'POST':
        form = FuncionarioForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home')
        elif not form.is_valid():
            form = FuncionarioForm()
            return render(request, 'gestao/register.html', {'current_page' : 'register', 'form' : form, 'profissions' : profissions})
        
