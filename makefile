tailwind-watch:
	npx tailwindcss -i ru_control_app/static/css/input.css -o ru_control_app/static/css/output.css --watch

django-runserver:
	python manage.py runserver

dev:
	make -j 2 tailwind-watch django-runserver