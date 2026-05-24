"""
EventHub service layer.

Design notes:
- AbstractReservationService defines the interface (DIP, OCP): ViewSets depend
  on this abstraction, not on the concrete implementation.
- ReservationService is the concrete implementation that owns all business logic
  (SRP): seat deduction, availability validation, cancellation.
- transaction.atomic() + select_for_update() prevents double-booking race
  conditions by locking the Event row for the duration of the transaction.
"""

from abc import ABC, abstractmethod

from django.db import transaction

from .exceptions import (
    EventNotBookableError,
    InsufficientSeatsError,
    ReservationAlreadyCancelledError,
)
from .models import Event, Reservation


class AbstractReservationService(ABC):
    """
    Interface for reservation business operations.

    Defining operations on an abstract base satisfies OCP — new seat-allocation
    strategies (e.g. waiting-list, group booking) can be added as subclasses
    without modifying this contract or the ViewSets that consume it.
    """

    @abstractmethod
    def create_reservation(self, event: Event, validated_data: dict) -> Reservation:
        """Create a confirmed reservation and deduct seats from the event."""

    @abstractmethod
    def cancel_reservation(self, reservation: Reservation) -> Reservation:
        """Cancel a reservation and restore seats to the event."""


class ReservationService(AbstractReservationService):
    """
    Concrete reservation service with atomic, race-condition-safe operations.
    """

    @transaction.atomic
    def create_reservation(self, event: Event, validated_data: dict) -> Reservation:
        """
        Atomically validate availability and create a reservation.

        select_for_update() locks the Event row until the transaction commits,
        preventing two concurrent requests from both passing the seat check.
        """
        event = Event.objects.select_for_update().get(pk=event.pk)

        if not event.is_bookable():
            raise EventNotBookableError(
                f"Cannot reserve seats for a '{event.status}' event."
            )

        seats_requested = validated_data.get('seats_reserved', 0)
        if not event.has_seats(seats_requested):
            raise InsufficientSeatsError(
                f"Only {event.available_seats} seat(s) available."
            )

        event.available_seats -= seats_requested
        event.save()

        return Reservation.objects.create(**validated_data)

    @transaction.atomic
    def cancel_reservation(self, reservation: Reservation) -> Reservation:
        """
        Atomically cancel a reservation and restore the seats to the event.
        """
        if reservation.is_cancelled():
            raise ReservationAlreadyCancelledError(
                "This reservation has already been cancelled."
            )

        # Lock the event row to prevent race conditions during seat restoration
        event = Event.objects.select_for_update().get(pk=reservation.event.pk)
        
        event.available_seats += reservation.seats_reserved
        event.save()

        reservation.status = 'cancelled'
        reservation.save()

        return reservation
