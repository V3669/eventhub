"""
Integration tests for EventViewSet and ReservationViewSet.

These tests exercise the full HTTP layer — serializer validation, service
delegation, permission enforcement, and response codes/shapes.
"""

import datetime

import pytest
from rest_framework import status

from events.models import Event, Reservation


EVENTS_URL       = '/api/events/'
RESERVATIONS_URL = '/api/reservations/'


def event_detail_url(pk):
    return f'/api/events/{pk}/'


def reservation_detail_url(pk):
    return f'/api/reservations/{pk}/'


def cancel_url(pk):
    return f'/api/reservations/{pk}/cancel/'


# ── Event ViewSet tests ────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestEventViewSetRead:

    def test_list_events_unauthenticated_returns_200(self, api_client, sample_event):
        response = api_client.get(EVENTS_URL)
        assert response.status_code == status.HTTP_200_OK

    def test_list_events_returns_all_events(self, api_client, sample_event, completed_event):
        response = api_client.get(EVENTS_URL)
        assert len(response.data) == 2

    def test_retrieve_single_event_unauthenticated(self, api_client, sample_event):
        response = api_client.get(event_detail_url(sample_event.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == sample_event.pk

    def test_retrieve_event_includes_reservations_count(self, api_client, sample_event, sample_reservation):
        response = api_client.get(event_detail_url(sample_event.pk))
        assert response.data['reservations_count'] == 1

    def test_filter_events_by_status(self, api_client, sample_event, completed_event):
        response = api_client.get(EVENTS_URL, {'status': 'upcoming'})
        assert response.status_code == status.HTTP_200_OK
        assert all(e['status'] == 'upcoming' for e in response.data)

    def test_filter_events_by_venue_case_insensitive(self, api_client, sample_event):
        response = api_client.get(EVENTS_URL, {'venue': 'bangalore'})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1

    def test_filter_events_by_venue_partial_match(self, api_client, sample_event):
        response = api_client.get(EVENTS_URL, {'venue': 'nimhans'})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1

    def test_filter_events_by_venue_no_match(self, api_client, sample_event):
        response = api_client.get(EVENTS_URL, {'venue': 'nonexistent'})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 0


@pytest.mark.django_db
class TestEventViewSetWrite:

    def _event_payload(self, **overrides):
        payload = {
            'title':           'New Event',
            'venue':           'Mumbai Convention',
            'date':            '2025-11-01',
            'total_seats':     200,
            'available_seats': 200,
            'status':          'upcoming',
        }
        payload.update(overrides)
        return payload

    def test_create_event_unauthenticated_returns_401(self, api_client):
        response = api_client.post(EVENTS_URL, self._event_payload(), format='json')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_create_event_authenticated_returns_201(self, auth_client):
        response = auth_client.post(EVENTS_URL, self._event_payload(), format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['title'] == 'New Event'

    def test_create_event_available_exceeds_total_returns_400(self, auth_client):
        payload = self._event_payload(total_seats=50, available_seats=100)
        response = auth_client.post(EVENTS_URL, payload, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_event_authenticated_returns_200(self, auth_client, sample_event):
        payload = self._event_payload(title='Updated Title')
        response = auth_client.put(event_detail_url(sample_event.pk), payload, format='json')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Updated Title'

    def test_delete_event_authenticated_returns_204(self, auth_client, sample_event):
        response = auth_client.delete(event_detail_url(sample_event.pk))
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_delete_event_unauthenticated_returns_401(self, api_client, sample_event):
        response = api_client.delete(event_detail_url(sample_event.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ── Reservation ViewSet tests ──────────────────────────────────────────────────

@pytest.mark.django_db
class TestReservationViewSetRead:

    def test_list_reservations_unauthenticated_returns_401(self, api_client, sample_reservation):
        response = api_client.get(RESERVATIONS_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_reservations_authenticated_returns_200(self, auth_client, sample_reservation):
        response = auth_client.get(RESERVATIONS_URL)
        assert response.status_code == status.HTTP_200_OK

    def test_filter_reservations_by_event_id(self, auth_client, sample_event, completed_event):
        r1 = Reservation.objects.create(
            event=sample_event, attendee_name='A', attendee_email='a@a.com',
            seats_reserved=1, status='confirmed',
        )
        r2 = Reservation.objects.create(
            event=completed_event, attendee_name='B', attendee_email='b@b.com',
            seats_reserved=1, status='confirmed',
        )
        response = auth_client.get(RESERVATIONS_URL, {'event_id': sample_event.pk})
        assert response.status_code == status.HTTP_200_OK
        returned_ids = [r['event'] for r in response.data]
        assert all(eid == sample_event.pk for eid in returned_ids)

    def test_retrieve_reservation_authenticated(self, auth_client, sample_reservation):
        response = auth_client.get(reservation_detail_url(sample_reservation.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == sample_reservation.pk


@pytest.mark.django_db
class TestReservationViewSetCreate:

    def _reservation_payload(self, event, seats=2):
        return {
            'event':          event.pk,
            'attendee_name':  'Priya Sharma',
            'attendee_email': 'priya@example.com',
            'seats_reserved': seats,
        }

    def test_create_reservation_unauthenticated_returns_401(self, api_client, sample_event):
        response = api_client.post(
            RESERVATIONS_URL, self._reservation_payload(sample_event), format='json'
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_create_reservation_authenticated_returns_201(self, auth_client, sample_event):
        response = auth_client.post(
            RESERVATIONS_URL, self._reservation_payload(sample_event), format='json'
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'confirmed'
        assert response.data['seats_reserved'] == 2

    def test_create_reservation_deducts_available_seats(self, auth_client, sample_event):
        seats_before = sample_event.available_seats
        auth_client.post(
            RESERVATIONS_URL, self._reservation_payload(sample_event, seats=10), format='json'
        )
        sample_event.refresh_from_db()
        assert sample_event.available_seats == seats_before - 10

    def test_create_reservation_overbooking_returns_400(self, auth_client, sample_event):
        response = auth_client.post(
            RESERVATIONS_URL, self._reservation_payload(sample_event, seats=999), format='json'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_reservation_non_bookable_event_returns_400(self, auth_client, completed_event):
        response = auth_client.post(
            RESERVATIONS_URL, self._reservation_payload(completed_event), format='json'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_reservation_zero_seats_returns_400(self, auth_client, sample_event):
        response = auth_client.post(
            RESERVATIONS_URL, self._reservation_payload(sample_event, seats=0), format='json'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestReservationViewSetCancel:

    def test_cancel_reservation_returns_200(self, auth_client, sample_reservation, sample_event):
        response = auth_client.post(cancel_url(sample_reservation.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'cancelled'

    def test_cancel_reservation_restores_seats(self, auth_client, sample_reservation, sample_event):
        seats_before = sample_event.available_seats
        auth_client.post(cancel_url(sample_reservation.pk))
        sample_event.refresh_from_db()
        assert sample_event.available_seats == seats_before + sample_reservation.seats_reserved

    def test_cancel_already_cancelled_returns_400(self, auth_client, cancelled_reservation):
        response = auth_client.post(cancel_url(cancelled_reservation.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_cancel_unauthenticated_returns_401(self, api_client, sample_reservation):
        response = api_client.post(cancel_url(sample_reservation.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_cancel_nonexistent_reservation_returns_404(self, auth_client):
        response = auth_client.post(cancel_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND
