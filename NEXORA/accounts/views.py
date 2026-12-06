
import json
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Q
from django.utils import timezone

from .models import (
    Profile,
    Follow,
    Post,
    Like,
    Comment,
    Story,
    DirectMessage,
    StudyResource,
)


# =========================================================
# HOME
# =========================================================

def home(request):
    return render(request, "home.html")


# =========================================================
# REGISTER
# =========================================================

def register(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")

        if not username or not password:
            messages.error(request, "Username and password are required.")
            return render(request, "register.html")

        if password != password2:
            messages.error(request, "Passwords do not match.")
            return render(request, "register.html")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, "register.html")

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        Profile.objects.get_or_create(user=user)

        messages.success(request, "Account created successfully!")
        return redirect("login")

    return render(request, "register.html")


# =========================================================
# LOGIN — GO DIRECTLY TO FEED
# =========================================================

def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("feed")

        return render(request, "login.html", {
            "error": "Invalid username or password."
        })

    return render(request, "login.html")


# =========================================================
# DASHBOARD — REDIRECT TO FEED
# =========================================================

@login_required(login_url="/login/")
def dashboard(request):
    return redirect("feed")


# =========================================================
# LOGOUT
# =========================================================

@login_required(login_url="/login/")
def user_logout(request):
    logout(request)
    return redirect("login")


# =========================================================
# NEXORA FEED
# =========================================================

@login_required(login_url="/login/")
def feed(request):
    posts = Post.objects.select_related(
        "author"
    ).prefetch_related(
        "comments",
        "likes",
        "post_likes"
    ).order_by("-created_at")

    stories = Story.objects.filter(
        expires_at__gt=timezone.now()
    ).select_related("author").order_by("-created_at")

    suggestions = User.objects.exclude(
        id=request.user.id
    ).exclude(
        id__in=Follow.objects.filter(
            follower=request.user
        ).values_list("following_id", flat=True)
    ).order_by("?")[:8]

    unread_messages = DirectMessage.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    user_profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    return render(request, "feed.html", {
        "posts": posts,
        "stories": stories,
        "suggestions": suggestions,
        "unread_messages": unread_messages,
        "user_profile": user_profile,
    })


# =========================================================
# CREATE POST
# =========================================================

@login_required(login_url="/login/")
def create_post(request):
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        media = request.FILES.get("media")

        if not content and not media:
            messages.error(request, "Your post cannot be empty.")
            return redirect("feed")

        Post.objects.create(
            author=request.user,
            content=content,
            media=media
        )

        messages.success(request, "Post published successfully!")

    return redirect("feed")


# =========================================================
# LIKE POST
# =========================================================

@login_required(login_url="/login/")
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == "POST":
        like, created = Like.objects.get_or_create(
            user=request.user,
            post=post
        )

        if not created:
            like.delete()

    return redirect("feed")


# =========================================================
# COMMENT POST
# =========================================================

@login_required(login_url="/login/")
def comment_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == "POST":
        text = request.POST.get("text", "").strip()

        if text:
            Comment.objects.create(
                user=request.user,
                post=post,
                text=text
            )

    return redirect("feed")


# =========================================================
# FOLLOW USER
# =========================================================

@login_required(login_url="/login/")
def follow_user(request, username):
    user_to_follow = get_object_or_404(User, username=username)

    if user_to_follow != request.user:
        Follow.objects.get_or_create(
            follower=request.user,
            following=user_to_follow
        )

    return redirect("profile", username=username)


# =========================================================
# UNFOLLOW USER
# =========================================================

@login_required(login_url="/login/")
def unfollow_user(request, username):
    user_to_unfollow = get_object_or_404(User, username=username)

    Follow.objects.filter(
        follower=request.user,
        following=user_to_unfollow
    ).delete()

    return redirect("profile", username=username)


# =========================================================
# PROFILE
# =========================================================

@login_required(login_url="/login/")
def profile(request, username):
    profile_user = get_object_or_404(User, username=username)

    user_profile, created = Profile.objects.get_or_create(
        user=profile_user
    )

    posts = Post.objects.filter(
        author=profile_user
    ).order_by("-created_at")

    followers_count = Follow.objects.filter(
        following=profile_user
    ).count()

    following_count = Follow.objects.filter(
        follower=profile_user
    ).count()

    is_following = Follow.objects.filter(
        follower=request.user,
        following=profile_user
    ).exists()

    return render(request, "profile.html", {
        "profile_user": profile_user,
        "profile": user_profile,
        "posts": posts,
        "followers_count": followers_count,
        "following_count": following_count,
        "is_following": is_following,
    })


