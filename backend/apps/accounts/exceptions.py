import logging

from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("django")


def custom_exception_handler(exc, context):
    """
    Wraps DRF's default exception handler.

    - For handled DRF exceptions (400/401/403/404/409/422/429 etc.) it keeps
      DRF's structured response but normalizes the shape to:
        {"detail": "...", "errors": {...}}
    - For anything unhandled (would otherwise be a raw 500 with a traceback),
      it logs the exception server-side and returns a generic, safe message.
    """
    response = drf_exception_handler(exc, context)

    if response is not None:
        data = response.data
        if isinstance(data, dict) and "detail" in data:
            normalized = {"detail": data["detail"]}
            extra = {k: v for k, v in data.items() if k != "detail"}
            if extra:
                normalized["errors"] = extra
            response.data = normalized
        elif isinstance(data, dict):
            response.data = {"detail": "Validation failed.", "errors": data}
        elif isinstance(data, list):
            response.data = {"detail": "Validation failed.", "errors": data}
        return response

    # Unhandled exception -> log full details server-side, return generic 500
    logger.exception("Unhandled exception in %s", context.get("view"))
    from rest_framework.response import Response
    from rest_framework import status

    return Response(
        {"detail": "Something went wrong. Please try again later."},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
