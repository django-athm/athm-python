"""ATH Móvil API Client implementation."""

import json
import time
from typing import Any, Self

import httpx
from pydantic import ValidationError as PydanticValidationError

from athm.constants import (
    BASE_URL,
    DEFAULT_HEADERS,
    ENDPOINTS,
    MAX_RETRIES,
    REQUEST_TIMEOUT,
    WEBHOOK_BASE_URL,
    WEBHOOK_SUBSCRIBE_ENDPOINT,
)
from athm.exceptions import (
    AuthenticationError,
    NetworkError,
    TimeoutError,
    TransactionError,
    ValidationError,
    create_exception_from_response,
)
from athm.models import (
    CancelPaymentRequest,
    FindPaymentRequest,
    PaymentItem,
    PaymentRequest,
    PaymentResponse,
    RefundRequest,
    RefundResponse,
    SuccessResponse,
    TransactionResponse,
    TransactionStatus,
    UpdatePhoneRequest,
    WebhookSubscriptionRequest,
)


class ATHMovilClient:
    """Client for interacting with ATH Móvil Payment API.

    This client provides synchronous methods for all ATH Móvil API operations.

    Attributes:
        public_token: Your ATH Business public token
        private_token: Your ATH Business private token (optional, required for refunds)
        base_url: API base URL (defaults to production)
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts
        verify_ssl: Whether to verify SSL certificates
    """

    def __init__(
        self,
        public_token: str,
        private_token: str | None = None,
        base_url: str = BASE_URL,
        timeout: float | int | None = REQUEST_TIMEOUT,
        max_retries: int = MAX_RETRIES,
        verify_ssl: bool = True,
    ) -> None:
        """Initialize the ATH Móvil client.

        Args:
            public_token: Your ATH Business public token
            private_token: Your ATH Business private token (optional)
            base_url: API base URL
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts
            verify_ssl: Whether to verify SSL certificates

        Raises:
            ValidationError: If public_token is empty
        """
        if not public_token or not public_token.strip():
            raise ValidationError("public_token is required and cannot be empty")

        self.public_token = public_token
        self.private_token = private_token
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.verify_ssl = verify_ssl

        self._sync_client: httpx.Client | None = None
        self._auth_tokens: dict[str, str] = {}

    def _create_client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.base_url,
            headers=DEFAULT_HEADERS,
            timeout=self.timeout,
            verify=self.verify_ssl,
        )

    def __enter__(self) -> Self:
        """Enter context manager."""
        return self

    def __exit__(self, *args: Any) -> None:
        """Exit context manager."""
        self.close()

    @property
    def sync_client(self) -> httpx.Client:
        """Lazily initialize and return the HTTP client."""
        if self._sync_client is None:
            self._sync_client = self._create_client()
        return self._sync_client

    def _handle_response(self, response: httpx.Response) -> dict[str, Any]:
        try:
            data: dict[str, Any] = response.json()
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise NetworkError(
                f"Invalid JSON response: {e}",
                status_code=response.status_code,
            ) from e

        if not isinstance(data, dict):
            raise NetworkError("Expected a JSON object", status_code=response.status_code)
        # The webhook service echoes merchant credentials in its response.
        data.pop("privateToken", None)
        data.pop("publicToken", None)
        if not response.is_success or data.get("status") == "error":
            raise create_exception_from_response(data, response.status_code)

        return data

    def _make_request(
        self,
        method: str,
        endpoint: str,
        json_data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:

        retries = 0
        while True:
            try:
                response = self.sync_client.request(
                    method, endpoint, json=json_data, headers=headers
                )
                return self._handle_response(response)
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                # A lost response does not mean that a charge or refund failed.
                safe = endpoint == ENDPOINTS["find_payment"] or isinstance(
                    exc, httpx.ConnectError | httpx.ConnectTimeout
                )
                if not safe or retries >= self.max_retries:
                    error = (
                        TimeoutError if isinstance(exc, httpx.TimeoutException) else NetworkError
                    )
                    raise error(f"{type(exc).__name__}: {exc}") from exc
                time.sleep(2**retries)
                retries += 1
            except httpx.HTTPError as exc:
                raise NetworkError(f"HTTP error: {exc}") from exc

    def create_payment(
        self,
        total: str,
        phone_number: str,
        items: list[PaymentItem],
        **kwargs: Any,
    ) -> PaymentResponse:
        """Create a payment ticket.

        Args:
            total: Total amount (1.00 to 1500.00)
            phone_number: Customer phone number (10 digits)
            items: List of payment items
            **kwargs: Required metadata1 and metadata2, optional tax, subtotal and timeout.

        Returns:
            PaymentResponse with ecommerce_id and auth_token

        Raises:
            ValidationError: On invalid input
            ATHMovilError: On API errors
        """
        try:
            request_data = PaymentRequest(
                public_token=self.public_token,
                total=total,
                phone_number=phone_number,
                items=items,
                **kwargs,
            )
        except PydanticValidationError as e:
            raise ValidationError.from_pydantic(e, context="payment request") from e

        payload = request_data.model_dump(by_alias=True, exclude_none=True)
        # Evertec requires both item keys even when their values are null.
        for item in payload["items"]:
            item.setdefault("tax", None)
            item.setdefault("metadata", None)
        response = self._make_request("POST", ENDPOINTS["payment"], json_data=payload)

        payment_response = PaymentResponse(**response)
        self._auth_tokens[payment_response.data.ecommerce_id] = payment_response.data.auth_token

        return payment_response

    def find_payment(self, ecommerce_id: str) -> TransactionResponse:
        """Check payment status.

        Args:
            ecommerce_id: The payment ID to check

        Returns:
            TransactionResponse with current status

        Raises:
            ATHMovilError: On API errors
        """
        request_data = FindPaymentRequest(
            ecommerce_id=ecommerce_id,
            public_token=self.public_token,
        )

        response = self._make_request(
            "POST",
            ENDPOINTS["find_payment"],
            json_data=request_data.model_dump(by_alias=True),
        )

        return TransactionResponse(**response)

    def authorize_payment(
        self,
        ecommerce_id: str,
        auth_token: str | None = None,
    ) -> TransactionResponse:
        """Authorize and complete a confirmed payment.

        Args:
            ecommerce_id: The payment ID to authorize
            auth_token: JWT token from create_payment (if not stored internally)

        Returns:
            TransactionResponse with completed transaction details

        Raises:
            AuthenticationError: If no auth token available
            ATHMovilError: On API errors
        """
        token = auth_token or self._auth_tokens.get(ecommerce_id)
        if not token:
            raise AuthenticationError(
                "No auth token available. Create payment first or provide auth_token."
            )

        headers = {"Authorization": f"Bearer {token}"}

        response = self._make_request(
            "POST",
            ENDPOINTS["authorization"],
            headers=headers,
        )

        return TransactionResponse(**response)

    def update_phone_number(
        self,
        ecommerce_id: str,
        phone_number: str,
        auth_token: str | None = None,
    ) -> SuccessResponse:
        """Assign a phone number to a payment that has none.

        Args:
            ecommerce_id: The payment ID
            phone_number: New phone number (10 digits)
            auth_token: JWT token (if not stored internally)

        Returns:
            SuccessResponse

        Raises:
            AuthenticationError: If no auth token available
            ValidationError: On invalid phone number
            TransactionError: If the payment already has a number (BTRA_0041)
            ATHMovilError: On API errors
        """
        token = auth_token or self._auth_tokens.get(ecommerce_id)
        if not token:
            raise AuthenticationError("No auth token available")

        try:
            request_data = UpdatePhoneRequest(
                ecommerce_id=ecommerce_id,
                phone_number=phone_number,
            )
        except PydanticValidationError as e:
            raise ValidationError.from_pydantic(e, context="phone number") from e

        headers = {"Authorization": f"Bearer {token}"}

        response = self._make_request(
            "PUT",
            ENDPOINTS["update_phone"],
            json_data=request_data.model_dump(by_alias=True),
            headers=headers,
        )

        return SuccessResponse(**response)

    def cancel_payment(self, ecommerce_id: str) -> SuccessResponse:
        """Cancel an open payment.

        Args:
            ecommerce_id: The payment ID to cancel

        Returns:
            SuccessResponse

        Raises:
            ATHMovilError: On API errors
        """
        request_data = CancelPaymentRequest(
            ecommerce_id=ecommerce_id,
            public_token=self.public_token,
        )

        response = self._make_request(
            "POST",
            ENDPOINTS["cancel"],
            json_data=request_data.model_dump(by_alias=True),
        )

        self._auth_tokens.pop(ecommerce_id, None)

        return SuccessResponse(**response)

    def refund_payment(
        self,
        reference_number: str,
        amount: str,
        message: str | None = None,
    ) -> RefundResponse:
        """Process a refund for a completed transaction.

        Args:
            reference_number: Original transaction reference
            amount: Amount to refund
            message: Optional refund message (max 50 chars)

        Returns:
            RefundResponse with refund details

        Raises:
            AuthenticationError: If private_token not configured
            ValidationError: On invalid input
            ATHMovilError: On API errors
        """
        if not self.private_token:
            raise AuthenticationError("Private token required for refunds")

        try:
            request_data = RefundRequest(
                public_token=self.public_token,
                private_token=self.private_token,
                reference_number=reference_number,
                amount=amount,
                message=message,
            )
        except PydanticValidationError as e:
            raise ValidationError.from_pydantic(e, context="refund request") from e

        response = self._make_request(
            "POST",
            ENDPOINTS["refund"],
            json_data=request_data.model_dump(by_alias=True, exclude_none=True),
        )

        return RefundResponse(**response)

    def wait_for_confirmation(
        self,
        ecommerce_id: str,
        timeout: int = 300,
        polling_interval: float = 2.0,
    ) -> bool:
        """Wait for customer to confirm payment.

        Polls payment status until customer confirms or timeout is reached.

        Args:
            ecommerce_id: The payment ID from create_payment()
            timeout: Maximum seconds to wait (default: 300)
            polling_interval: Seconds between status checks (default: 2.0)

        Returns:
            True if payment was confirmed

        Raises:
            TimeoutError: If timeout exceeded without confirmation
            TransactionError: If payment was cancelled

        Example:
            >>> payment = client.create_payment(...)
            >>> client.wait_for_confirmation(payment.data.ecommerce_id)
            >>> result = client.authorize_payment(payment.data.ecommerce_id)
        """
        if polling_interval <= 0:
            raise ValueError("polling_interval must be positive")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            status = self.find_payment(ecommerce_id)

            if status.data and status.data.ecommerce_status == TransactionStatus.CONFIRM:
                return True
            elif status.data and status.data.ecommerce_status == TransactionStatus.CANCEL:
                raise TransactionError(
                    "Payment was cancelled",
                    error_code="PAYMENT_CANCELLED",
                )

            time.sleep(max(0, min(polling_interval, deadline - time.monotonic())))

        raise TimeoutError(
            f"Payment not confirmed within {timeout} seconds",
            error_code="POLLING_TIMEOUT",
        )

    def close(self) -> None:
        """Close HTTP client and cleanup resources."""
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None

    def subscribe_webhook(
        self,
        listener_url: str,
        *,
        payment_received: bool = True,
        refund_sent: bool = True,
        donation_received: bool = False,
        ecommerce_completed: bool = True,
        ecommerce_cancelled: bool = True,
        ecommerce_expired: bool = True,
        simulated: bool | None = None,
    ) -> dict[str, Any]:
        """Subscribe to ATH Movil webhook events.

        Registers a webhook listener URL to receive transaction notifications.
        Requires private_token to be configured on the client.

        Ref: https://github.com/evertec/athmovil-webhooks#subscribe-via-web-service

        Args:
            listener_url: HTTPS URL to receive webhook POST requests
            payment_received: Subscribe to payment notifications (default: True)
            refund_sent: Subscribe to refund notifications (default: True)
            donation_received: Subscribe to donation notifications (default: False)
            ecommerce_completed: Subscribe to eCommerce completed events (default: True)
            ecommerce_cancelled: Subscribe to eCommerce cancelled events (default: True)
            ecommerce_expired: Subscribe to eCommerce expired events (default: True)
            simulated: Enable test events, or omit to use the service default.

        Returns:
            Subscription settings without merchant tokens.

        Raises:
            AuthenticationError: If private_token not configured
            ValidationError: If listener_url is invalid
            ATHMovilError: On API errors

        Example:
            ```python
            client = ATHMovilClient(
                public_token="your_public_token",
                private_token="your_private_token",
            )

            client.subscribe_webhook(
                listener_url="https://yoursite.com/webhooks/athm",
                payment_received=True,
                refund_sent=True,
            )
            ```
        """
        if not self.private_token:
            raise AuthenticationError("private_token is required to subscribe to webhooks")

        try:
            request = WebhookSubscriptionRequest(
                public_token=self.public_token,
                private_token=self.private_token,
                listener_url=listener_url,
                payment_received_event=payment_received,
                refund_sent_event=refund_sent,
                donation_received_event=donation_received,
                ecommerce_payment_received_event=ecommerce_completed,
                ecommerce_payment_cancelled_event=ecommerce_cancelled,
                ecommerce_payment_expired_event=ecommerce_expired,
                simulated_event=simulated,
            )
        except PydanticValidationError as e:
            raise ValidationError.from_pydantic(e, context="webhook subscription") from e

        # Webhook subscription uses a different base URL than the payment API
        url = f"{WEBHOOK_BASE_URL}{WEBHOOK_SUBSCRIBE_ENDPOINT}"

        return self._make_request(
            "POST", url, json_data=request.model_dump(by_alias=True, exclude_none=True)
        )
