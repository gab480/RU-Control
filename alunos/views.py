from django.shortcuts import render

def home(request):
    return render(request, 'alunos/home.html', {'current_page' : 'home'})

def menu(request):
    return render(request, 'alunos/menu.html', {'current_page' : 'menu'})

def info(request):
    return render(request, 'alunos/info.html', {'current_page' : 'info'})

def hours(request):
    return render(request, 'alunos/hours.html', {'current_page' : 'hours'})

def fazer_pix(request):
    return render(request, 'alunos/fazer_pix.html')
