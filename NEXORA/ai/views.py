
import json
import urllib.request
import urllib.error

from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

from .models import Conversation, Message


# ==========================================
# NEXORA AI CONFIGURATION
# ==========================================

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
AI_MODEL = "llama3.2:latest"

SYSTEM_PROMPT = """
You are NEXORA AI, an intelligent general-purpose AI assistant.

Help users with:
- General knowledge
- Mathematics and science
- Physics, chemistry and biology
- Economics and business
- Programming and software development
- Python, Django, HTML, CSS and JavaScript
- Education and academic assistance
- Technology, history and geography
- Writing and problem solving

Instructions:
1. Understand the user's question.
2. Give accurate and useful answers.
3. Explain difficult concepts step by step.
4. Provide examples when useful.
5. Write clean programming code.
6. Remember previous messages in the conversation.
7. Admit when you are uncertain.
8. Never pretend to have searched the internet.
9. Be professional and conversational.

You are NEXORA AI.
"""


# ==========================================
# OLLAMA INTELLIGENCE ENGINE
# ==========================================

def nexora_response(question, conversation=None):

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    # Load previous conversation messages
    if conversation:

        history = Message.objects.filter(
            conversation=conversation
        ).order_by("-id")[:12]

        history = list(reversed(history))

        for item in history:

            if item.sender == "user":
                role = "user"

            elif item.sender == "ai":
                role = "assistant"

            else:
                continue

            messages.append({
                "role": role,
                "content": item.content
            })

    # Add the current question
    messages.append({
        "role": "user",
        "content": question
    })

    payload = {
        "model": AI_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.7,
            "num_ctx": 2048
        }
    }

    try:

        request_data = json.dumps(payload).encode("utf-8")

        req = urllib.request.Request(
            OLLAMA_URL,
            data=request_data,
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        with urllib.request.urlopen(
            req,
            timeout=180
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

        answer = result.get(
            "message", {}
        ).get("content", "").strip()

        if not answer:
            return "I could not generate a response. Please try again."

        return answer

    except (urllib.error.URLError, TimeoutError):

        return None

    except (
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError
    ):

        return None


# ==========================================
# NEXORA AI HOME
# ==========================================

@login_required(login_url="/login/")
def ai_home(request):

    return render(request, "ai/ai.html")


# ==========================================
# NEXORA AI CHAT API
# ==========================================

@login_required(login_url="/login/")
def ai_chat(request):

    if request.method != "POST":

        return JsonResponse({
            "success": False,
            "error": "Only POST requests are allowed."
        }, status=405)

    question = request.POST.get(
        "message", ""
    ).strip()

    if not question:

        return JsonResponse({
            "success": False,
            "error": "Please enter a message."
        }, status=400)

    # Retrieve existing conversation
    conversation_id = (
        request.POST.get("conversation_id")
        or request.session.get("nexora_conversation_id")
    )

    conversation = None

    if conversation_id:

        conversation = Conversation.objects.filter(
            id=conversation_id,
            user=request.user
        ).first()

    # Create a new conversation when necessary
    if conversation is None:

        conversation = Conversation.objects.create(
            user=request.user
        )

    request.session["nexora_conversation_id"] = conversation.id

    # Generate answer using Ollama
    answer = nexora_response(
        question,
        conversation=conversation
    )

    if answer is None:

        return JsonResponse({
            "success": False,
            "error": (
                "NEXORA AI cannot connect to Ollama. "
                "Please make sure Ollama is running."
            )
        }, status=503)

    # Save user's message
    Message.objects.create(
        conversation=conversation,
        sender="user",
        content=question
    )

    # Save AI response
    Message.objects.create(
        conversation=conversation,
        sender="ai",
        content=answer
    )

    return JsonResponse({
        "success": True,
        "response": answer,
        "conversation_id": conversation.id
    })
