from django.conf import settings
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import User


class AccountAPITests(APITestCase):
    password = '  Cedar-Cafe!42  '

    def registration_data(self):
        return {
            'username': 'food-owner',
            'password1': self.password,
            'password2': self.password,
            'nickname': '식자재사장',
        }

    def create_user(self, username='food-owner'):
        return User.objects.create_user(
            username=username, password=self.password, nickname='기존 닉네임', store_name='기존 식당',
        )

    def authenticate_as(self, user):
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        return token

    def test_registration_creates_user_without_login(self):
        response = self.client.post(
            reverse('accounts:registration'), self.registration_data(), format='json',
        )

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username='food-owner')
        self.assertEqual(response.json(), {
            'id': user.pk, 'username': user.username, 'nickname': '식자재사장', 'store_name': '',
        })
        self.assertTrue(user.check_password(self.password))
        self.assertNotEqual(user.password, self.password)
        self.assertFalse(Token.objects.filter(user=user).exists())
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)

    def test_registration_validates_duplicate_name_and_required_fields(self):
        url = reverse('accounts:registration')
        for overrides, error_field in (
            ({'nickname': ''}, 'nickname'),
            ({'password2': 'other password'}, 'non_field_errors'),
            ({'password1': '123', 'password2': '123'}, 'password1'),
        ):
            with self.subTest(error_field=error_field):
                response = self.client.post(url, self.registration_data() | overrides, format='json')
                self.assertEqual(response.status_code, 400)
                self.assertIn(error_field, response.json())

        self.assertFalse(User.objects.exists())
        self.create_user()
        response = self.client.post(url, self.registration_data(), format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('username', response.json())
        self.assertEqual(User.objects.count(), 1)

    def test_login_issues_token_using_registered_password(self):
        registration = self.client.post(
            reverse('accounts:registration'), self.registration_data() | {'store_name': '동네 식당'}, format='json',
        )
        self.assertEqual(registration.status_code, 201)
        self.assertEqual(registration.json()['store_name'], '동네 식당')

        login = self.client.post(reverse('accounts:login'), {
            'username': 'food-owner', 'password': self.password,
        }, format='json')
        self.assertEqual(login.status_code, 200)
        token = Token.objects.get(user__username='food-owner')
        self.assertEqual(login.json(), {'key': token.key})
        self.assertNotIn(settings.SESSION_COOKIE_NAME, login.cookies)

    def test_login_rejects_invalid_credentials(self):
        user = self.create_user()
        response = self.client.post(reverse('accounts:login'), {
            'username': user.username, 'password': 'wrong password',
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Token.objects.filter(user=user).exists())

    def test_profile_and_logout_require_a_token(self):
        profile = reverse('accounts:profile')
        logout = reverse('accounts:logout')
        self.assertEqual(self.client.get(profile).status_code, 401)
        self.assertEqual(self.client.patch(profile, {'nickname': '새 이름'}).status_code, 401)
        self.assertEqual(self.client.post(logout).status_code, 401)

    def test_profile_reads_and_updates_only_current_user(self):
        user = self.create_user()
        other = self.create_user(username='another-owner')
        self.authenticate_as(user)
        url = reverse('accounts:profile')

        profile = self.client.get(url)
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(set(profile.json()), {'id', 'username', 'nickname', 'store_name', 'date_joined'})
        self.assertEqual(profile.json()['id'], user.pk)

        response = self.client.patch(url, {
            'id': other.pk, 'username': other.username, 'nickname': '새 이름',
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], user.pk)
        self.assertEqual(response.json()['username'], user.username)
        self.assertEqual(response.json()['nickname'], '새 이름')
        self.assertEqual(response.json()['store_name'], user.store_name)
        other.refresh_from_db()
        self.assertEqual(other.nickname, '기존 닉네임')

        cleared = self.client.patch(url, {'store_name': ''}, format='json')
        self.assertEqual(cleared.status_code, 200)
        self.assertEqual(cleared.json()['store_name'], '')
        self.assertEqual(cleared.json()['nickname'], '새 이름')

    def test_profile_validates_nickname_and_disallows_put(self):
        self.authenticate_as(self.create_user())
        url = reverse('accounts:profile')
        response = self.client.patch(url, {'nickname': ' '}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('nickname', response.json())
        self.assertEqual(self.client.put(url, {'nickname': '새 이름'}).status_code, 405)

    def test_logout_revokes_only_the_current_users_token(self):
        token = self.authenticate_as(self.create_user())
        other_token = Token.objects.create(user=self.create_user(username='another-owner'))
        url = reverse('accounts:logout')
        self.assertEqual(self.client.get(url).status_code, 405)
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {'detail'})
        self.assertFalse(Token.objects.filter(pk=token.key).exists())
        self.assertTrue(Token.objects.filter(pk=other_token.key).exists())
        self.assertEqual(self.client.get(reverse('accounts:profile')).status_code, 401)
