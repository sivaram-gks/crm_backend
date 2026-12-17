from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'^(?:ws/)?course/$', consumers.CourseDetails.as_asgi()),
    re_path(r'^(?:ws/)?notification/$', consumers.NotificationConsumer.as_asgi()),
    re_path(r'^(?:ws/)?reminder/$', consumers.ReminderNotificationConsumer.as_asgi()),
    re_path(r'^(?:ws/)?lead_pool/$', consumers.OnDemandPoolConsumer.as_asgi()),
]