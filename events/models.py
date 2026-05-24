"""
EventHub data models.

Design notes:
- Business-rule helper methods (is_bookable, has_seats, is_cancelled) live on
  the model — encapsulating invariants where the data lives (OOP encapsulation).
- The service layer calls these helpers rather than duplicating conditional logic.
"""

from django.db import models


class Event(models.Model):

    STATUS_CHOICES = [
        ('upcoming',  'Upcoming'),
        ('ongoing',   'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    title           = models.CharField(max_length=200)
    venue           = models.CharField(max_length=200)
    date            = models.DateField()
    total_seats     = models.PositiveIntegerField()
    available_seats = models.PositiveIntegerField()
    status          = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='upcoming'
    )
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date']

    def __str__(self) -> str:
        return f"{self.title} at {self.venue}"

    # ── Domain helper methods (encapsulation) ─────────────────────────────────

    def is_bookable(self) -> bool:
        """Return True only when the event is in a state that accepts new reservations."""
        return self.status in ('upcoming', 'ongoing')

    def has_seats(self, count: int) -> bool:
        """Return True if at least `count` seats are still available."""
        return self.available_seats >= count


class Reservation(models.Model):

    STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    ]

    event          = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name='reservations'
    )
    attendee_name  = models.CharField(max_length=200)
    attendee_email = models.EmailField()
    seats_reserved = models.PositiveIntegerField()
    status         = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='confirmed'
    )
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"{self.attendee_name} - {self.event.title} ({self.seats_reserved} seats)"

    # ── Domain helper methods (encapsulation) ─────────────────────────────────

    def is_cancelled(self) -> bool:
        """Return True if this reservation has already been cancelled."""
        return self.status == 'cancelled'
