from django.conf import settings

def google_maps(request):
    """
    Context processor to pass GOOGLE_MAPS_API_KEY to templates securely.
    """
    return {
        'google_maps_api_key': getattr(settings, 'GOOGLE_MAPS_API_KEY', '')
    }
