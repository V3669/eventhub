"""
EventHub DRF serializers.

Design notes:
- Serializers are responsible only for data validation and shape transformation
  (SRP). No business logic lives here.
- Business rules (seat deduction, status transitions) are the responsibility of
  the service layer, called from the ViewSets.
"""

from rest_framework import serializers

from .models import Event, Reservation


class EventSerializer(serializers.ModelSerializer):

    reservations_count = serializers.SerializerMethodField()

    class Meta:
        model  = Event
        fields = [
            'id', 'title', 'venue', 'date',
            'total_seats', 'available_seats', 'status',
            'created_at', 'reservations_count',
        ]

    def get_reservations_count(self, obj: Event) -> int:
        """Return the count of confirmed (non-cancelled) reservations."""
        return obj.reservations.filter(status='confirmed').count()

    def validate(self, data: dict) -> dict:
        available = data.get('available_seats', 0)
        total     = data.get('total_seats', 0)

        if available > total:
            raise serializers.ValidationError(
                'available_seats cannot exceed total_seats.'
            )

        return data


class ReservationSerializer(serializers.ModelSerializer):

    class Meta:
        model        = Reservation
        fields       = [
            'id', 'event', 'attendee_name', 'attendee_email',
            'seats_reserved', 'status', 'created_at',
        ]
        read_only_fields = ['status', 'created_at']

    def validate_seats_reserved(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError('Must reserve at least 1 seat.')
        return value

    def validate(self, data: dict) -> dict:
        # Business logic (is_bookable, has_seats) is handled by the service layer
        # This keeps serializers focused on data shape validation (SRP)
        return data
