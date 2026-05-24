"""
Unit tests for ReservationService.

These tests verify the service layer in isolation — all business logic lives
here. We test each branch: success, domain error, and edge cases.
"""

import pytest

from events.exceptions import (
    EventNotBookableError,
    InsufficientSeatsError,
    ReservationAlreadyCancelledError,
)
from events.models import Event, Reservation
from events.services import ReservationService


@pytest.mark.django_db
class TestReservationServiceCreate:

    def setup_method(self):
        self.service = ReservationService()

    def _reservation_data(self, event, seats=2):
        return {
            'event':          event,
            'attendee_name':  'Priya Sharma',
            'attendee_email': 'priya@example.com',
            'seats_reserved': seats,
        }

    def test_create_reservation_success(self, sample_event):
        initial_seats = sample_event.available_seats
        reservation = self.service.create_reservation(
            sample_event, self._reservation_data(sample_event, seats=2)
        )

        assert isinstance(reservation, Reservation)
        assert reservation.status == 'confirmed'
        assert reservation.seats_reserved == 2

        sample_event.refresh_from_db()
        assert sample_event.available_seats == initial_seats - 2

    def test_create_reservation_deducts_correct_seat_count(self, sample_event):
        self.service.create_reservation(
            sample_event, self._reservation_data(sample_event, seats=10)
        )
        sample_event.refresh_from_db()
        assert sample_event.available_seats == 90

    def test_create_reservation_event_not_bookable_raises(self, completed_event):
        with pytest.raises(EventNotBookableError):
            self.service.create_reservation(
                completed_event, self._reservation_data(completed_event)
            )

    def test_create_reservation_cancelled_event_raises(self, sample_event):
        sample_event.status = 'cancelled'
        sample_event.save()
        with pytest.raises(EventNotBookableError):
            self.service.create_reservation(
                sample_event, self._reservation_data(sample_event)
            )

    def test_create_reservation_insufficient_seats_raises(self, sample_event):
        with pytest.raises(InsufficientSeatsError):
            self.service.create_reservation(
                sample_event, self._reservation_data(sample_event, seats=999)
            )

    def test_create_reservation_exact_seat_count_succeeds(self, sample_event):
        reservation = self.service.create_reservation(
            sample_event, self._reservation_data(sample_event, seats=100)
        )
        sample_event.refresh_from_db()
        assert sample_event.available_seats == 0
        assert reservation.seats_reserved == 100

    def test_create_reservation_persisted_in_db(self, sample_event):
        reservation = self.service.create_reservation(
            sample_event, self._reservation_data(sample_event)
        )
        assert Reservation.objects.filter(pk=reservation.pk).exists()


@pytest.mark.django_db
class TestReservationServiceCancel:

    def setup_method(self):
        self.service = ReservationService()

    def test_cancel_reservation_success(self, sample_reservation, sample_event):
        seats_before = sample_event.available_seats
        updated = self.service.cancel_reservation(sample_reservation)

        assert updated.status == 'cancelled'

        sample_event.refresh_from_db()
        assert sample_event.available_seats == seats_before + sample_reservation.seats_reserved

    def test_cancel_reservation_restores_correct_seat_count(self, db, sample_event):
        sample_event.available_seats = 90
        sample_event.save()
        reservation = Reservation.objects.create(
            event=sample_event, attendee_name='X', attendee_email='x@x.com',
            seats_reserved=5, status='confirmed',
        )
        self.service.cancel_reservation(reservation)
        sample_event.refresh_from_db()
        assert sample_event.available_seats == 95

    def test_cancel_already_cancelled_raises(self, cancelled_reservation):
        with pytest.raises(ReservationAlreadyCancelledError):
            self.service.cancel_reservation(cancelled_reservation)

    def test_cancel_reservation_status_persisted(self, sample_reservation):
        self.service.cancel_reservation(sample_reservation)
        sample_reservation.refresh_from_db()
        assert sample_reservation.status == 'cancelled'
