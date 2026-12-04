from django.db import models
from django.conf import settings

class Conversation(models.Model):
    contractor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='contractor_chats')
    worker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='worker_chats')
    job = models.ForeignKey('jobs.Job', on_delete=models.SET_NULL, null=True, blank=True, related_name='chat_conversations')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('contractor', 'worker', 'job')
        ordering = ['-updated_at']

<<<<<<< HEAD
    def get_other_user(self, current_user):
        if current_user == self.contractor:
            return self.worker
        return self.contractor

=======
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
    def __str__(self):
        return f"Chat: {self.contractor.username} & {self.worker.username}"


class ChatMessage(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
<<<<<<< HEAD
    message = models.TextField(blank=True)
    attachment = models.ImageField(upload_to='chat_photos/', blank=True, null=True)
    reply_to = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='replies')
=======
    message = models.TextField()
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
    is_read = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
<<<<<<< HEAD
        preview = self.message[:30] if self.message else "[Photo]"
        return f"{self.sender.username}: {preview}"
=======
        return f"{self.sender.username}: {self.message[:30]}"
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
