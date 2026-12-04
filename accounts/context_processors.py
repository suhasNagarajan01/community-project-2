import json
from django.db.models import Q
from notifications.models import Notification
from chat.models import ChatMessage

def user_theme_context(request):
    """
    Supplies the single unified Emerald Green & White theme, dark/light mode,
    per-user unread notifications & chat counts, and signed-out profile hint.
    """
    theme = 'green'  # Single unified brand theme
    mode = 'light'
    unread_notifications_count = 0
    unread_chat_count = 0
    last_profile = None

    if request.user.is_authenticated:
        mode = getattr(request.user, 'color_mode', 'light')
        try:
            unread_notifications_count = Notification.objects.filter(recipient=request.user, is_read=False).count()
            unread_chat_count = ChatMessage.objects.filter(
                Q(conversation__contractor=request.user) | Q(conversation__worker=request.user),
                is_read=False
            ).exclude(sender=request.user).count()
        except Exception:
            unread_notifications_count = 0
            unread_chat_count = 0
    else:
        mode = request.session.get('color_mode', 'light')
        raw_hint = request.get_signed_cookie('rojgarsetu_last_profile', default=None)
        if raw_hint:
            try:
                last_profile = json.loads(raw_hint)
            except Exception:
                last_profile = None

    return {
        'current_theme': theme,
        'current_mode': mode,
        'unread_notifications_count': unread_notifications_count,
        'unread_chat_count': unread_chat_count,
        'last_profile': last_profile,
    }
