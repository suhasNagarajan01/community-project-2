from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User, WorkerProfile, ContractorProfile
from jobs.models import Job, JobApplication, Review, WalletTransaction
from notifications.models import Notification
from decimal import Decimal

class DailyWagePlatformTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        # Create Worker
        self.worker_user = User.objects.create_user(
            username='ramesh_kumar',
            password='worker123',
            role='WORKER',
            first_name='Ramesh Kumar',
            phone_number='9876543210',
            locality='Indiranagar'
        )
        self.worker_profile = WorkerProfile.objects.create(
            user=self.worker_user,
            skills='Electrician, Plumber',
            expected_daily_wage=Decimal('850.00'),
            rating=Decimal('4.94'),
            total_ratings_count=10,
            reliability_score=99,
            attendance_score=98,
            completed_jobs_count=10
        )

        # Create Contractor
        self.contractor_user = User.objects.create_user(
            username='buildwell_infra',
            password='contractor123',
            role='CONTRACTOR',
            first_name='Rajesh Sharma',
            phone_number='9845012345',
            locality='Koramangala'
        )
        self.contractor_profile = ContractorProfile.objects.create(
            user=self.contractor_user,
            company_name='BuildWell Infrastructure',
            business_type='Construction Contractor'
        )

        # Create Job
        self.job = Job.objects.create(
            contractor=self.contractor_user,
            title='Test Masonry Work',
            category='CONSTRUCTION',
            description='Test job description',
            required_skill='Masonry',
            location='Koramangala',
            pay_offered=Decimal('900.00'),
            workers_required=1,
            contact_phone='9845012345'
        )

    def test_worker_ranking_calculation(self):
        score = self.worker_profile.recalculate_ranking()
        self.assertGreater(score, 70.0)

    def test_home_page_loads_and_has_testimonials_marquee(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'RojgarSetu')
        self.assertContains(response, 'Worker Portal')
        self.assertContains(response, 'testimonials-marquee-wrapper')
        self.assertContains(response, 'Trusted by Workers & Contractors')
        # Check that old sample postings block is removed
        self.assertNotContains(response, 'Recently Posted Daily Jobs')

    def test_login_page_has_presets_and_testimonials(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ramesh_kumar')
        self.assertContains(response, 'buildwell_infra')
        self.assertContains(response, 'testimonials-marquee-wrapper')

    def test_preset_worker_login(self):
        response = self.client.post(reverse('login'), {
            'username': 'ramesh_kumar',
            'password': 'worker123'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['user'].is_authenticated)
        self.assertEqual(response.context['user'].role, 'WORKER')

    def test_preset_contractor_login(self):
        response = self.client.post(reverse('login'), {
            'username': 'buildwell_infra',
            'password': 'contractor123'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['user'].is_authenticated)
        self.assertEqual(response.context['user'].role, 'CONTRACTOR')

    def test_worker_application_flow(self):
        self.client.login(username='ramesh_kumar', password='worker123')
        
        # Apply for job
        response = self.client.post(reverse('apply_job', args=[self.job.id]), {
            'worker_note': 'Ready to start immediately'
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        app = JobApplication.objects.filter(job=self.job, worker=self.worker_user).first()
        self.assertIsNotNone(app)
        self.assertEqual(app.status, 'APPLIED')

    def test_contractor_hiring_and_completion_idempotency(self):
        """Vulnerability test: verifies multiple 'complete' actions do NOT double-credit wallet."""
        app = JobApplication.objects.create(
            job=self.job,
            worker=self.worker_user,
            status='APPLIED'
        )

        self.client.login(username='buildwell_infra', password='contractor123')

        # Contractor hires worker
        response = self.client.get(reverse('update_application_status', args=[app.id, 'accept']), follow=True)
        self.assertEqual(response.status_code, 200)
        app.refresh_from_db()
        self.assertEqual(app.status, 'ACCEPTED')

        # Contractor completes work first time -> credits wallet
        response = self.client.get(reverse('update_application_status', args=[app.id, 'complete']), follow=True)
        self.assertEqual(response.status_code, 200)
        app.refresh_from_db()
        self.assertEqual(app.status, 'COMPLETED')

        initial_tx_count = WalletTransaction.objects.filter(worker=self.worker_user, job=self.job).count()
        self.assertEqual(initial_tx_count, 1)

        # Attempt to call complete a second time (replaying request)
        response2 = self.client.get(reverse('update_application_status', args=[app.id, 'complete']), follow=True)
        self.assertEqual(response2.status_code, 200)
        new_tx_count = WalletTransaction.objects.filter(worker=self.worker_user, job=self.job).count()
        # MUST still be 1 (no double spend / double credit)
        self.assertEqual(new_tx_count, 1)

    def test_wallet_withdrawal_validation(self):
        """Vulnerability test: ensures withdrawal cannot be negative, zero, or exceed balance."""
        self.client.login(username='ramesh_kumar', password='worker123')

        # Credit 500 to wallet
        WalletTransaction.objects.create(
            worker=self.worker_user,
            amount=Decimal('500.00'),
            transaction_type='EARNING',
            status='COMPLETED',
            description="Completed electrical repair"
        )

        # Try to withdraw negative amount
        self.client.post(reverse('worker_wallet'), {'withdraw_amount': '-50'})
        self.assertEqual(WalletTransaction.objects.filter(transaction_type='WITHDRAWAL').count(), 0)

        # Try to withdraw more than available balance (e.g. 1000 when only 500 available)
        self.client.post(reverse('worker_wallet'), {'withdraw_amount': '1000'})
        self.assertEqual(WalletTransaction.objects.filter(transaction_type='WITHDRAWAL').count(), 0)

        # Valid withdrawal of 200
        self.client.post(reverse('worker_wallet'), {'withdraw_amount': '200'})
        self.assertEqual(WalletTransaction.objects.filter(transaction_type='WITHDRAWAL').count(), 1)

    def test_open_redirect_protection(self):
        """Vulnerability test: notification link must reject external evil.com redirects."""
        self.client.login(username='ramesh_kumar', password='worker123')
        
        # Evil notification with external domain
        notif = Notification.objects.create(
            recipient=self.worker_user,
            title="Malicious link",
            message="Check this",
            link="https://evil-attacker.com/steal-creds"
        )
        response = self.client.get(reverse('mark_notification_read', args=[notif.id]), follow=False)
        # Should redirect to safe internal notification_list, NOT to evil-attacker.com
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('notification_list'))

    def test_theme_toggle_api(self):
        response = self.client.post(reverse('toggle_theme'), {
            'theme': 'green',
            'mode': 'dark'
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['theme'], 'green')
        self.assertEqual(data['mode'], 'dark')

    def test_location_analysis_api(self):
        """Verifies location analysis API computes nearby workers and match timings."""
        response = self.client.get(reverse('analyze_location_api'), {
            'location': 'Indiranagar 100ft Road',
            'radius_km': '5'
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('nearby_count', data)
        self.assertIn('match_timing_minutes', data)
        self.assertEqual(data['radius_km'], 5.0)

    def test_job_posting_with_radius_and_priority_alert(self):
        """Contractor posts job with 5km radius; nearby workers receive priority alert."""
        self.client.login(username='buildwell_infra', password='contractor123')
        response = self.client.post(reverse('post_job'), {
            'title': 'Urgent Electrical Wiring',
            'category': 'ELECTRICAL',
            'description': 'Need certified electrician for office renovation.',
            'required_skill': 'Electrician',
            'city': 'Bengaluru',
            'location': 'Indiranagar',
            'radius_km': '5',
            'priority_window_minutes': '30',
            'pay_offered': '950.00',
            'pay_type': 'DAILY',
            'duration': '1 Day',
            'workers_required': '1',
            'contact_phone': '9845012345',
            'start_date': '2026-12-01'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        
        # Check job was created with radius and window
        new_job = Job.objects.get(title='Urgent Electrical Wiring')
        self.assertEqual(new_job.radius_km, 5)
        self.assertEqual(new_job.priority_window_minutes, 30)

        # Worker in Indiranagar should have received priority alert
        priority_notifs = Notification.objects.filter(
            recipient=self.worker_user,
            title__icontains="Priority Job Alert"
        )
        self.assertGreaterEqual(priority_notifs.count(), 1)

    def test_all_portal_views_and_routes(self):
        """Comprehensive verification: checks that all platform routes render with 200 OK."""
        # Public routes
        for url_name in ['home', 'about', 'contact', 'login', 'register']:
            res = self.client.get(reverse(url_name))
            self.assertEqual(res.status_code, 200, f"Failed on public view: {url_name}")

        # Worker authenticated routes
        self.client.login(username='ramesh_kumar', password='worker123')
        worker_urls = [
            'worker_dashboard', 'worker_wallet', 'worker_applications',
            'profile', 'profile_edit', 'settings', 'chat_list', 'notification_list'
        ]
        for url_name in worker_urls:
            res = self.client.get(reverse(url_name))
            self.assertEqual(res.status_code, 200, f"Failed on worker view: {url_name}")

        # Job detail view
        res = self.client.get(reverse('job_detail', args=[self.job.id]))
        self.assertEqual(res.status_code, 200)

        # Contractor authenticated routes
        self.client.login(username='buildwell_infra', password='contractor123')
        contractor_urls = ['contractor_dashboard', 'post_job', 'contractor_jobs']
        for url_name in contractor_urls:
            res = self.client.get(reverse(url_name))
            self.assertEqual(res.status_code, 200, f"Failed on contractor view: {url_name}")

        res = self.client.get(reverse('contractor_job_applicants', args=[self.job.id]))
        self.assertEqual(res.status_code, 200)

        # Review page (requires valid job participation)
        JobApplication.objects.create(job=self.job, worker=self.worker_user, status='COMPLETED')
        res = self.client.get(reverse('create_review', args=[self.job.id, self.worker_user.id]))
        self.assertEqual(res.status_code, 200)

    def test_new_profile_na_rating_and_auto_update(self):
        """New profiles must start with N/A rating (None) and update automatically on review."""
        new_worker = User.objects.create_user(
            username='fresh_worker',
            password='password123',
            role='WORKER',
            first_name='Fresh Worker'
        )
        wp = WorkerProfile.objects.create(user=new_worker, skills='Painting')
        self.assertIsNone(wp.rating)
        self.assertEqual(wp.display_rating, 'N/A')
        self.assertEqual(wp.total_ratings_count, 0)

        # Simulate hired + completed application and review submission
        JobApplication.objects.create(job=self.job, worker=new_worker, status='COMPLETED')
        Review.objects.create(
            job=self.job,
            reviewer=self.contractor_user,
            reviewee=new_worker,
            target_role='WORKER',
            punctuality_score=4,
            work_quality_score=5,
            communication_score=4,
            reliability_score=5,
            overall_rating=Decimal('4.50'),
            comment='Good job'
        )
        wp.refresh_from_db()
        self.assertEqual(wp.rating, Decimal('4.50'))
        self.assertEqual(wp.display_rating, '4.50')
        self.assertEqual(wp.total_ratings_count, 1)

    def test_per_user_database_isolation_and_logout_profile(self):
        """Verifies per-person DB isolation and saved profile hint after logout."""
        other_worker = User.objects.create_user(
            username='other_worker',
            password='password123',
            role='WORKER',
            first_name='Other Worker'
        )
        WorkerProfile.objects.create(user=other_worker, skills='Plumber')

        # ramesh_kumar chats with contractor; other_worker must get 404/denied
        from chat.models import Conversation, ChatMessage
        conv = Conversation.objects.create(contractor=self.contractor_user, worker=self.worker_user, job=self.job)
        msg = ChatMessage.objects.create(conversation=conv, sender=self.worker_user, message='Secret message')

        self.client.login(username='other_worker', password='password123')
        res = self.client.get(reverse('chat_detail', args=[conv.id]), follow=False)
        self.assertEqual(res.status_code, 302)  # Denied redirect

        # other_worker cannot delete ramesh_kumar's message
        del_res = self.client.post(reverse('delete_chat_message', args=[msg.id]))
        self.assertEqual(del_res.status_code, 404)
        self.assertTrue(ChatMessage.objects.filter(id=msg.id).exists())

        # Unrelated worker cannot review a job they didn't participate in
        rev_res = self.client.get(reverse('create_review', args=[self.job.id, self.contractor_user.id]), follow=False)
        self.assertEqual(rev_res.status_code, 302)

        # Logout leaves profile card cookie intact and home shows signed-out profile card
        self.client.logout()
        self.client.login(username='ramesh_kumar', password='worker123')
        logout_res = self.client.get(reverse('logout'), follow=True)
        self.assertFalse(logout_res.context['user'].is_authenticated)
        self.assertContains(logout_res, 'Your Profile (Signed Out)')
        self.assertContains(logout_res, 'Ramesh Kumar')

    def test_navigation_and_whatsapp_chat_features(self):
        """Verifies bottom bar has Home centered, no Profile tab, and WhatsApp chat works."""
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.login(username='ramesh_kumar', password='worker123')
        res = self.client.get(reverse('worker_dashboard'))
        html = res.content.decode('utf-8')
        # Bottom nav must have nav-item-center for Home and NOT Profile link inside mobile-bottom-nav
        nav_start = html.find('<nav class="mobile-bottom-nav')
        nav_end = html.find('</nav>', nav_start)
        bottom_nav_html = html[nav_start:nav_end]
        self.assertIn('nav-item-center', bottom_nav_html)
        self.assertIn('Home', bottom_nav_html)
        self.assertNotIn('<span>Profile</span>', bottom_nav_html)
        self.assertIn('Logout', html)

        # Test photo upload in WhatsApp chat
        from chat.models import Conversation, ChatMessage
        conv = Conversation.objects.create(contractor=self.contractor_user, worker=self.worker_user, job=self.job)
        fake_img = SimpleUploadedFile('site.png', b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82', content_type='image/png')
        chat_res = self.client.post(reverse('chat_detail', args=[conv.id]), {
            'message': 'Here is the site photo',
            'attachment': fake_img
        }, follow=True)
        self.assertEqual(chat_res.status_code, 200)
        self.assertEqual(ChatMessage.objects.filter(conversation=conv).count(), 1)
        self.assertTrue(bool(ChatMessage.objects.get(conversation=conv).attachment))

    def test_new_worker_and_contractor_register_logout_clear_profile_and_manual_login(self):
        """Verifies registering new worker & contractor, logging out, crossing saved card, and logging in manually."""
        # 1. Register new worker
        reg_w = self.client.post(reverse('register'), {
            'role_type': 'WORKER',
            'first_name': 'Suresh Babu',
            'username': 'suresh_new_worker',
            'phone_number': '9900112233',
            'locality': 'Whitefield',
            'skills': 'Painting',
            'expected_daily_wage': '800',
            'experience_years': '3.0',
            'languages_known': 'Kannada, Hindi',
            'password': 'mypassword123',
        }, follow=True)
        self.assertEqual(reg_w.status_code, 200)
        self.assertTrue(reg_w.context['user'].is_authenticated)

        # Logout -> cross out saved profile (?clear_profile=1) -> manual login works
        self.client.get(reverse('logout'))
        clear_res = self.client.get(reverse('login') + '?clear_profile=1&role=WORKER', follow=True)
        self.assertNotContains(clear_res, 'Your Profile (Signed Out)')

        login_w = self.client.post(reverse('login'), {
            'role_tab': 'WORKER',
            'username': 'suresh_new_worker',
            'password': 'mypassword123',
        }, follow=True)
        self.assertTrue(login_w.context['user'].is_authenticated)
        self.assertEqual(login_w.context['user'].username, 'suresh_new_worker')
        self.client.logout()

        # 2. Register new contractor
        reg_c = self.client.post(reverse('register'), {
            'role_type': 'CONTRACTOR',
            'first_name': 'Kiran Rao',
            'company_name': 'Apex Builders',
            'business_type': 'Construction Contractor',
            'username': 'apex_contractor',
            'phone_number': '9988776655',
            'locality': 'HSR Layout',
            'password': 'contractorpass123',
        }, follow=True)
        self.assertEqual(reg_c.status_code, 200)
        self.assertTrue(reg_c.context['user'].is_authenticated)

        # Logout -> cross out saved profile -> manual login works (even case-insensitive username)
        self.client.get(reverse('logout'))
        self.client.get(reverse('login') + '?clear_profile=1&role=CONTRACTOR', follow=True)
        login_c = self.client.post(reverse('login'), {
            'role_tab': 'CONTRACTOR',
            'username': 'Apex_Contractor',
            'password': 'contractorpass123',
        }, follow=True)
        self.assertTrue(login_c.context['user'].is_authenticated)
        self.assertEqual(login_c.context['user'].username, 'apex_contractor')

    def test_unauthenticated_no_login_guards_and_parallel_cross_process(self):
        """Tests all no-login guards and a full parallel two-session Worker + Contractor cross-process."""
        anon = Client()
        protected_urls = [
            reverse('worker_dashboard'),
            reverse('contractor_dashboard'),
            reverse('worker_wallet'),
            reverse('worker_applications'),
            reverse('post_job'),
            reverse('contractor_jobs'),
            reverse('profile'),
            reverse('profile_edit'),
            reverse('settings'),
            reverse('chat_list'),
            reverse('notification_list'),
        ]
        for url in protected_urls:
            res = anon.get(url, follow=False)
            self.assertEqual(res.status_code, 302, f"Unauthenticated access not redirected for {url}")

        # Parallel sessions: Contractor Tab + Worker Tab
        contractor_tab = Client()
        worker_tab = Client()
        self.assertTrue(contractor_tab.login(username='buildwell_infra', password='contractor123'))
        self.assertTrue(worker_tab.login(username='ramesh_kumar', password='worker123'))

        # 1. Contractor posts a job
        contractor_tab.post(reverse('post_job'), {
            'title': 'Cross-Process Plumbing Fix',
            'category': 'PLUMBING',
            'description': 'Fix kitchen pipe leak.',
            'required_skill': 'Plumber',
            'city': 'Bengaluru',
            'location': 'Indiranagar',
            'radius_km': '5',
            'priority_window_minutes': '30',
            'pay_offered': '950.00',
            'pay_type': 'DAILY',
            'duration': '1 Day',
            'workers_required': '1',
            'contact_phone': '9845012345',
            'start_date': '2026-12-15',
        }, follow=True)
        new_job = Job.objects.get(title='Cross-Process Plumbing Fix')

        # 2. Worker sees job on Home feed and applies
        w_home = worker_tab.get(reverse('worker_dashboard'))
        self.assertContains(w_home, 'Cross-Process Plumbing Fix')
        worker_tab.post(reverse('apply_job', args=[new_job.id]), {'worker_note': 'On my way'}, follow=True)
        app = JobApplication.objects.get(job=new_job, worker=self.worker_user)

        # 3. Worker & Contractor exchange WhatsApp chat messages
        worker_tab.get(reverse('start_chat_with_job', args=[self.contractor_user.id, new_job.id]), follow=True)
        from chat.models import Conversation, ChatMessage
        conv = Conversation.objects.get(contractor=self.contractor_user, worker=self.worker_user, job=new_job)
        worker_tab.post(reverse('chat_detail', args=[conv.id]), {'message': 'Confirming 9 AM tomorrow?'}, follow=True)
        c_chat = contractor_tab.get(reverse('chat_detail', args=[conv.id]))
        self.assertContains(c_chat, 'Confirming 9 AM tomorrow?')
        self.assertTrue(ChatMessage.objects.filter(conversation=conv, is_read=True).exists())

        # 4. Contractor hires & completes -> job auto-moves to COMPLETED & History & Ratings
        contractor_tab.get(reverse('update_application_status', args=[app.id, 'accept']), follow=True)
        contractor_tab.get(reverse('update_application_status', args=[app.id, 'complete']), follow=True)
        new_job.refresh_from_db()
        self.assertEqual(new_job.status, 'COMPLETED')

        # 5. Mutual reviews -> both appear in History & Ratings tabs
        contractor_tab.post(reverse('create_review', args=[new_job.id, self.worker_user.id]), {
            'punctuality': '5', 'work_quality': '5', 'communication': '4', 'reliability': '5', 'comment': 'Great!'
        }, follow=True)
        worker_tab.post(reverse('create_review', args=[new_job.id, self.contractor_user.id]), {
            'timely_payment': '5', 'behavior': '5', 'accuracy': '5', 'safety': '5', 'comment': 'Instant pay!'
        }, follow=True)

        w_history = worker_tab.get(reverse('worker_applications'))
        c_history = contractor_tab.get(reverse('contractor_jobs'))
        self.assertContains(w_history, 'Cross-Process Plumbing Fix')
        self.assertContains(c_history, 'Cross-Process Plumbing Fix')
