
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),

    path("register/", views.register, name="register"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),

    path("dashboard/", views.dashboard, name="dashboard"),

    # Main social feed
    path("feed/", views.feed, name="feed"),
    path("feed/create/", views.create_post, name="create_post"),
    path("feed/like/<int:post_id>/", views.like_post, name="like_post"),
    path("feed/comment/<int:post_id>/", views.comment_post, name="comment_post"),

    # Stories
    path("stories/create/", views.create_story, name="create_story"),
    path("stories/<int:story_id>/", views.view_story, name="view_story"),
    path("stories/<int:story_id>/delete/", views.delete_story, name="delete_story"),

    # Profiles and following
    path("profile/<str:username>/", views.profile, name="profile"),
    path("profile/<str:username>/follow/", views.follow_user, name="follow_user"),
    path("profile/<str:username>/unfollow/", views.unfollow_user, name="unfollow_user"),

    # Private messaging
    path("messages/", views.messages_inbox, name="messages_inbox"),
    path("messages/<str:username>/", views.message_conversation, name="message_conversation"),

    # Study
    path("study/", views.study, name="study"),
    path("study/upload/", views.upload_study_resource, name="upload_study_resource"),

    # Explore
    path("explore/", views.explore, name="explore"),
    path("explore/search/", views.explore_search, name="explore_search"),
]
