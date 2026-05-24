"""
Unit tests for Event and Reservation model methods.

These tests verify the encapsulated domain helper methods on the models,
ensuring they correctly reflect the business invariants.
"""

import datetime

import pytest

from events.models import Event, Reservation


@pytest.mark.django_db
class TestEventModel:

    def test_event_str(self, sample_event):
        assert str(sample_event) == 'PyCon India 2025 at NIMHANS Convention Centre, Bangalore'

    def test_event_is_bookable_upcoming(self, sample_event):
        sample_event.status = 'upcoming'
        assert sample_event.is_bookable() is True

    def test_event_is_bookable_ongoing(self, sample_event):
        sample_event.status = 'ongoing'
        assert sample_event.is_bookable() is True

    def test_event_is_bookable_completed(self, completed_event):
        assert completed_event.is_bookable() is False

    def test_event_is_bookable_cancelled(self, sample_event):
        sample_event.status = 'cancelled'
        assert sample_event.is_bookable() is False

    def test_event_has_seats_sufficient(self, sample_event):
        assert sample_event.has_seats(50) is True

    def test_event_has_seats_exact(self, sample_event):
        assert sample_event.has_seats(100) is True

    def test_event_has_seats_insufficient(self, sample_event):
        assert sample_event.has_seats(101) is False

    def test_event_has_seats_zero(self, sample_event):
        sample_event.available_seats = 0
        assert sample_event.has_seats(1) is False

    def test_event_default_status_is_upcoming(self, db):
        event = Event.objects.create(
            title='New Event',
            venue='Venue',
            date=datetime.date(2025, 12, 1),
            total_seats=10,
            available_seats=10,
        )
        assert event.status == 'upcoming'

    def test_event_ordering_by_date(self, db):
        Event.objects.create(title='Later', venue='V', date=datetime.date(2025, 12, 31), total_seats=10, available_seats=10)
        Event.objects.create(title='Earlier', venue='V', date=datetime.date(2025, 1, 1), total_seats=10, available_seats=10)
        titles = list(Event.objects.values_list('title', flat=True))
        assert titles.index('Earlier') < titles.index('Later')


@pytest.mark.django_db
class TestReservationModel:

    def test_reservation_str(self, sample_reservation):
        assert str(sample_reservation) == 'Priya Sharma - PyCon India 2025 (2 seats)'

    def test_reservation_is_cancelled_false(self, sample_reservation):
        assert sample_reservation.is_cancelled() is False

    def test_reservation_is_cancelled_true(self, cancelled_reservation):
        assert cancelled_reservation.is_cancelled() is True

    def test_reservation_default_status_is_confirmed(self, sample_event):
        reservation = Reservation.objects.create(
            event=sample_event,
            attendee_name='Test User',
            attendee_email='test@example.com',
            seats_reserved=1,
        )
        assert reservation.status == 'confirmed'

    def test_reservation_event_fk(self, sample_reservation, sample_event):
        assert sample_reservation.event.pk == sample_event.pk

    def test_reservation_ordering_newest_first(self, db, sample_event):
        r1 = Reservation.objects.create(event=sample_event, attendee_name='A', attendee_email='a@a.com', seats_reserved=1)
        r2 = Reservation.objects.create(event=sample_event, attendee_name='B', attendee_email='b@b.com', seats_reserved=1)
        reservations = list(Reservation.objects.filter(event=sample_event))
        assert reservations[0].pk == r2.pk
