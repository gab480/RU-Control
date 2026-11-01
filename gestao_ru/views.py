from django.shortcuts import render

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
    return render(request, 'gestao/register.html', {'current_page':'register'})

