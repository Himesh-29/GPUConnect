"""Business logic for wallet credits and payment processing."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.db import transaction

from .models import CreditLog, Transaction

User = get_user_model()


class CreditService:
    """Service class for processing transactions and credit transfers."""
    @staticmethod
    @transaction.atomic
    def process_transaction(transaction_id: int) -> bool:
        """
        Finalizes a pending transaction and updates user wallet.
        """
        try:
            txn = Transaction.objects.select_for_update().get(id=transaction_id)
            if txn.status != 'PENDING' or txn.amount <= 0:
                return False

            user = User.objects.select_for_update().get(id=txn.user_id)
            if txn.type == 'DEPOSIT':
                user.wallet_balance += txn.amount
                CreditLog.objects.create(
                    user=user,
                    amount=txn.amount,
                    description=f"Deposit via {txn.gateway_id}"
                )
                txn.status = 'SUCCESS'
            elif txn.type == 'WITHDRAWAL':
                if user.wallet_balance < txn.amount:
                    txn.status = 'FAILED'
                    txn.save()
                    return False

                user.wallet_balance -= txn.amount
                CreditLog.objects.create(
                    user=user,
                    amount=-txn.amount,
                    description="Withdrawal request"
                )
                txn.status = 'SUCCESS'

            txn.save()
            user.save()
            return True
        except Transaction.DoesNotExist:
            return False

    @staticmethod
    @transaction.atomic
    def transfer_credits(
        sender: Any, receiver: Any, amount: Decimal, job_id: int | None = None
    ) -> None:
        """
        Transfers credits from Consumer (sender) to Provider (receiver).
        """
        if sender.wallet_balance < amount:
            raise ValueError("Insufficient funds")

        sender.wallet_balance -= amount
        sender.save()
        CreditLog.objects.create(
            user=sender,
            amount=-amount,
            description=f"Payment for Job {job_id}",
        )

        receiver.wallet_balance += amount
        receiver.save()
        CreditLog.objects.create(
            user=receiver,
            amount=amount,
            description=f"Earnings for Job {job_id}",
        )
