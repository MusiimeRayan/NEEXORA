from django.contrib import admin
from .models import Profile, Post, Follow, Like, Comment


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "location",
        "is_private",
        "created_at",
    )

    search_fields = (
        "user__username",
        "user__email",
    )

    list_filter = (
        "is_private",
        "created_at",
    )


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        "author",
        "content",
        "created_at",
    )

    search_fields = (
        "author__username",
        "content",
    )

    list_filter = (
        "created_at",
    )

    ordering = (
        "-created_at",
    )


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = (
        "follower",
        "following",
        "created_at",
    )

    search_fields = (
        "follower__username",
        "following__username",
    )

    ordering = (
        "-created_at",
    )


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "post",
        "created_at",
    )

    search_fields = (
        "user__username",
    )

    ordering = (
        "-created_at",
    )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "post",
        "text",
        "created_at",
    )

    search_fields = (
        "user__username",
        "text",
    )

    ordering = (
        "-created_at",
    )