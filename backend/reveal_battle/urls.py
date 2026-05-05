from django.contrib import admin
from django.urls import path
from game.views import room_create, room_join, room_status

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/rooms/create/', room_create, name='room-create'),
    path('api/rooms/join/', room_join, name='room-join'),
    path('api/rooms/<str:code>/status/', room_status, name='room-status'),
]
