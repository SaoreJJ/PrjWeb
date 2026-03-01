from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Client, Message, Mailing

User = get_user_model()


class ClientModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com", password="testpass123"
        )

    def test_client_creation(self):
        client = Client.objects.create(
            email="client@example.com", full_name="Test Client", owner=self.user
        )
        self.assertEqual(client.email, "client@example.com")
        self.assertEqual(client.full_name, "Test Client")
        self.assertEqual(client.owner, self.user)


class MessageModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com", password="testpass123"
        )

    def test_message_creation(self):
        message = Message.objects.create(
            subject="Test Subject", body="Test Body", owner=self.user
        )
        self.assertEqual(message.subject, "Test Subject")
        self.assertEqual(message.body, "Test Body")
        self.assertEqual(message.owner, self.user)
