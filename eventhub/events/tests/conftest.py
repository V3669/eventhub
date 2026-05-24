"""
Shared pytest fixtures for EventHub tests.
"""

import datetime

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from events.models import Event, Reservation


# ── Client fixtures ────────────────────────────────────────────────────────────

@pytest.fixture
def api_client() -> APIClient:
    """Unauthenticated DRF test client."""
    return APIClient()


@pytest.fixture
def user(db) -> User:
    """A regular Django user."""
    return User.objects.create_user(username='testuser', password='testpass123')


@pytest.fixture
def auth_client(user) -> APIClient:
    """DRF test client authenticated with a valid JWT Bearer token."""
    client = APIClient()
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client


# ── Model fixtures ─────────────────────────────────────────────────────────────

@pytest.fixture
def sample_event(db) -> Event:
    """An upcoming event with 100 seats."""
    return Event.objects.create(
        title='PyCon India 2025',
        venue='NIMHANS Convention Centre, Bangalore',
        date=datetime.date(2025, 9, 20),
        total_seats=100,
        available_seats=100,
        status='upcoming',
    )


@pytest.fixture
def completed_event(db) -> Event:
    """A completed event — not bookable."""
    return Event.objects.create(
        title='Old Conference',
        venue='Some Venue',
        date=datetime.date(2024, 1, 1),
        total_seats=50,
        available_seats=0,
        status='completed',
    )


@pytest.fixture
def sample_reservation(db, sample_event) -> Reservation:
    """A confirmed reservation for 2 seats on sample_event."""
    sample_event.available_seats -= 2
    sample_event.save()
    return Reservation.objects.create(
        event=sample_event,
        attendee_name='Priya Sharma',
        attendee_email='priya@example.com',
        seats_reserved=2,
        status='confirmed',
    )


@pytest.fixture
def cancelled_reservation(db, sample_event) -> Reservation:
    """An already-cancelled reservation."""
    return Reservation.objects.create(
        event=sample_event,
        attendee_name='Rahul Verma',
        attendee_email='rahul@example.com',
        seats_reserved=1,
        status='cancelled',
    )
