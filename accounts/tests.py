from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.models import Business, BusinessSetting


class AuthenticationTests(TestCase):
    """Covers login/logout and the role-based access gates."""

    @classmethod
    def setUpTestData(cls):
        cls.business = Business.objects.create(name='Test Business')
        BusinessSetting.objects.create(business=cls.business)
        User = get_user_model()
        cls.owner = User.objects.create_user(
            username='owner', password='TestPass@123', role='owner',
            business=cls.business, is_staff=True, is_superuser=True,
        )
        cls.cashier = User.objects.create_user(
            username='cashier', password='TestPass@123', role='cashier',
            business=cls.business,
        )

    def test_login_page_renders(self):
        # Regression test: the login template used {% static %} without
        # {% load static %}, which made the app impossible to log into.
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sign in')
        self.assertContains(response, 'img/logo.png')

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'owner', 'password': 'TestPass@123'},
        )
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(int(self.client.session['_auth_user_id']), self.owner.pk)

    def test_login_with_invalid_credentials(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'owner', 'password': 'wrong-password'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password')

    def test_logout(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('logout'))
        self.assertRedirects(response, reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_cashier_cannot_manage_stock(self):
        self.client.force_login(self.cashier)
        response = self.client.get(reverse('products_list'))
        self.assertRedirects(response, reverse('dashboard'))

    def test_cashier_can_use_pos(self):
        self.client.force_login(self.cashier)
        response = self.client.get(reverse('pos'))
        self.assertEqual(response.status_code, 200)

    def test_owner_can_manage_users(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse('users_list')).status_code, 200)
