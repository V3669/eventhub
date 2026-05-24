"""
EventHub custom DRF permissions.

Design notes (ISP):
- Each permission class is narrow in purpose. ViewSets import only what they
  need rather than depending on a single monolithic permission class.
- IsAuthenticatedOrReadOnly  → EventViewSet  (public reads, auth writes)
- IsAuthenticated            → ReservationViewSet (all actions require auth)
Both are provided by DRF and re-exported here for a single import point,
making it easy to swap or extend without touching ViewSets.
"""

from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly

__all__ = ['IsAuthenticated', 'IsAuthenticatedOrReadOnly']
