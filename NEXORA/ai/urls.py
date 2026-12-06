
from django.urls import path
from . import views

urlpatterns = [
    path("", views.ai_home, name="ai_home"),
    path("chat/", views.ai_chat, name="ai_chat"),
]
