tailwind-watch:
	npx tailwindcss -i static/css/input.css -o static/css/output.css --watch

django-runserver:
	python manage.py runserver 

dev:
	make -j 2 tailwind-watch django-runserver