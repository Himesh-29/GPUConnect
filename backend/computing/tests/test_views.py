"""Tests for computing module views."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from ..models import Node, Job

User = get_user_model()


class JobListViewTests(TestCase):
    """Tests for GET /api/computing/jobs/"""

    def setUp(self):
        """Set up test data."""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='consumer', password='pass'
        )
        self.provider = User.objects.create_user(
            username='provider', password='pass'
        )
        self.node = Node.objects.create(
            owner=self.provider,
            node_id='test-node-2',
            name='Test GPU Node 2',
            gpu_info={'count': 1},
            is_active=True,
        )
        self.job = Job.objects.create(
            user=self.user, node=self.node,
            task_type='inference',
            input_data={'prompt': 'test prompt', 'model': 'llama2'},
        )

    def test_job_list_requires_auth(self):
        """Job list requires authentication."""
        response = self.client.get('/api/computing/jobs/')
        self.assertEqual(
            response.status_code, status.HTTP_401_UNAUTHORIZED,
        )

    def test_user_can_list_own_jobs(self):
        """Authenticated user can list their jobs."""
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/computing/jobs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 1)

    def test_users_only_see_own_jobs(self):
        """Users only see their own jobs in the list."""
        user2 = User.objects.create_user(
            username='user2', password='pass',
        )
        Job.objects.create(
            user=user2, task_type='inference',
            input_data={'prompt': 'other', 'model': 'llama2'},
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/computing/jobs/')
        self.assertEqual(len(response.data), 1)
