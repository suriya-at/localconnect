import django_filters
from .models import Person


class PersonFilter(django_filters.FilterSet):

    skill = django_filters.CharFilter(
        field_name="skills__name",
        lookup_expr="icontains"
    )

    class Meta:
        model = Person
        fields = ["location", "skill"]