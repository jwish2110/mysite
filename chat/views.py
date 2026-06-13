import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from . import llm


def chat_page(request):
    return render(request, "chat/chat.html")


@csrf_exempt
@require_http_methods(["POST"])
def chat_api(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Request body must be valid JSON."}, status=400)

    message = (body.get("message") or "").strip()
    if not message:
        return JsonResponse({"error": "message is required."}, status=400)

    history = request.session.get("history", [])
    if not isinstance(history, list):
        history = []

    try:
        reply = llm.chat(message, history=history)
    except Exception as e:  # noqa: BLE001
        return JsonResponse({"error": str(e)}, status=500)

    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": reply})
    request.session["history"] = history
    request.session.modified = True

    return JsonResponse({"reply": reply})


@csrf_exempt
@require_http_methods(["POST"])
def clear_chat_history(request):
    request.session["history"] = []
    request.session.modified = True
    return JsonResponse({"ok": True})
