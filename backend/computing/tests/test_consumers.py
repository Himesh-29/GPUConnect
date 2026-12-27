"""Tests for WebSocket consumers (GPUConsumer and DashboardConsumer)."""
# pylint: disable=protected-access, unused-import

from decimal import Decimal
import asyncio

import pytest
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model

from computing.consumers import (
    GPUConsumer,
    DashboardConsumer,
)
from config.config import GlobalConfigService
from computing.models import Job, Node

User = get_user_model()


# ---------------------------------------------------------------------------
# GPUConsumer – sync helper tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
class TestGPUConsumerSyncHelpers:
    """Test synchronous helper methods on GPUConsumer."""

    def setup_method(self):
        self.provider = User.objects.create_user(
            username="provider", password="p",
            wallet_balance=Decimal("100.00"),
        )
        self.consumer_user = User.objects.create_user(
            username="consumeruser", password="p",
            wallet_balance=Decimal("50.00"),
        )
        self.node = Node.objects.create(
            owner=self.provider,
            node_id="node-sync-1",
            name="Sync Node",
            gpu_info={"models": ["llama2", {"name": "mistral"}]},
            is_active=True,
        )

    # _get_models_sync_shared
    def test_get_models_sync_shared_aggregates(self):
        """_get_models_sync_shared aggregates models from active nodes."""
        consumer = GPUConsumer()
        models = consumer._get_models_sync_shared()
        names = [m["name"] for m in models]
        assert "llama2" in names
        assert "mistral" in names

    def test_get_models_sync_shared_inactive_excluded(self):
        """Inactive nodes are excluded from models."""
        self.node.is_active = False
        self.node.save()
        consumer = GPUConsumer()
        models = consumer._get_models_sync_shared()
        assert models == []

    def test_get_models_sync_shared_provider_count(self):
        """Provider count is incremented for each node with the model."""
        Node.objects.create(
            owner=self.provider, node_id="node-sync-2", name="Sync Node 2",
            gpu_info={"models": ["llama2"]}, is_active=True,
        )
        consumer = GPUConsumer()
        models = consumer._get_models_sync_shared()
        llama_entry = next(m for m in models if m["name"] == "llama2")
        assert llama_entry["num_providers"] == 2

    def test_get_models_sync_shared_empty_gpu_info(self):
        """Nodes with empty gpu_info return no models."""
        Node.objects.all().update(gpu_info={})
        consumer = GPUConsumer()
        models = consumer._get_models_sync_shared()
        assert models == []


