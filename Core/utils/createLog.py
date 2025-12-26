"""Provides helpers to create log entries in the QmsLogs model and extract request URLs."""

from Core.models import AssetLogs


def getPath(request):
    """Retrieve the absolute URI for the current request."""
    response = request.build_absolute_uri()
    return response


def CreateLog(request, level, message):
    """Create a log entry in the QmsLogs model for the given request, level, and message."""
    ip_add = request.META.get("HTTP_X_FORWARDED_FOR", "") or request.META.get(
        "REMOTE_ADDR", ""
    )
    user = request.user if request.user.is_authenticated else None
    path = request.build_absolute_uri(request.path)
    lvl = level
    msg = message
    AssetLogs.objects.create(ip=ip_add, user=user, level=lvl, message=msg, path=path)


"""Provides helpers to create log entries in the QmsLogs model and extract request URLs."""

