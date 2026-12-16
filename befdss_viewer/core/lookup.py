"""Gedeeld bij het opzoeken van ontbrekende ligging (PDOK of de Rioolinventaris)."""

from __future__ import annotations

from collections.abc import Callable

from .model import Line

Fetch = Callable[[str], dict]
"""Haalt een URL op en geeft de JSON; gooit `LookupFailed` bij elke fout."""

_LENGTH_SHARE = 0.25
_LENGTH_MARGIN_M = 1.0
_MAX_WITHOUT_LENGTH_M = 500.0


class LookupFailed(Exception):
    """De dienst gaf geen (bruikbaar) antwoord.

    Attributes:
        partial: De lijnen die vóór de fout al gevonden waren, per inspectienummer.
    """

    def __init__(self, message: str = "", partial: dict[int, Line] | None = None):
        super().__init__(message)
        self.partial: dict[int, Line] = partial or {}


class LookupCancelled(LookupFailed):
    """De gebruiker brak de opzoeking af."""


def length_fits(gap: float, length_m: float | None) -> bool:
    """Waar als de afstand tussen twee putten past bij de verwachte lengte.

    Met een lengte binnen 25 % plus 1 m; zonder lengte hooguit 500 m.
    """
    if length_m is None:
        return gap <= _MAX_WITHOUT_LENGTH_M
    return abs(gap - length_m) <= _LENGTH_SHARE * length_m + _LENGTH_MARGIN_M
