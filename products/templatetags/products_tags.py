from django import template
from products.models import Category

register = template.Library()


@register.simple_tag
def get_categories():
    return Category.objects.all()[:10]  # Limit to 10 categories
