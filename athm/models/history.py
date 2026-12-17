"""Records returned by ATH Business search and reporting."""

from datetime import datetime
from decimal import Decimal

from pydantic import AliasChoices, Field

from athm.models.base import ATHMovilBaseModel
from athm.models.payment import DailyTransactionId
from athm.models.webhooks import OptionalAmount, WebhookItem


class TransactionRecord(ATHMovilBaseModel):
    """A merchant ledger entry. Keep the reference exactly as received."""

    transaction_type: str = Field(alias="transactionType")
    status: str
    date: datetime
    reference_number: str = Field(alias="referenceNumber", min_length=1)
    daily_transaction_id: DailyTransactionId = None
    name: str | None = None
    phone_number: str | None = Field(None, alias="phoneNumber")
    email: str | None = None
    message: str | None = None
    total: Decimal
    tax: OptionalAmount = None
    subtotal: OptionalAmount = None
    fee: OptionalAmount = None
    net_amount: OptionalAmount = Field(None, alias="netAmount")
    total_refunded_amount: OptionalAmount = Field(
        None, validation_alias=AliasChoices("totalRefundedAmount", "totalRefundAmount")
    )
    metadata1: str | None = None
    metadata2: str | None = None
    items: list[WebhookItem] = Field(default_factory=list)
    bank_statement_deposit_date: str | None = Field(None, alias="bankStatementDepositDate")
