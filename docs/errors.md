# Error Handling

Complete guide to handling errors in the ATH Móvil unofficial library.

## Exception Hierarchy

All exceptions inherit from `ATHMovilError`:

```
ATHMovilError (base exception)
├── AuthenticationError          # Invalid tokens, auth failures
├── ValidationError              # Invalid amounts, phone, metadata
├── TransactionError             # Transaction state errors
├── TimeoutError                 # Network or polling timeout
├── RateLimitError               # Too many requests
├── NetworkError                 # Connection issues
└── InternalServerError          # ATH Móvil server errors
```

## Basic Error Handling

### Catch Specific Exceptions

```python
from athm import (
    ATHMovilClient,
    AuthenticationError,
    ValidationError,
    TransactionError,
    TimeoutError,
    ATHMovilError
)

client = ATHMovilClient(public_token="...")

try:
    payment = client.create_payment(
        metadata1="Order-123",
        metadata2="Web",
        items=[],
        total="50.00",
        phone_number="7875551234",
        subtotal="50.00",
        tax="0.00"
    )

except ValidationError as e:
    # Invalid amount, phone, or metadata
    print(f"Validation failed: {e}")
    print(f"Error code: {e.error_code}")

except AuthenticationError as e:
    # Invalid or expired token
    print(f"Authentication failed: {e}")
    print("Check your PUBLIC_TOKEN")

except TransactionError as e:
    # Transaction state errors
    print(f"Transaction error: {e}")

except TimeoutError as e:
    # Network or polling timeout
    print(f"Request timed out: {e}")

except ATHMovilError as e:
    # Catch-all for any API error
    print(f"ATH Móvil error: {e}")

finally:
    client.close()
```

### Exception Attributes

All exceptions include:

```python
try:
    payment = client.create_payment(...)
except ATHMovilError as e:
    print(f"Message: {e}")
    print(f"Error code: {e.error_code}")  # May be None
    print(f"Status code: {e.status_code}")  # May be None
    print(f"Response: {e.response_data}")  # Full API response
```

## Complete Error Code Reference

### Authentication Errors

Authentication failures, invalid or expired tokens.

| Error Code | Description | Solution |
|------------|-------------|----------|
| `token.invalid.header` | No authorization header provided | Ensure `public_token` is set when creating client |
| `token.expired` | Authorization token has expired | Generate new token in ATH Business portal |
| `BTRA_0401` | Authorization token issue | Check token format and validity |
| `BTRA_0402` | Authorization token issue | Check token format and validity |
| `BTRA_0403` | Authorization token issue | Check token format and validity |
| `BTRA_0017` | Invalid authorization token | Use correct public token from ATH Business |

**Recovery Strategy:**
```python
try:
    payment = client.create_payment(...)
except AuthenticationError as e:
    if "expired" in str(e).lower():
        # Token expired - user needs new one
        notify_admin("ATH token expired, please update")
    else:
        # Invalid token
        log_error(f"Check ATH_PUBLIC_TOKEN: {e}")
    raise  # Can't recover automatically
```

### Validation Errors

Invalid input data (amounts, phone numbers, metadata).

| Error Code | Description | Solution |
|------------|-------------|----------|
| `BTRA_0001` | Amount is below minimum ($1.00) | Set `total` to at least "1.00" |
| `BTRA_0004` | Amount exceeds maximum ($1,500.00) | Set `total` to maximum "1500.00" or split payment |
| `BTRA_0006` | Invalid format or required body missing | Check all required fields are provided |
| `BTRA_0013` | Amount cannot be zero | Set `total` to a positive value |
| `BTRA_0038` | Metadata exceeds 40 characters | Truncate `metadata1` or `metadata2` to 40 chars |
| `BTRA_0040` | Message exceeds 50 characters | Truncate refund message to 50 chars |

**Recovery Strategy:**
```python
try:
    payment = client.create_payment(
        metadata2="Web",
        items=[],
        total="50.00",
        phone_number="7875551234",
        subtotal="50.00",
        tax="0.00",
        metadata1=order_id  # Might be too long
    )
except ValidationError as e:
    if "BTRA_0038" in str(e):
        # Metadata too long, truncate and retry
        payment = client.create_payment(
            metadata2="Web",
            items=[],
            total="50.00",
            phone_number="7875551234",
            subtotal="50.00",
            tax="0.00",
            metadata1=order_id[:40]  # Max 40 characters
        )
    elif "BTRA_0004" in str(e):
        # Amount too high
        print("Payment exceeds $1500 limit, please split")
        raise
    else:
        raise
```

### Transaction Errors

Payment state and lifecycle errors.