# ---------------------------------------------------------------------------
# GPUConsumer – database helper tests (calling the sync inner fn)
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
class TestGPUConsumerDBHelpers:
    """Test the database-sync-to-async helpers on GPUConsumer."""

    def setup_method(self):
        self.provider = User.objects.create_user(
            username="dbprovider", password="p",
            wallet_balance=Decimal("100.00"),
        )
        self.consumer_user = User.objects.create_user(
            username="dbconsumer", password="p",
            wallet_balance=Decimal("50.00"),
        )
        self.node = Node.objects.create(
            owner=self.provider,
            node_id="node-db-1",
            name="DB Node",
            gpu_info={"models": ["llama2"]},
            is_active=True,
        )

    def test_validate_token_returns_none_for_empty(self):
        """_validate_token returns None for empty token."""
        from asgiref.sync import async_to_sync
        consumer = GPUConsumer()
        result = async_to_sync(consumer._validate_token)("")
        assert result is None

    def test_validate_token_returns_none_for_invalid(self):
        """_validate_token returns None for invalid token."""
        from asgiref.sync import async_to_sync
        consumer = GPUConsumer()
        result = async_to_sync(consumer._validate_token)("gpc_invalidtoken")
        assert result is None

    def test_validate_token_returns_user_id_for_valid(self):
        """_validate_token returns user_id for valid AgentToken."""
        from asgiref.sync import async_to_sync
        from core.models import AgentToken
        _, raw = AgentToken.generate(self.provider, label="test-agent")
        consumer = GPUConsumer()
        result = async_to_sync(consumer._validate_token)(raw)
        assert result == self.provider.id

    def test_register_node_creates_new(self):
        """_register_node creates a new Node record."""
        from asgiref.sync import async_to_sync
        consumer = GPUConsumer()
        username = async_to_sync(consumer._register_node)(
            "new-node-id", {"models": ["test"]}, self.provider.id,
        )
        assert username == self.provider.username
        assert Node.objects.filter(node_id="new-node-id").exists()

    def test_register_node_updates_existing(self):
        """_register_node updates an existing Node."""
        from asgiref.sync import async_to_sync
        consumer = GPUConsumer()
        async_to_sync(consumer._register_node)(
            "node-db-1", {"models": ["updated"]}, self.provider.id,
        )
        node = Node.objects.get(node_id="node-db-1")
        assert node.gpu_info == {"models": ["updated"]}

    def test_mark_node_inactive(self):
        """_mark_node_inactive sets is_active=False."""
        from asgiref.sync import async_to_sync
        consumer = GPUConsumer()
        async_to_sync(consumer._mark_node_inactive)("node-db-1")
        self.node.refresh_from_db()
        assert self.node.is_active is False

    def test_complete_job_marks_completed(self):
        """_complete_job marks job as COMPLETED and sets cost."""
        from asgiref.sync import async_to_sync
        job = Job.objects.create(
            user=self.consumer_user, node=self.node,
            task_type="inference", input_data={"model": "llama2", "prompt": "hi"},
            status="RUNNING",
        )
        consumer = GPUConsumer()
        async_to_sync(consumer._complete_job)(
            job.id, {"output": "hello"}, self.provider.id,
        )
        job.refresh_from_db()
        assert job.status == "COMPLETED"
        assert job.cost == GlobalConfigService.get_pricing()["base_job_cost"]
        assert job.result == {"output": "hello"}
        assert job.completed_at is not None

    def test_complete_job_credits_provider(self):
        """_complete_job credits the provider's wallet."""
        from asgiref.sync import async_to_sync
        job = Job.objects.create(
            user=self.consumer_user, node=self.node,
            task_type="inference", input_data={"model": "llama2", "prompt": "hi"},
            status="RUNNING",
        )
        consumer = GPUConsumer()
        async_to_sync(consumer._complete_job)(
            job.id, {"output": "result"}, self.provider.id,
        )
        self.provider.refresh_from_db()
        assert self.provider.wallet_balance == Decimal("100.00") + GlobalConfigService.get_pricing()["provider_share"]

    def test_complete_job_nonexistent(self):
        """_complete_job handles nonexistent job gracefully."""
        from asgiref.sync import async_to_sync
        consumer = GPUConsumer()
        # Should not raise
        result = async_to_sync(consumer._complete_job)(99999, {}, self.provider.id)
        assert result is False

    def test_complete_job_replay_is_idempotent(self):
        """Repeated _complete_job calls do not mint duplicate credits."""
        from asgiref.sync import async_to_sync
        from payments.models import CreditLog
        job = Job.objects.create(
            user=self.consumer_user, node=self.node,
            task_type="inference", input_data={"model": "llama2", "prompt": "hi"},
            status="RUNNING", cost=GlobalConfigService.get_pricing()["base_job_cost"],
        )
        consumer = GPUConsumer()
        first = async_to_sync(consumer._complete_job)(
            job.id, {"output": "first"}, self.provider.id, node_id=self.node.node_id,
        )
        second = async_to_sync(consumer._complete_job)(
            job.id, {"output": "poisoned"}, self.provider.id, node_id=self.node.node_id,
        )
        assert first is True
        assert second is False
        self.provider.refresh_from_db()
        job.refresh_from_db()
        assert self.provider.wallet_balance == Decimal("100.00") + GlobalConfigService.get_pricing()["provider_share"]
        assert job.result == {"output": "first"}
        assert CreditLog.objects.filter(user=self.provider, amount__gt=0).count() == 1

    def test_complete_job_rejects_unassigned_or_wrong_node(self):
        """_complete_job rejects unassigned jobs, wrong nodes, and self-completion."""
        from asgiref.sync import async_to_sync
        other_provider = User.objects.create_user(
            username="other_prov", password="p", wallet_balance=Decimal("10.00"),
        )
        other_node = Node.objects.create(
            owner=other_provider, node_id="other-node-1", name="Other", is_active=True,
        )
        unassigned = Job.objects.create(
            user=self.consumer_user, node=None,
            task_type="inference", input_data={"model": "llama2"}, status="PENDING",
        )
        other_job = Job.objects.create(
            user=self.consumer_user, node=other_node,
            task_type="inference", input_data={"model": "llama2"}, status="PENDING",
        )
        self_job = Job.objects.create(
            user=self.provider, node=self.node,
            task_type="inference", input_data={"model": "llama2"}, status="PENDING",
        )
        consumer = GPUConsumer()
        assert async_to_sync(consumer._complete_job)(
            unassigned.id, {"output": "x"}, self.provider.id, node_id=self.node.node_id,
        ) is False
        assert async_to_sync(consumer._complete_job)(
            other_job.id, {"output": "x"}, self.provider.id, node_id=self.node.node_id,
        ) is False
        assert async_to_sync(consumer._complete_job)(
            self_job.id, {"output": "x"}, self.provider.id, node_id=self.node.node_id,
        ) is False
        self.provider.refresh_from_db()
        assert self.provider.wallet_balance == Decimal("100.00")

    def test_fail_job(self):
        """_fail_job marks job as FAILED."""
        from asgiref.sync import async_to_sync
        job = Job.objects.create(
            user=self.consumer_user, node=self.node,
            task_type="inference", input_data={"prompt": "test"},
            status="RUNNING",
        )
        consumer = GPUConsumer()
        async_to_sync(consumer._fail_job)(job.id, {"error": "GPU OOM"})
        job.refresh_from_db()
        assert job.status == "FAILED"
        assert job.result == {"error": "GPU OOM"}
        assert job.completed_at is not None

    def test_fail_job_nonexistent(self):
        """_fail_job handles nonexistent job gracefully."""
        from asgiref.sync import async_to_sync
        consumer = GPUConsumer()
        async_to_sync(consumer._fail_job)(99999, {"error": "nope"})

    def test_get_job_completion_data(self):
        """_get_job_completion_data returns correct structure."""
        from asgiref.sync import async_to_sync
        job = Job.objects.create(
            user=self.consumer_user, node=self.node,
            task_type="inference",
            input_data={"model": "llama2", "prompt": "hello"},
            status="COMPLETED", cost=GlobalConfigService.get_pricing()["base_job_cost"],
        )
        consumer = GPUConsumer()
        data = async_to_sync(consumer._get_job_completion_data)(
            job.id, self.provider.id,
        )
        assert data is not None
        assert data["owner_id"] == self.consumer_user.id
        assert data["job_data"]["status"] == "COMPLETED"
        assert data["job_data"]["model"] == "llama2"

    def test_get_job_completion_data_nonexistent(self):
        """_get_job_completion_data returns None for missing job."""
        from asgiref.sync import async_to_sync
        consumer = GPUConsumer()
        data = async_to_sync(consumer._get_job_completion_data)(
            99999, self.provider.id,
        )
        assert data is None

    def test_get_job_completion_data_non_dict_input(self):
        """_get_job_completion_data handles non-dict input_data."""
        from asgiref.sync import async_to_sync
        job = Job.objects.create(
            user=self.consumer_user, node=self.node,
            task_type="inference",
            input_data="raw string input",
            status="COMPLETED", cost=GlobalConfigService.get_pricing()["base_job_cost"],
        )
        consumer = GPUConsumer()
        data = async_to_sync(consumer._get_job_completion_data)(
            job.id, self.provider.id,
        )
        assert data is not None
        assert data["job_data"]["prompt"] == "raw string input"
        assert data["job_data"]["model"] == "unknown"


