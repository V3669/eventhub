"""
EventHub ViewSets.

Design notes:
- ViewSets are thin HTTP translators (SRP): they validate input via serializers,
  delegate business logic to ReservationService, and map domain exceptions to
  HTTP responses.
- DIP: ViewSets depend on AbstractReservationService (the abstraction) injected
  at construction time, making them independent of the concrete implementation.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .exceptions import (
    EventNotBookableError,
    InsufficientSeatsError,
    ReservationAlreadyCancelledError,
)
from .models import Event, Reservation
from .permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from .serializers import EventSerializer, ReservationSerializer
from .services import AbstractReservationService, ReservationService


class EventViewSet(viewsets.ModelViewSet):
    """
    CRUD ViewSet for Event resources.

    GET  requests are open (no auth required).
    POST / PUT / PATCH / DELETE require authentication.

    Query parameters:
        ?status=<upcoming|ongoing|completed|cancelled>
        ?venue=<partial string, case-insensitive>
    """

    serializer_class   = EventSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset     = Event.objects.all()
        status_param = self.request.query_params.get('status')
        venue_param  = self.request.query_params.get('venue')

        if status_param:
            queryset = queryset.filter(status=status_param)

        if venue_param:
            queryset = queryset.filter(venue__icontains=venue_param)

        return queryset


class ReservationViewSet(viewsets.ModelViewSet):
    """
    CRUD ViewSet for Reservation resources.

    All actions require authentication.

    Query parameters:
        ?event_id=<int>

    Custom actions:
        POST /reservations/{id}/cancel/
    """

    serializer_class   = ReservationSerializer
    permission_classes = [IsAuthenticated]

    def __init__(self, service: AbstractReservationService = None, **kwargs):
        super().__init__(**kwargs)
        self._service: AbstractReservationService = service or ReservationService()

    def get_queryset(self):
        queryset = Reservation.objects.select_related('event').all()
        event_id = self.request.query_params.get('event_id')

        if event_id:
            queryset = queryset.filter(event_id=event_id)

        return queryset

    def create(self, request, *args, **kwargs):
        """Override create to return the persisted reservation from the service."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        event          = serializer.validated_data['event']
        validated_data = serializer.validated_data

        try:
            reservation = self._service.create_reservation(event, validated_data)
        except (EventNotBookableError, InsufficientSeatsError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        output_serializer = self.get_serializer(reservation)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """
        Cancel a reservation and restore its seats to the event.

        URL: POST /api/reservations/{id}/cancel/
        """
        reservation = self.get_object()

        try:
            updated_reservation = self._service.cancel_reservation(reservation)
        except ReservationAlreadyCancelledError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(updated_reservation)
        return Response(serializer.data, status=status.HTTP_200_OK)