| Error Code | Description | Solution |
|------------|-------------|----------|
| `BTRA_0007` | Transaction ID does not exist | Check `ecommerce_id` is correct |
| `BTRA_0031` | Ecommerce ID does not exist | Verify payment was created successfully |
| `BTRA_0032` | Transaction status is not confirmed | Wait for customer to confirm before authorizing |
| `BTRA_0037` | Cannot confirm cancelled or failed transaction | Payment was cancelled, create new one |
| `BTRA_0039` | Transaction timeout has expired | Payment expired, create new one |
| `BTRA_0041` | Phone number already assigned | Check ticket status before cancelling or replacing it |

**Recovery Strategy:**
```python
try:
    result = client.authorize_payment(ecommerce_id)
except TransactionError as e:
    if "BTRA_0032" in str(e):
        # Not confirmed yet, wait for confirmation
        print("Waiting for customer confirmation...")
        client.wait_for_confirmation(ecommerce_id, timeout=60)
        result = client.authorize_payment(ecommerce_id)

    elif "BTRA_0037" in str(e) or "BTRA_0039" in str(e):
        # Cancelled or expired, restart
        print("Payment cancelled/expired, creating new one")
        new_payment = client.create_payment(...)
        return new_payment

    elif "BTRA_0031" in str(e):
        # ID doesn't exist - payment creation failed
        log_error(f"Invalid ecommerce_id: {ecommerce_id}")
        raise

    else:
        raise
```

### Business Errors

Business account configuration issues.

| Error Code | Description | Solution |
|------------|-------------|----------|
| `BTRA_0003` | Customer card cannot be same as business card | Customer must use different payment method |
| `BTRA_0009` | Business is not active | Contact ATH Business support |
| `BTRA_0010` | Business is not active | Contact ATH Business support |

**Recovery Strategy:**
```python
try:
    payment = client.create_payment(...)
except ATHMovilError as e:
    if "BTRA_0003" in str(e):
        # Customer using same card as merchant
        return "Cannot use same card for payment, please use different account"

    elif "BTRA_0009" in str(e) or "BTRA_0010" in str(e):
        # Business account inactive
        notify_admin("ATH Business account is inactive")
        raise

    else:
        raise
```

### Network Errors

The SDK retries connection failures and transient network failures during
`find_payment`. A timeout after sending a payment, authorization, cancellation,
or refund leaves the outcome unknown. Check the transaction with
`find_payment(ecommerce_id)` or reconcile with the merchant account before
submitting another request. The same precaution applies to communication
errors (`BTRA_9998`) and server errors (`BTRA_9999`).

## Logging Errors

### Safe Logging Pattern

Never log sensitive data (tokens, full phone numbers):

```python
from athm import ATHMovilClient, ATHMovilError
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

client = ATHMovilClient(public_token="...")

try:
    payment = client.create_payment(
        metadata1="Order-123",
        metadata2="Web",
        items=[],
        total="50.00",
        phone_number="7875551234",
        subtotal="50.00",
        tax="0.00"
    )
    logger.info(f"Payment created: {payment.data.ecommerce_id}")

except ATHMovilError as e:
    # Log error safely
    logger.error(
        "Payment creation failed",
        extra={
            "error_code": e.error_code,
            "status_code": e.status_code,
            "error_message": str(e),
            # Don't log full response, may contain sensitive data
        }
    )
```

### Structured Logging

```python
import structlog

logger = structlog.get_logger()

try:
    payment = client.create_payment(...)
    logger.info(
        "payment_created",
        ecommerce_id=payment.data.ecommerce_id,
        amount="50.00"
    )
except ATHMovilError as e:
    logger.error(
        "payment_creation_failed",
        error_code=e.error_code,
        error_type=type(e).__name__,
    )
```

## Polling Timeout

```python
from athm import TimeoutError

# Quick checkout: 2 minute timeout
try:
    client.wait_for_confirmation(ecommerce_id, timeout=120)
except TimeoutError:
    # Graceful handling - send reminder and extend timeout
    print("Payment timed out, sending reminder...")
    send_sms_reminder(phone_number)

    # Extended wait (extra 5 minutes)
    try:
        client.wait_for_confirmation(ecommerce_id, timeout=300)
    except TimeoutError:
        # Give up
        print("Extended timeout reached, cancelling payment")
        client.cancel_payment(ecommerce_id)
```

## Refund Errors

```python
from athm import TransactionError

try:
    refund = client.refund_payment(
        reference_number="123456",
        amount="50.00",
        message="Refund for order #123"
    )
except TransactionError as e:
    if "not found" in str(e).lower():
        print("Invalid reference number")
    elif "already refunded" in str(e).lower():
        print("Payment was already refunded")
    else:
        print(f"Refund failed: {e}")
```

## Next Steps

- **[API Reference](api-reference.md)** - Full method documentation
- **[Payment Flow Guide](guide.md)** - Complete payment walkthrough
