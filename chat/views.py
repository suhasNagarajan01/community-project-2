<<<<<<< HEAD
import os
=======
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
<<<<<<< HEAD
from django.views.decorators.http import require_POST
=======
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
from .models import Conversation, ChatMessage
from accounts.models import User
from jobs.models import Job
from notifications.models import Notification

<<<<<<< HEAD
ALLOWED_CHAT_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
MAX_CHAT_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB

@login_required
def chat_list_view(request):
    """Lists all active WhatsApp-style chat conversations strictly scoped to the logged in user."""
    user = request.user
    search_q = request.GET.get('q', '').strip()

    conversations = list(
        Conversation.objects.filter(Q(contractor=user) | Q(worker=user))
        .select_related('contractor', 'worker', 'job')
        .prefetch_related('messages__sender')
        .order_by('-updated_at')
    )

    filtered = []
    for conv in conversations:
        conv.other_person = conv.get_other_user(user)
        msgs = list(conv.messages.all())
        conv.last_msg = msgs[-1] if msgs else None
        conv.unread_count = sum(1 for m in msgs if not m.is_read and m.sender_id != user.id)

        if search_q:
            name_match = search_q.lower() in (conv.other_person.get_full_name() or conv.other_person.username).lower()
            job_match = conv.job and search_q.lower() in conv.job.title.lower()
            if not (name_match or job_match):
                continue
        filtered.append(conv)

    # Provide quick contacts so user can start a new WhatsApp chat directly from /chat/
    existing_partner_ids = {c.other_person.id for c in conversations}
    if user.is_worker:
        quick_contacts = User.objects.filter(role='CONTRACTOR').exclude(id=user.id).exclude(id__in=existing_partner_ids)[:6]
    else:
        quick_contacts = User.objects.filter(role='WORKER').exclude(id=user.id).exclude(id__in=existing_partner_ids)[:6]

    return render(request, 'chat/chat_list.html', {
        'conversations': filtered,
        'search_q': search_q,
        'quick_contacts': quick_contacts,
=======
@login_required
def chat_list_view(request):
    """Lists all active chat conversations for the logged in user."""
    user = request.user
    conversations = Conversation.objects.filter(
        Q(contractor=user) | Q(worker=user)
    ).select_related('contractor', 'worker', 'job').order_by('-updated_at')

    return render(request, 'chat/chat_list.html', {
        'conversations': conversations
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
    })


@login_required
def chat_detail_view(request, conversation_id):
<<<<<<< HEAD
    """WhatsApp-style chat room supporting text, photo attachments, replies, read receipts, and live polling."""
=======
    """Chat room between Contractor and Worker with HTMX live message exchange."""
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
    user = request.user
    conversation = get_object_or_404(
        Conversation.objects.select_related('contractor', 'worker', 'job'),
        id=conversation_id
    )

    if user != conversation.contractor and user != conversation.worker:
        messages.error(request, "Access denied to this conversation.")
        return redirect('chat_list')

<<<<<<< HEAD
    # Mark received unread messages as read (blue double-ticks)
=======
    # Mark received unread messages as read
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
    conversation.messages.filter(~Q(sender=user), is_read=False).update(is_read=True)

    other_user = conversation.worker if user == conversation.contractor else conversation.contractor

    if request.method == 'POST':
        text = request.POST.get('message', '').strip()
<<<<<<< HEAD
        attachment = request.FILES.get('attachment')
        reply_to_id = request.POST.get('reply_to_id', '').strip()
        reply_to_obj = None

        if reply_to_id:
            reply_to_obj = ChatMessage.objects.filter(id=reply_to_id, conversation=conversation).first()

        if attachment:
            ext = os.path.splitext(attachment.name)[1].lower()
            if ext not in ALLOWED_CHAT_EXTS or attachment.size > MAX_CHAT_IMAGE_SIZE:
                messages.error(request, "Invalid image or file exceeds 5 MB limit.")
                return redirect('chat_detail', conversation_id=conversation.id)

        if text or attachment:
            new_msg = ChatMessage.objects.create(
                conversation=conversation,
                sender=user,
                message=text,
                attachment=attachment,
                reply_to=reply_to_obj
            )
            conversation.save()  # triggers updated_at auto_now

            notif_preview = text[:80] if text else "📷 Sent a photo"
            Notification.objects.create(
                recipient=other_user,
                title=f"Message from {user.get_full_name() or user.username}",
                message=notif_preview,
=======
        if text:
            new_msg = ChatMessage.objects.create(
                conversation=conversation,
                sender=user,
                message=text
            )
            conversation.save() # triggers updated_at auto_now

            # Notification to recipient
            Notification.objects.create(
                recipient=other_user,
                title=f"Message from {user.get_full_name() or user.username}",
                message=text[:80],
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
                notification_type='CHAT_MESSAGE',
                link=f"/chat/{conversation.id}/"
            )

            if request.headers.get('HX-Request'):
                return render(request, 'chat/partials/single_message.html', {'message': new_msg, 'user': user})

        return redirect('chat_detail', conversation_id=conversation.id)

<<<<<<< HEAD
    chat_messages = conversation.messages.select_related('sender', 'reply_to', 'reply_to__sender').all()
=======
    chat_messages = conversation.messages.select_related('sender').all()
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10

    if request.headers.get('HX-Request') and request.GET.get('poll') == 'true':
        return render(request, 'chat/partials/message_stream.html', {
            'messages': chat_messages,
            'user': user
        })

    return render(request, 'chat/chat_detail.html', {
        'conversation': conversation,
        'other_user': other_user,
        'messages': chat_messages,
    })


@login_required
<<<<<<< HEAD
@require_POST
def delete_message_view(request, message_id):
    """Allows a user to delete only their own sent message."""
    msg = get_object_or_404(ChatMessage, pk=message_id, sender=request.user)
    conv_id = msg.conversation_id
    msg.delete()
    if request.headers.get('HX-Request'):
        return render(request, 'chat/partials/message_stream.html', {
            'messages': ChatMessage.objects.filter(conversation_id=conv_id).select_related('sender', 'reply_to', 'reply_to__sender'),
            'user': request.user
        })
    return redirect('chat_detail', conversation_id=conv_id)


@login_required
def start_chat_view(request, other_user_id, job_id=None):
    """Initiates or resumes a chat between two distinct participants."""
    user = request.user
    other_user = get_object_or_404(User, pk=other_user_id)
    if other_user == user:
        messages.warning(request, "You cannot start a chat with yourself.")
        return redirect('chat_list')

=======
def start_chat_view(request, other_user_id, job_id=None):
    """Initiates or resumes a chat between a contractor and a worker."""
    user = request.user
    other_user = get_object_or_404(User, pk=other_user_id)
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
    job = get_object_or_404(Job, pk=job_id) if job_id else None

    if user.is_contractor:
        contractor = user
        worker = other_user
    else:
        worker = user
        contractor = other_user

    conversation, _ = Conversation.objects.get_or_create(
        contractor=contractor,
        worker=worker,
        job=job
    )
    return redirect('chat_detail', conversation_id=conversation.id)