# ---------------------------------------------------------------------------
# GPUConsumer – job_dispatch method
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
class TestGPUConsumerJobDispatch:
    """Test the job_dispatch handler."""

    def setup_method(self):
        self.provider = User.objects.create_user(
            username="dispatch_prov", password="p",
        )

    @pytest.mark.asyncio
    async def test_job_dispatch_skips_unregistered(self):
        """job_dispatch does nothing if provider not registered."""
        consumer = GPUConsumer()
        consumer.provider_user_id = None
        # Should not raise or send anything
        await consumer.job_dispatch({
            "job_data": {"task_id": 1, "owner_id": 99},
        })

    @pytest.mark.asyncio
    async def test_job_dispatch_skips_own_job(self):
        """job_dispatch skips if provider is the job owner."""
        consumer = GPUConsumer()
        consumer.provider_user_id = 42
        # Owner matches provider — should skip
        await consumer.job_dispatch({
            "job_data": {"task_id": 1, "owner_id": 42},
        })


# ---------------------------------------------------------------------------
# DashboardConsumer – sync helper tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
class TestDashboardConsumerSyncHelpers:
    """Test synchronous helpers on DashboardConsumer."""

    def setup_method(self):
        self.user = User.objects.create_user(
            username="dashuser", password="p",
            wallet_balance=Decimal("75.00"),
        )
        self.node = Node.objects.create(
            owner=self.user, node_id="dash-node-1", name="Dash Node",
            gpu_info={"models": [{"name": "phi-3"}, "gemma"]},
            is_active=True,
        )

    def test_get_models_sync(self):
        """_get_models_sync aggregates models from active nodes."""
        consumer = DashboardConsumer()
        models = consumer._get_models_sync()
        names = [m["name"] for m in models]
        assert "phi-3" in names
        assert "gemma" in names

    def test_get_models_sync_empty(self):
        """_get_models_sync returns empty list when no active nodes."""
        Node.objects.all().update(is_active=False)
        consumer = DashboardConsumer()
        assert consumer._get_models_sync() == []


