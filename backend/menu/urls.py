from django.urls import path
from .views import VenueListView, VenueMenuView, VenueOrderCreateView, VenueWaiterCallView

urlpatterns = [
    path('venues/', VenueListView.as_view(), name='venue-list'),
    path('venues/<slug:slug>/menu/', VenueMenuView.as_view(), name='venue-menu'),
    path('venues/<slug:slug>/orders/', VenueOrderCreateView.as_view(), name='venue-order-create'),
    path('venues/<slug:slug>/waiter/', VenueWaiterCallView.as_view(), name='venue-waiter-call'),
]
