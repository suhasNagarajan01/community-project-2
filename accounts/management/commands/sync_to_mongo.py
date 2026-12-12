from django.core.management.base import BaseCommand
from project.mongo import get_mongo_db, mongo_ping
from accounts.models import User, WorkerProfile, ContractorProfile
from jobs.models import Job, JobApplication, Review, WalletTransaction
from chat.models import Conversation, ChatMessage
from notifications.models import Notification


class Command(BaseCommand):
    help = 'Syncs all application data (users, profiles, jobs, applications, reviews, wallet, chats, notifications) into MongoDB Atlas'

    def handle(self, *args, **options):
        ok, detail = mongo_ping()
        if not ok:
            self.stderr.write(self.style.ERROR(f"MongoDB connection failed: {detail}"))
            return

        db = get_mongo_db()

        # 1. Users & Profiles
        user_docs = []
        for u in User.objects.all():
            doc = {
                'user_id': u.id,
                'username': u.username,
                'full_name': u.get_full_name() or u.username,
                'role': u.role,
                'phone_number': u.phone_number,
                'city': u.city,
                'locality': u.locality,
                'profile_picture': u.profile_picture.url if u.profile_picture else None,
                'date_joined': u.date_joined,
            }
            wp = getattr(u, 'worker_profile', None)
            cp = getattr(u, 'contractor_profile', None)
            if wp:
                doc['worker_profile'] = {
                    'skills': wp.skill_list(),
                    'languages_known': wp.language_list(),
                    'experience_years': float(wp.experience_years),
                    'expected_daily_wage': float(wp.expected_daily_wage),
                    'availability_status': wp.availability_status,
                    'rating': float(wp.rating) if wp.rating is not None else None,
                    'total_ratings_count': wp.total_ratings_count,
                    'reliability_score': wp.reliability_score,
                    'attendance_score': wp.attendance_score,
                    'completed_jobs_count': wp.completed_jobs_count,
                    'ranking_score': wp.ranking_score,
                }
            if cp:
                doc['contractor_profile'] = {
                    'company_name': cp.company_name,
                    'business_type': cp.business_type,
                    'rating': float(cp.rating) if cp.rating is not None else None,
                    'total_ratings_count': cp.total_ratings_count,
                    'is_verified': cp.is_verified,
                    'address': cp.address,
                }
            user_docs.append(doc)

        for d in user_docs:
            db.users.update_one({'user_id': d['user_id']}, {'$set': d}, upsert=True)
        db.users.create_index('user_id', unique=True)
        db.users.create_index('username', unique=True)

        # 2. Jobs
        for j in Job.objects.select_related('contractor').all():
            db.jobs.update_one(
                {'job_id': j.id},
                {'$set': {
                    'job_id': j.id,
                    'contractor_id': j.contractor_id,
                    'contractor_username': j.contractor.username,
                    'title': j.title,
                    'category': j.category,
                    'required_skill': j.required_skill,
                    'city': j.city,
                    'location': j.location,
                    'radius_km': j.radius_km,
                    'priority_window_minutes': j.priority_window_minutes,
                    'pay_offered': float(j.pay_offered),
                    'pay_type': j.pay_type,
                    'duration': j.duration,
                    'workers_required': j.workers_required,
                    'workers_hired': j.workers_hired,
                    'status': j.status,
                    'site_photo': j.site_photo.url if j.site_photo else None,
                    'created_at': j.created_at,
                }},
                upsert=True
            )
        db.jobs.create_index('job_id', unique=True)

        # 3. Job Applications
        for a in JobApplication.objects.select_related('job', 'worker').all():
            db.job_applications.update_one(
                {'application_id': a.id},
                {'$set': {
                    'application_id': a.id,
                    'job_id': a.job_id,
                    'worker_id': a.worker_id,
                    'worker_username': a.worker.username,
                    'status': a.status,
                    'worker_note': a.worker_note,
                    'applied_at': a.applied_at,
                    'updated_at': a.updated_at,
                }},
                upsert=True
            )
        db.job_applications.create_index('application_id', unique=True)

        # 4. Reviews
        for r in Review.objects.select_related('job', 'reviewer', 'reviewee').all():
            db.reviews.update_one(
                {'review_id': r.id},
                {'$set': {
                    'review_id': r.id,
                    'job_id': r.job_id,
                    'reviewer_id': r.reviewer_id,
                    'reviewee_id': r.reviewee_id,
                    'target_role': r.target_role,
                    'overall_rating': float(r.overall_rating),
                    'comment': r.comment,
                    'created_at': r.created_at,
                }},
                upsert=True
            )
        db.reviews.create_index('review_id', unique=True)

        # 5. Wallet Transactions
        for w in WalletTransaction.objects.select_related('worker', 'job').all():
            db.wallet_transactions.update_one(
                {'tx_id': w.id},
                {'$set': {
                    'tx_id': w.id,
                    'worker_id': w.worker_id,
                    'worker_username': w.worker.username,
                    'job_id': w.job_id,
                    'amount': float(w.amount),
                    'transaction_type': w.transaction_type,
                    'status': w.status,
                    'description': w.description,
                    'created_at': w.created_at,
                }},
                upsert=True
            )
        db.wallet_transactions.create_index('tx_id', unique=True)

        # 6. Conversations & Chat Messages
        for c in Conversation.objects.all():
            db.conversations.update_one(
                {'conversation_id': c.id},
                {'$set': {
                    'conversation_id': c.id,
                    'contractor_id': c.contractor_id,
                    'worker_id': c.worker_id,
                    'job_id': c.job_id,
                    'created_at': c.created_at,
                    'updated_at': c.updated_at,
                }},
                upsert=True
            )
        db.conversations.create_index('conversation_id', unique=True)

        for m in ChatMessage.objects.select_related('conversation', 'sender').all():
            db.chat_messages.update_one(
                {'django_message_id': m.id},
                {'$set': {
                    'django_message_id': m.id,
                    'conversation_id': m.conversation_id,
                    'job_id': m.conversation.job_id,
                    'sender_id': m.sender_id,
                    'sender_username': m.sender.username,
                    'message': m.message,
                    'has_attachment': bool(m.attachment),
                    'reply_to_id': m.reply_to_id,
                    'is_read': m.is_read,
                    'timestamp': m.timestamp,
                }},
                upsert=True
            )
        db.chat_messages.create_index('django_message_id', unique=True)

        # 7. Notifications
        for n in Notification.objects.all():
            db.notifications.update_one(
                {'notification_id': n.id},
                {'$set': {
                    'notification_id': n.id,
                    'recipient_id': n.recipient_id,
                    'title': n.title,
                    'message': n.message,
                    'notification_type': n.notification_type,
                    'is_read': n.is_read,
                    'link': n.link,
                    'created_at': n.created_at,
                }},
                upsert=True
            )
        db.notifications.create_index('notification_id', unique=True)

        summary = {
            col: db[col].count_documents({})
            for col in ['users', 'jobs', 'job_applications', 'reviews', 'wallet_transactions', 'conversations', 'chat_messages', 'notifications', 'activity_logs']
        }
        self.stdout.write(self.style.SUCCESS(f"Synced to MongoDB '{db.name}': {summary}"))