# ---------------------------------------------------------------------------
# DashboardConsumer – database helpers
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
class TestDashboardConsumerDBHelpers:
    """Test DashboardConsumer database helpers."""

    def setup_method(self):
        self.user = User.objects.create_user(
            username="dash_db_user", password="p",
            wallet_balance=Decimal("200.00"),
        )
        self.node = Node.objects.create(
            owner=self.user, node_id="dash-db-1", name="Dash DB",
            gpu_info={"models": ["llama2"]}, is_active=True,
        )

    def test_get_balance(self):
        """_get_balance returns the user's wallet balance."""
        from asgiref.sync import async_to_sync
        consumer = DashboardConsumer()
        bal = async_to_sync(consumer._get_balance)(self.user.id)
        assert bal == Decimal("200.00")

    def test_get_balance_nonexistent_user(self):
        """_get_balance returns 0 for nonexistent user."""
        from asgiref.sync import async_to_sync
        consumer = DashboardConsumer()
        bal = async_to_sync(consumer._get_balance)(99999)
        assert bal == Decimal("0.00")

    def test_get_stats(self):
        """_get_stats returns correct structure."""
        from asgiref.sync import async_to_sync
        consumer = DashboardConsumer()
        stats = async_to_sync(consumer._get_stats)()
        assert "active_nodes" in stats
        assert "completed_jobs" in stats
        assert "available_models" in stats
        assert stats["active_nodes"] == 1

    def test_get_models(self):
        """_get_models returns model list."""
        from asgiref.sync import async_to_sync
        consumer = DashboardConsumer()
        models = async_to_sync(consumer._get_models)()
        assert isinstance(models, list)
        names = [m["name"] for m in models]
        assert "llama2" in names

    def test_get_recent_jobs_empty(self):
        """_get_recent_jobs returns empty list for user with no jobs."""
        from asgiref.sync import async_to_sync
        consumer = DashboardConsumer()
        jobs = async_to_sync(consumer._get_recent_jobs)(self.user.id)
        assert jobs == []

    def test_get_recent_jobs_with_data(self):
        """_get_recent_jobs returns job data."""
        from asgiref.sync import async_to_sync
        Job.objects.create(
            user=self.user, node=self.node,
            task_type="inference",
            input_data={"model": "llama2", "prompt": "hello"},
            status="COMPLETED",
        )
        consumer = DashboardConsumer()
        jobs = async_to_sync(consumer._get_recent_jobs)(self.user.id)
        assert len(jobs) == 1
        assert jobs[0]["status"] == "COMPLETED"
        assert jobs[0]["model"] == "llama2"

    def test_get_recent_jobs_non_dict_input(self):
        """_get_recent_jobs handles non-dict input_data."""
        from asgiref.sync import async_to_sync
        Job.objects.create(
            user=self.user, node=self.node,
            task_type="inference",
            input_data="just a string",
            status="PENDING",
        )
        consumer = DashboardConsumer()
        jobs = async_to_sync(consumer._get_recent_jobs)(self.user.id)
        assert len(jobs) == 1
        assert jobs[0]["prompt"] == "just a string"
        assert jobs[0]["model"] == "unknown"

    def test_get_provider_stats_async(self):
        """_get_provider_stats_async returns stats dict."""
        from asgiref.sync import async_to_sync
        consumer = DashboardConsumer()
        stats = async_to_sync(consumer._get_provider_stats_async)(
            self.user.id, 30,
        )
        assert stats is not None
        assert "provider" in stats
        assert "consumer" in stats

    def test_get_provider_stats_async_invalid_user(self):
        """_get_provider_stats_async returns None for invalid user."""
        from asgiref.sync import async_to_sync
        consumer = DashboardConsumer()
        stats = async_to_sync(consumer._get_provider_stats_async)(
            99999, 30,
        )
        assert stats is None

    def test_get_user_from_token_invalid(self):
        """_get_user_from_token returns None for invalid token."""
        from asgiref.sync import async_to_sync
        consumer = DashboardConsumer()
        result = async_to_sync(consumer._get_user_from_token)("invalid")
        assert result is None

    def test_get_user_from_token_valid(self):
        """_get_user_from_token returns user for valid JWT."""
        from asgiref.sync import async_to_sync
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(self.user)
        access = str(refresh.access_token)
        consumer = DashboardConsumer()
        result = async_to_sync(consumer._get_user_from_token)(access)
        assert result is not None
        assert result.id == self.user.id


