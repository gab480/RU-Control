from django.shortcuts import render

def home(request):
    return render(request, 'home.html', {'current_page':'home'}) 

def hours(request):
    return render(request, 'hours.html', {'current_page':'hours'})

def pix(request):
    return render(request, 'pix.html', {'current_page':'pix'})

def lunch(request):
    return render(request, 'lunch.html', {'current_page':'lunch'})

def dinner(request):
    return render(request, 'dinner.html', {'current_page':'dinner'})

def login(request):
    return render(request, 'login.html', {'current_page':'login'})

def register(request):
    return render(request, 'register.html', {'current_page':'register'})

