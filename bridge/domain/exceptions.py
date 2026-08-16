from __future__ import annotations


class BridgeError(Exception):
    pass


class InvalidSymbolError(BridgeError):
    pass


class UpstreamError(BridgeError):
    pass