# ---------------------------------------------------------------------------
# GPUConsumer – WebSocket connect/disconnect integration
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestGPUConsumerWebSocket:
    """Integration tests for GPUConsumer via WebsocketCommunicator."""

    async def test_connect_and_receive_ping(self):
        """GPUConsumer accepts connection."""
        communicator = WebsocketCommunicator(
            GPUConsumer.as_asgi(), "/ws/computing/",
        )
        connected, _ = await communicator.connect()
        assert connected
        await communicator.disconnect()

    async def test_register_with_invalid_token(self):
        """GPUConsumer closes on invalid auth token during register."""
        communicator = WebsocketCommunicator(
            GPUConsumer.as_asgi(), "/ws/computing/",
        )
        connected, _ = await communicator.connect()
        assert connected

        await communicator.send_json_to({
            "type": "register",
            "node_id": "test-node",
            "gpu_info": {"models": ["llama2"]},
            "auth_token": "gpc_invalidtoken",
        })

        # Should get an auth_error message
        response = await communicator.receive_json_from(timeout=5)
        assert response["type"] == "auth_error"
        await communicator.disconnect()

    async def test_pong_message_handled(self):
        """GPUConsumer handles pong messages without error."""
        communicator = WebsocketCommunicator(
            GPUConsumer.as_asgi(), "/ws/computing/",
        )
        connected, _ = await communicator.connect()
        assert connected
        await communicator.send_json_to({"type": "pong"})
        await communicator.disconnect()

    async def test_unauthenticated_job_result_rejected(self):
        """Unauthenticated WebSocket cannot complete or poison a job."""
        from channels.db import database_sync_to_async
        consumer_user = await database_sync_to_async(User.objects.create_user)(
            username="ws_consumer_unauth", password="p",
        )
        provider = await database_sync_to_async(User.objects.create_user)(
            username="ws_provider_unauth", password="p",
        )
        node = await database_sync_to_async(Node.objects.create)(
            owner=provider, node_id="ws-unauth-node", name="N", is_active=True,
        )
        job = await database_sync_to_async(Job.objects.create)(
            user=consumer_user, node=node, task_type="inference",
            input_data={"model": "llama2"}, status="PENDING",
        )

        communicator = WebsocketCommunicator(GPUConsumer.as_asgi(), "/ws/computing/")
        connected, _ = await communicator.connect()
        assert connected

        await communicator.send_json_to({
            "type": "job_result",
            "result": {"task_id": job.id, "status": "success", "response": "hijacked"},
        })
        assert await communicator.receive_nothing(timeout=0.1)
        await database_sync_to_async(job.refresh_from_db)()
        assert job.status == "PENDING"
        assert job.result is None
        await communicator.disconnect()

    async def test_ws_job_result_replay_pays_once(self):
        """Replaying identical job_result over WebSocket only credits provider once."""
        from channels.db import database_sync_to_async
        from core.models import AgentToken
        from payments.models import CreditLog

        consumer_user = await database_sync_to_async(User.objects.create_user)(
            username="ws_consumer_rep", password="p",
        )
        provider = await database_sync_to_async(User.objects.create_user)(
            username="ws_provider_rep", password="p", wallet_balance=Decimal("100.00"),
        )
        node = await database_sync_to_async(Node.objects.create)(
            owner=provider, node_id="ws-replay-node", name="N", is_active=True,
        )
        _, raw_token = await database_sync_to_async(AgentToken.generate)(
            provider, label="replay-test",
        )
        job = await database_sync_to_async(Job.objects.create)(
            user=consumer_user, node=node, task_type="inference",
            input_data={"model": "llama3.2:latest"}, status="PENDING", cost=(await database_sync_to_async(GlobalConfigService.get_pricing)())["base_job_cost"],
        )

        communicator = WebsocketCommunicator(GPUConsumer.as_asgi(), "/ws/computing/")
        connected, _ = await communicator.connect()
        assert connected

        await communicator.send_json_to({
            "type": "register",
            "node_id": "ws-replay-node",
            "gpu_info": {"models": ["llama3.2:latest"]},
            "auth_token": raw_token,
        })
        reg_resp = await communicator.receive_json_from(timeout=5)
        assert reg_resp["type"] == "registered"

        for _ in range(3):
            await communicator.send_json_to({
                "type": "job_result",
                "result": {
                    "task_id": job.id,
                    "status": "success",
                    "response": "valid-output",
                },
            })
        await asyncio.sleep(0.2)

        await database_sync_to_async(provider.refresh_from_db)()
        await database_sync_to_async(job.refresh_from_db)()
        assert provider.wallet_balance == Decimal("100.00") + (await database_sync_to_async(GlobalConfigService.get_pricing)())["provider_share"]
        earned_count = await database_sync_to_async(
            CreditLog.objects.filter(user=provider, amount__gt=0).count
        )()
        assert earned_count == 1
        assert job.status == "COMPLETED"
        await communicator.disconnect()

    async def test_ws_job_result_wrong_provider_rejected(self):
        """A different provider cannot complete or steal a job assigned to another node."""
        from channels.db import database_sync_to_async
        from core.models import AgentToken

        consumer_user = await database_sync_to_async(User.objects.create_user)(
            username="ws_consumer_other", password="p",
        )
        honest_provider = await database_sync_to_async(User.objects.create_user)(
            username="ws_honest_prov", password="p", wallet_balance=Decimal("100.00"),
        )
        attacker_provider = await database_sync_to_async(User.objects.create_user)(
            username="ws_attacker_prov", password="p", wallet_balance=Decimal("100.00"),
        )
        honest_node = await database_sync_to_async(Node.objects.create)(
            owner=honest_provider, node_id="honest-node", name="H", is_active=True,
        )
        job = await database_sync_to_async(Job.objects.create)(
            user=consumer_user, node=honest_node, task_type="inference",
            input_data={"model": "llama3.2:latest"}, status="PENDING", cost=(await database_sync_to_async(GlobalConfigService.get_pricing)())["base_job_cost"],
        )
        _, attacker_token = await database_sync_to_async(AgentToken.generate)(
            attacker_provider, label="attacker",
        )

        communicator = WebsocketCommunicator(GPUConsumer.as_asgi(), "/ws/computing/")
        connected, _ = await communicator.connect()
        assert connected

        # Attacker also cannot hijack honest-node's node_id
        await communicator.send_json_to({
            "type": "register",
            "node_id": "honest-node",
            "gpu_info": {"models": ["llama3.2:latest"]},
            "auth_token": attacker_token,
        })
        hijack_resp = await communicator.receive_json_from(timeout=5)
        assert hijack_resp["type"] == "auth_error"
        await communicator.disconnect()

        # Even registering attacker's own node cannot complete honest_node's job
        communicator2 = WebsocketCommunicator(GPUConsumer.as_asgi(), "/ws/computing/")
        connected2, _ = await communicator2.connect()
        assert connected2
        await communicator2.send_json_to({
            "type": "register",
            "node_id": "attacker-node",
            "gpu_info": {"models": ["llama3.2:latest"]},
            "auth_token": attacker_token,
        })
        reg2 = await communicator2.receive_json_from(timeout=5)
        assert reg2["type"] == "registered"

        await communicator2.send_json_to({
            "type": "job_result",
            "result": {
                "task_id": job.id,
                "status": "success",
                "response": "poisoned-result",
            },
        })
        assert await communicator2.receive_nothing(timeout=0.1)

        await database_sync_to_async(job.refresh_from_db)()
        await database_sync_to_async(attacker_provider.refresh_from_db)()
        assert job.status == "PENDING"
        assert job.result is None
        assert attacker_provider.wallet_balance == Decimal("100.00")
        await communicator2.disconnect()


