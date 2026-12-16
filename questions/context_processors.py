from django.utils.functional import SimpleLazyObject

from .sidebar import sidebar_data


def sidebar(request):
    return {"sidebar": SimpleLazyObject(sidebar_data)}
