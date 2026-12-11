import logging
from datetime import datetime, timezone
from django.conf import settings

logger = logging.getLogger(__name__)

_mongo_client = None


def get_mongo_client():
    """Returns a cached PyMongo MongoClient when MONGODB_URI is configured, else None."""
    global _mongo_client
    uri = getattr(settings, 'MONGODB_URI', '') or ''
    if not uri or 'REPLACE_WITH_YOUR_CLUSTER' in uri:
        return None

    if _mongo_client is None:
        try:
            from pymongo import MongoClient
            _mongo_client = MongoClient(
                uri,
                serverSelectionTimeoutMS=3000,
                connectTimeoutMS=3000,
            )
        except Exception as exc:
            logger.warning("Failed to initialize MongoDB client: %s", exc)
            return None
    return _mongo_client


def get_mongo_db():
    """Returns the configured MongoDB database handle, or None if not configured."""
    client = get_mongo_client()
    if client is None:
        return None
    db_name = getattr(settings, 'MONGODB_DB_NAME', 'rojgarsetu') or 'rojgarsetu'
    return client[db_name]


def mongo_ping():
    """Pings MongoDB Atlas and returns (ok: bool, detail: str)."""
    uri = getattr(settings, 'MONGODB_URI', '') or ''
    if not uri:
        return False, "MONGODB_URI is not set in environment/.env"
    if 'REPLACE_WITH_YOUR_CLUSTER' in uri:
        return False, "MONGODB_URI still contains placeholder cluster hostname"

    client = get_mongo_client()
    if client is None:
        return False, "Could not create MongoClient"

    try:
        client.admin.command('ping')
        db_name = getattr(settings, 'MONGODB_DB_NAME', 'rojgarsetu')
        return True, f"Connected to MongoDB database '{db_name}'"
    except Exception as exc:
        return False, str(exc)


def log_chat_message_to_mongo(chat_msg):
    """Stores a real-time copy of each WhatsApp chat message in MongoDB `chat_messages`."""
    db = get_mongo_db()
    if db is None:
        return False
    try:
        db.chat_messages.insert_one({
            'django_message_id': chat_msg.id,
            'conversation_id': chat_msg.conversation_id,
            'job_id': chat_msg.conversation.job_id,
            'sender_id': chat_msg.sender_id,
            'sender_username': chat_msg.sender.username,
            'message': chat_msg.message,
            'has_attachment': bool(chat_msg.attachment),
            'reply_to_id': chat_msg.reply_to_id,
            'timestamp': chat_msg.timestamp or datetime.now(timezone.utc),
        })
        return True
    except Exception as exc:
        logger.debug("MongoDB chat sync skipped: %s", exc)
        return False


def log_activity_event(event_type, user=None, metadata=None):
    """Logs platform events (job posts, applications, hires, wallet payouts, reviews) to MongoDB."""
    db = get_mongo_db()
    if db is None:
        return False
    try:
        db.activity_logs.insert_one({
            'event_type': event_type,
            'user_id': user.id if user and getattr(user, 'id', None) else None,
            'username': user.username if user and getattr(user, 'username', None) else None,
            'role': getattr(user, 'role', None) if user else None,
            'metadata': metadata or {},
            'created_at': datetime.now(timezone.utc),
        })
        return True
    except Exception as exc:
        logger.debug("MongoDB activity log skipped: %s", exc)
        return False
