from __future__ import annotations

from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from bridge.domain.exceptions import InvalidSymbolError, UpstreamError


def domain_exception_handler(exc: Exception, context: Any) -> Response | None:
    if isinstance(exc, InvalidSymbolError):
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, UpstreamError):
        return Response({"error": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
    return exception_handler(exc, context)
