"""Views for wallet balance, deposits, and payment webhooks."""
from __future__ import annotations

import hashlib
import hmac
from typing import Any

from django.conf import settings
from rest_framework import generics, permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from core.mixins import SafeAPIExceptionMixin
from .models import Transaction, CreditLog
from .serializers import TransactionSerializer, CreditLogSerializer
from .services import CreditService


class HasValidWebhookSignature(permissions.BasePermission):
    """Require a valid HMAC-SHA256 webhook signature tied to transaction_id."""

    message = "Invalid or missing payment webhook signature."

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Verify X-Webhook-Signature against PAYMENT_WEBHOOK_SECRET."""
        secret = getattr(settings, "PAYMENT_WEBHOOK_SECRET", "")
        if not secret:
            return False

        signature = request.headers.get("X-Webhook-Signature", "")
        if not signature:
            return False

        transaction_id = view.kwargs.get("transaction_id", "")
        payload = f"{transaction_id}:".encode("utf-8") + request.body
        expected = hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(signature, expected)


class WalletBalanceView(SafeAPIExceptionMixin, APIView):
    """Return the user's wallet balance and credit log history."""

    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request: Request) -> Response:
        """Return wallet balance and recent credit log entries."""
        logs = CreditLog.objects.filter(user=request.user).order_by('-created_at')
        serializer = CreditLogSerializer(logs, many=True)
        return Response({
            "balance": request.user.wallet_balance,
            "logs": serializer.data
        })


class DepositView(SafeAPIExceptionMixin, generics.CreateAPIView):
    """Create a new deposit transaction."""

    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        # In real app, interacting with Stripe/Razorpay happens here to get ID
        # For prototype, we just create a pending transaction
        serializer.save(user=self.request.user, type='DEPOSIT', status='PENDING')


class MockPaymentWebhookView(SafeAPIExceptionMixin, APIView):
    """
    Simulates a webhook from Stripe/Razorpay to confirm payment.
    Requires a valid HMAC-SHA256 signature via X-Webhook-Signature.
    """

    permission_classes = (HasValidWebhookSignature,)

    def post(self, _request: Request, transaction_id: int) -> Response:
        """Process a verified payment webhook for the given transaction."""
        success = CreditService.process_transaction(transaction_id)
        if success:
            return Response({"status": "Transaction Processed"})
        return Response({"status": "Failed"}, status=status.HTTP_400_BAD_REQUEST)
