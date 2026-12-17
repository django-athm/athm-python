"""Pydantic models for ATH Movil webhook payloads.

Ref: https://github.com/evertec/athmovil-webhooks
"""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import AliasChoices, BeforeValidator, Field, field_validator

from athm.models.base import ATHMovilBaseModel


class WebhookEventType(StrEnum):
    """Webhook event types from ATH Movil.

    Ref: https://github.com/evertec/athmovil-webhooks#transaction-types

    Attributes:
        SIMULATED: Test/simulated payment event
        PAYMENT: Standard payment received
        DONATION: Donation received
        REFUND: Refund sent to customer
        ECOMMERCE: eCommerce transaction (completed, cancelled, or expired)
    """

    SIMULATED = "simulated"
    PAYMENT = "payment"
    DONATION = "donation"
    REFUND = "refund"
    ECOMMERCE = "ecommerce"


class WebhookStatus(StrEnum):
    """Webhook payload status values.

    Ref: https://github.com/evertec/athmovil-webhooks#event-types
    """

    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


EmptyAsNone = BeforeValidator(lambda value: None if value == "" else value)
OptionalAmount = Annotated[Decimal | None, EmptyAsNone]


class WebhookItem(ATHMovilBaseModel):
    """Item in webhook payload.

    Ref: https://github.com/evertec/athmovil-webhooks#webhook-payload-structure
    """

    name: str
    description: str
    price: Decimal
    quantity: int
    tax: OptionalAmount = None
    metadata: str | None = None
    sku: str | None = None
    formatted_price: str | None = Field(None, alias="formattedPrice")


class WebhookPayload(ATHMovilBaseModel):
    """Parsed and normalized webhook payload from ATH Movil.

    This model normalizes the various inconsistencies in the ATH Movil webhook API:
    - Field naming (dailyTransactionID vs dailyTransactionId, subTotal vs subtotal)
    - Data types (string decimals vs numbers)
    - Status values (CANCEL -> cancelled, COMPLETED -> completed)
    - Transaction types (ECOMMERCE -> ecommerce)

    Ref: https://github.com/evertec/athmovil-webhooks#webhook-payload-structure
    """

    # Transaction identification
    transaction_type: WebhookEventType = Field(..., alias="transactionType")
    status: WebhookStatus
    reference_number: str | None = Field(None, alias="referenceNumber")
    daily_transaction_id: str | None = Field(
        None,
        validation_alias=AliasChoices("dailyTransactionID", "dailyTransactionId"),
        coerce_numbers_to_str=True,
    )

    # Timestamps
    date: datetime
    transaction_date: Annotated[datetime | None, EmptyAsNone] = Field(
        None, validation_alias="transactionDate"
    )

    # Customer info
    name: str | None = None
    phone_number: str | None = Field(None, alias="phoneNumber", coerce_numbers_to_str=True)
    email: str | None = None
    message: str | None = None

    # Amounts (normalized to Decimal)
    total: Decimal
    tax: OptionalAmount = None
    subtotal: OptionalAmount = Field(None, validation_alias=AliasChoices("subtotal", "subTotal"))
    fee: OptionalAmount = None
    net_amount: OptionalAmount = Field(None, alias="netAmount")
    total_refunded_amount: OptionalAmount = Field(None, validation_alias="totalRefundedAmount")

    # Metadata
    metadata1: str | None = None
    metadata2: str | None = None
    items: list[WebhookItem] = Field(default_factory=list)

    # eCommerce-specific fields
    ecommerce_id: str | None = Field(None, alias="ecommerceId")
    business_name: str | None = Field(None, alias="businessName")
    is_non_profit: bool | None = Field(None, alias="isNonProfit")
    reference_transaction_id: str | None = Field(None, alias="referenceTransactionId")

    @field_validator("transaction_type", "status", mode="before")
    @classmethod
    def normalize_event(cls, value: object) -> object:
        """Handle mixed casing and the eCommerce CANCEL status."""
        if not isinstance(value, str):
            return value
        value = value.lower()
        return "cancelled" if value == "cancel" else value


class WebhookSubscriptionRequest(ATHMovilBaseModel):
    """Request model for webhook subscription.

    Ref: https://github.com/evertec/athmovil-webhooks#subscribe-via-web-service
    """

    public_token: str = Field(..., alias="publicToken")
    private_token: str = Field(..., alias="privateToken")
    listener_url: str = Field(..., alias="listenerURL")
    simulated_event: bool | None = Field(None, alias="simulatedEvent")
    payment_received_event: bool = Field(True, alias="paymentReceivedEvent")
    refund_sent_event: bool = Field(True, alias="refundSentEvent")
    donation_received_event: bool = Field(False, alias="donationReceivedEvent")
    ecommerce_payment_received_event: bool = Field(True, alias="ecommercePaymentReceivedEvent")
    ecommerce_payment_cancelled_event: bool = Field(True, alias="ecommercePaymentCancelledEvent")
    ecommerce_payment_expired_event: bool = Field(True, alias="ecommercePaymentExpiredEvent")

    @field_validator("listener_url")
    @classmethod
    def validate_https(cls, v: str) -> str:
        """Ensure listener URL uses HTTPS.

        ATH Movil requires HTTPS for webhook endpoints and rejects
        self-signed certificates.

        Ref: https://github.com/evertec/athmovil-webhooks#prerequisites
        """
        if not v.startswith("https://"):
            raise ValueError("Webhook listener URL must use HTTPS")
        return v
