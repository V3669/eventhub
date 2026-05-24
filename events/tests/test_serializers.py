"""
Unit tests for EventSerializer and ReservationSerializer.

These tests verify that serializers correctly validate data shape and
business-rule constraints, raising ValidationError on invalid input.
"""

import datetime

import pytest
from rest_framework.exceptions import ValidationError

from events.models import Event
from events.serializers import EventSerializer, ReservationSerializer


@pytest.mark.django_db
class TestEventSerializer:

    def _base_event_data(self, **overrides):
        data = {
            'title':           'Test Event',
            'venue':           'Test Venue',
            'date':            '2025-09-20',
            'total_seats':     100,
            'available_seats': 100,
            'status':          'upcoming',
        }
        data.update(overrides)
        return data

    def test_valid_event_data_passes(self):
        serializer = EventSerializer(data=self._base_event_data())
        assert serializer.is_valid(), serializer.errors

    def test_available_seats_exceeds_total_raises(self):
        data = self._base_event_data(total_seats=50, available_seats=100)
        serializer = EventSerializer(data=data)
        assert not serializer.is_valid()
        assert 'non_field_errors' in serializer.errors or 'available_seats' in str(serializer.errors)

    def test_available_seats_equal_to_total_passes(self):
        data = self._base_event_data(total_seats=100, available_seats=100)
        serializer = EventSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

    def test_available_seats_less_than_total_passes(self):
        data = self._base_event_data(total_seats=100, available_seats=60)
        serializer = EventSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

    def test_missing_title_raises(self):
        data = self._base_event_data()
        del data['title']
        serializer = EventSerializer(data=data)
        assert not serializer.is_valid()
        assert 'title' in serializer.errors

    def test_reservations_count_computed(self, sample_event):
        from events.models import Reservation
        Reservation.objects.create(
            event=sample_event, attendee_name='A', attendee_email='a@a.com',
            seats_reserved=1, status='confirmed',
        )
        Reservation.objects.create(
            event=sample_event, attendee_name='B', attendee_email='b@b.com',
            seats_reserved=1, status='cancelled',
        )
        serializer = EventSerializer(sample_event)
        assert serializer.data['reservations_count'] == 1

    def test_reservations_count_zero_on_new_event(self, sample_event):
        serializer = EventSerializer(sample_event)
        assert serializer.data['reservations_count'] == 0

    def test_invalid_status_choice_raises(self):
        data = self._base_event_data(status='invalid_status')
        serializer = EventSerializer(data=data)
        assert not serializer.is_valid()
        assert 'status' in serializer.errors


@pytest.mark.django_db
class TestReservationSerializer:

    def _base_reservation_data(self, event, **overrides):
        data = {
            'event':          event.pk,
            'attendee_name':  'Priya Sharma',
            'attendee_email': 'priya@example.com',
            'seats_reserved': 2,
        }
        data.update(overrides)
        return data

    def test_valid_reservation_data_passes(self, sample_event):
        data = self._base_reservation_data(sample_event)
        serializer = ReservationSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

    def test_zero_seats_raises(self, sample_event):
        data = self._base_reservation_data(sample_event, seats_reserved=0)
        serializer = ReservationSerializer(data=data)
        assert not serializer.is_valid()
        assert 'seats_reserved' in serializer.errors

    def test_negative_seats_raises(self, sample_event):
        data = self._base_reservation_data(sample_event, seats_reserved=-1)
        serializer = ReservationSerializer(data=data)
        assert not serializer.is_valid()

    def test_event_not_bookable_passes_serializer_validation(self, completed_event):
        # Business logic validation (is_bookable) is handled by the service layer
        data = self._base_reservation_data(completed_event)
        serializer = ReservationSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

    def test_overbooking_passes_serializer_validation(self, sample_event):
        # Business logic validation (has_seats) is handled by the service layer
        data = self._base_reservation_data(sample_event, seats_reserved=999)
        serializer = ReservationSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

    def test_status_is_read_only(self, sample_event):
        data = self._base_reservation_data(sample_event)
        data['status'] = 'cancelled'
        serializer = ReservationSerializer(data=data)
        assert serializer.is_valid(), serializer.errors
        assert 'status' not in serializer.validated_data

    def test_invalid_email_raises(self, sample_event):
        data = self._base_reservation_data(sample_event, attendee_email='not-an-email')
        serializer = ReservationSerializer(data=data)
        assert not serializer.is_valid()
        assert 'attendee_email' in serializer.errors
