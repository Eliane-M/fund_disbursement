import logging

from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    """DRF handles API errors (validation, auth, 404...) itself. Anything else
    would escape as Django's HTML "Server Error (500)" page, which the frontend
    can't show and which hides the cause. Log the real traceback for the server
    logs and return a small JSON body instead."""
    response = exception_handler(exc, context)
    if response is not None:
        return response

    if settings.DEBUG:
        # Let Django show its debug page locally.
        return None

    view = context.get("view")
    request = context.get("request")
    logger.error(
        "Unhandled error in %s %s (view=%s)",
        getattr(request, "method", "?"),
        getattr(request, "path", "?"),
        view.__class__.__name__ if view else "?",
        exc_info=exc,
    )
    return Response(
        {
            "detail": "Something went wrong on our side. Please try again, and contact support if it keeps happening.",
            "code": "server_error",
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
