"""
EventHub domain exceptions.

Separating domain errors from HTTP concerns keeps the service layer free of
Django/DRF imports (SRP). ViewSets catch these and map them to HTTP responses.
"""


class EventNotBookableError(Exception):
    """Raised when a reservation is attempted on an event that is not bookable."""


class InsufficientSeatsError(Exception):
    """Raised when the requested seat count exceeds available seats."""


class ReservationAlreadyCancelledError(Exception):
    """Raised when attempting to cancel a reservation that is already cancelled."""