# =========================================================
# PRIVATE MESSAGING — INBOX
# =========================================================

@login_required(login_url="/login/")
def messages_inbox(request):
    user_messages = DirectMessage.objects.filter(
        Q(sender=request.user) | Q(recipient=request.user)
    ).select_related("sender", "recipient").order_by("-created_at")

    contacts = {}
    for message in user_messages:
        other_user = (
            message.recipient
            if message.sender_id == request.user.id
            else message.sender
        )

        if other_user.id not in contacts:
            contacts[other_user.id] = {
                "user": other_user,
                "last_message": message,
                "unread": DirectMessage.objects.filter(
                    sender=other_user,
                    recipient=request.user,
                    is_read=False
                ).count()
            }

    return render(request, "messages.html", {
        "contacts": list(contacts.values()),
        "unread_messages": DirectMessage.objects.filter(
            recipient=request.user,
            is_read=False
        ).count(),
    })


# =========================================================
# PRIVATE MESSAGING — CONVERSATION
# =========================================================

@login_required(login_url="/login/")
def message_conversation(request, username):
    other_user = get_object_or_404(User, username=username)

    if other_user == request.user:
        return redirect("messages_inbox")

    conversation_messages = DirectMessage.objects.filter(
        Q(sender=request.user, recipient=other_user) |
        Q(sender=other_user, recipient=request.user)
    ).select_related("sender", "recipient").order_by("created_at")

    if request.method == "POST":
        body = request.POST.get("body", "").strip()

        if body:
            DirectMessage.objects.create(
                sender=request.user,
                recipient=other_user,
                body=body
            )

        return redirect("message_conversation", username=username)

    DirectMessage.objects.filter(
        sender=other_user,
        recipient=request.user,
        is_read=False
    ).update(is_read=True)

    return render(request, "message_conversation.html", {
        "other_user": other_user,
        "conversation_messages": conversation_messages,
    })


# =========================================================
# STUDY — RESOURCE LIBRARY
# =========================================================

@login_required(login_url="/login/")
def study(request):
    resources = StudyResource.objects.select_related(
        "uploader"
    ).order_by("-created_at")

    subjects = StudyResource.objects.values_list(
        "subject", flat=True
    ).distinct()

    return render(request, "study.html", {
        "resources": resources,
        "subjects": subjects,
    })


# =========================================================
# STUDY — UPLOAD RESOURCE
# =========================================================

