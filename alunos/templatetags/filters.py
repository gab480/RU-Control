from django import template

register = template.Library()


@register.filter(name="replace")
def replace(value, args):
  # Espera os argumentos separados por vírgula: "antigo,novo"
  if "," not in args:
    return value
  antigo, novo = args.split(",", 1)
  return str(value).replace(antigo, novo)