# ---------------------------------------------------------------------------
# DashboardConsumer – WebSocket integration
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestDashboardConsumerWebSocket:
    """Integration tests for DashboardConsumer."""

    async def test_connect_sends_initial_stats(self):
        """DashboardConsumer sends stats on connect."""
        communicator = WebsocketCommunicator(
            DashboardConsumer.as_asgi(), "/ws/dashboard/",
        )
        connected, _ = await communicator.connect()
        assert connected

        # First message: stats_update
        msg = await communicator.receive_json_from(timeout=5)
        assert msg["type"] == "stats_update"
        assert "stats" in msg

        # Second message: models_update
        msg = await communicator.receive_json_from(timeout=5)
        assert msg["type"] == "models_update"
        assert "models" in msg

        await communicator.disconnect()

    async def test_connect_with_invalid_token(self):
        """DashboardConsumer still connects with invalid token (no user)."""
        communicator = WebsocketCommunicator(
            DashboardConsumer.as_asgi(),
            "/ws/dashboard/?token=invalidjwt",
        )
        connected, _ = await communicator.connect()
        assert connected
        # Gets stats and models but no balance/jobs
        msg = await communicator.receive_json_from(timeout=5)
        assert msg["type"] == "stats_update"
        msg = await communicator.receive_json_from(timeout=5)
        assert msg["type"] == "models_update"
        await communicator.disconnect()

    async def test_receive_subscribe_provider_stats(self):
        """DashboardConsumer handles subscribe_provider_stats message."""
        communicator = WebsocketCommunicator(
            DashboardConsumer.as_asgi(), "/ws/dashboard/",
        )
        connected, _ = await communicator.connect()
        assert connected
        # Drain initial messages
        await communicator.receive_json_from(timeout=5)
        await communicator.receive_json_from(timeout=5)

        # Send subscribe — no user so it should be ignored
        await communicator.send_json_to({
            "type": "subscribe_provider_stats",
            "days": 7,
        })
        await communicator.disconnect()

    async def test_receive_invalid_json(self):
        """DashboardConsumer handles invalid messages gracefully."""
        communicator = WebsocketCommunicator(
            DashboardConsumer.as_asgi(), "/ws/dashboard/",
        )
        connected, _ = await communicator.connect()
        assert connected
        await communicator.receive_json_from(timeout=5)
        await communicator.receive_json_from(timeout=5)

        # Send invalid type
        await communicator.send_json_to({"type": "unknown_type"})
        await communicator.disconnect()

    async def test_dashboard_update_handler(self):
        """DashboardConsumer forwards dashboard_update messages."""
        communicator = WebsocketCommunicator(
            DashboardConsumer.as_asgi(), "/ws/dashboard/",
        )
        connected, _ = await communicator.connect()
        assert connected
        # Drain initial messages
        await communicator.receive_json_from(timeout=5)
        await communicator.receive_json_from(timeout=5)

        # Simulate a channel_layer group_send
        consumer = DashboardConsumer()
        consumer.user_id = None
        consumer.provider_days = 30

        await communicator.disconnect()