@login_required(login_url="/login/")
def upload_study_resource(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        subject = request.POST.get("subject", "").strip()
        description = request.POST.get("description", "").strip()
        uploaded_file = request.FILES.get("file")
        external_link = request.POST.get("external_link", "").strip()

        if not title or not subject:
            messages.error(request, "Title and subject are required.")
            return redirect("study")

        if not uploaded_file and not external_link:
            messages.error(
                request,
                "Upload a file or provide an external link."
            )
            return redirect("study")

        StudyResource.objects.create(
            uploader=request.user,
            title=title,
            subject=subject,
            description=description,
            file=uploaded_file,
            external_link=external_link
        )

        messages.success(request, "Study resource uploaded.")

    return redirect("study")


# =========================================================
# EXPLORE — PUBLIC IMAGE SEARCH
# =========================================================

def _fetch_json(url):
    try:
        api_request = Request(
            url,
            headers={
                "User-Agent": "NEXORA/1.0 (web discovery application)"
            }
        )

        with urlopen(api_request, timeout=8) as response:
            return json.loads(response.read().decode("utf-8"))

    except Exception:
        return {}


def _search_photos(query, limit=18):
    if not query:
        return []

    url = (
        "https://commons.wikimedia.org/w/api.php"
        "?action=query"
        "&generator=search"
        f"&gsrsearch={quote_plus(query)}"
        "&gsrnamespace=6"
        f"&gsrlimit={int(limit)}"
        "&prop=imageinfo"
        "&iiprop=url|extmetadata"
        "&iiurlwidth=700"
        "&format=json"
    )

    data = _fetch_json(url)
    pages = data.get("query", {}).get("pages", {})
    photos = []

    for page in pages.values():
        imageinfo_list = page.get("imageinfo", [])

        if not imageinfo_list:
            continue

        info = imageinfo_list[0]
        image_url = info.get("thumburl") or info.get("url")

        if not image_url:
            continue

        metadata = info.get("extmetadata", {})
        description = metadata.get(
            "ImageDescription", {}
        ).get("value", "")

        page_title = page.get("title", "Image")

        photos.append({
            "title": page_title.removeprefix("File:"),
            "image": image_url,
            "description": (
                description[:300]
                if description
                else "Image from Wikimedia Commons."
            ),
            "url": (
                "https://commons.wikimedia.org/wiki/"
                + quote_plus(page_title.replace(" ", "_"))
            ),
        })

    return photos


def _artist_cards():
    artists = [
        {
            "name": "The Weeknd",
            "search": "The Weeknd singer portrait",
            "description": "Music • R&B • Pop"
        },
        {
            "name": "Drake",
            "search": "Drake musician portrait",
            "description": "Hip-Hop • R&B"
        },
        {
            "name": "Billie Eilish",
            "search": "Billie Eilish singer portrait",
            "description": "Pop • Alternative"
        },
        {
            "name": "Bruno Mars",
            "search": "Bruno Mars singer portrait",
            "description": "Pop • Soul"
        },
        {
            "name": "Taylor Swift",
            "search": "Taylor Swift singer portrait",
            "description": "Pop • Songwriter"
        },
        {
            "name": "Burna Boy",
            "search": "Burna Boy musician portrait",
            "description": "Afrobeats • African Music"
        },
        {
            "name": "Wizkid",
            "search": "Wizkid musician portrait",
            "description": "Afrobeats • Afropop"
        },
        {
            "name": "Tems",
            "search": "Tems singer portrait",
            "description": "R&B • Afrobeats"
        },
    ]

    cards = []

    for artist in artists:
        images = _search_photos(artist["search"], 1)

        cards.append({
            "name": artist["name"],
            "description": artist["description"],
            "image": images[0]["image"] if images else "",
        })

    return cards


@login_required(login_url="/login/")
def explore(request):
    query = request.GET.get("q", "").strip()
    search_type = request.GET.get("type", "web").strip().lower()

    if query and search_type != "images":
        return redirect(
            "https://www.bing.com/search?q=" + quote_plus(query)
        )

    if query and search_type == "images":
        photos = _search_photos(query, 30)

        return render(request, "explore.html", {
            "query": query,
            "search_mode": True,
            "search_type": "images",
            "books": [],
            "photos": photos,
            "discoveries": [],
            "story_books": [],
            "unknown_books": [],
            "science_books": [],
            "artists": [],
        })

    sections = [
        {
            "name": "House & Interior Design",
            "icon": "🏠",
            "query": "modern house interior architecture design"
        },
        {
            "name": "Mountains & Hills",
            "icon": "⛰️",
            "query": "mountains hills landscape nature"
        },
        {
            "name": "Lakes & Oceans",
            "icon": "🌊",
            "query": "ocean lake sea water landscape"
        },
        {
            "name": "Ships & The Sea",
            "icon": "🚢",
            "query": "ships boats ocean harbor"
        },
        {
            "name": "Wallpaper Inspiration",
            "icon": "🎨",
            "query": "beautiful wallpaper digital art abstract"
        },
        {
            "name": "The Unknown",
            "icon": "🌌",
            "query": "space galaxy mysterious universe"
        },
    ]

    discoveries = []

    for section in sections:
        discoveries.append({
            "name": section["name"],
            "icon": section["icon"],
            "photos": _search_photos(section["query"], 8),
        })

    return render(request, "explore.html", {
        "query": "",
        "search_mode": False,
        "search_type": "web",
        "books": [],
        "photos": [],
        "discoveries": discoveries,
        "story_books": [],
        "unknown_books": [],
        "science_books": [],
        "artists": _artist_cards(),
    })


@login_required(login_url="/login/")
def explore_search(request):
    return explore(request)


# =========================================================
# STORIES
# =========================================================

@login_required(login_url="/login/")
def create_story(request):
    if request.method == "POST":
        media = request.FILES.get("media")
        caption = request.POST.get("caption", "").strip()

        if media:
            Story.objects.create(
                author=request.user,
                media=media,
                caption=caption
            )
            messages.success(request, "Your story was published!")
        else:
            messages.error(request, "Please select a photo or video.")

    return redirect("feed")


@login_required(login_url="/login/")
def view_story(request, story_id):
    story = get_object_or_404(
        Story,
        id=story_id,
        expires_at__gt=timezone.now()
    )

    return render(request, "story.html", {
        "story": story
    })


@login_required(login_url="/login/")
def delete_story(request, story_id):
    if request.method == "POST":
        story = get_object_or_404(
            Story,
            id=story_id,
            author=request.user
        )

        story.delete()
        messages.success(request, "Story deleted.")

    return redirect("feed")
