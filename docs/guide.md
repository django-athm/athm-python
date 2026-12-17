# Payment guide

## Collect a payment

The example below creates a live $5.00 ticket and authorizes it after the customer
confirms in ATH Móvil. Set `ATHM_PHONE_NUMBER` to the customer's ten digits and
configure your [merchant credentials](installation.md#configure-credentials).

```python
import os
from decimal import Decimal

from athm import ATHMovilClient, PaymentItem, TransactionStatus

with ATHMovilClient(public_token=os.environ["ATHM_PUBLIC_TOKEN"]) as client:
    payment = client.create_payment(
        phone_number=os.environ["ATHM_PHONE_NUMBER"],
        total="5.00",
        items=[PaymentItem(name="Coffee", description="One bag", quantity="1", price="5.00")],
        metadata1="Order-123",
        metadata2="Web",
    )
    ticket = payment.data.ecommerce_id
    client.wait_for_confirmation(ticket)
    receipt = client.authorize_payment(ticket).data
    if (
        receipt is None
        or receipt.ecommerce_id != ticket
        or receipt.ecommerce_status != TransactionStatus.COMPLETED
        or receipt.total != Decimal("5.00")
        or not receipt.reference_number
    ):
        raise RuntimeError("Check the ticket before fulfilling the order")
    payment_reference = receipt.reference_number
```

Save the ticket ID with your order as soon as creation succeeds. If another worker
will authorize it, store the ticket's `auth_token` securely and pass it to
`authorize_payment()`. Save the full payment reference after authorization.

| Ticket state | What to do |
| --- | --- |
| `OPEN` | Wait for the customer or cancel the ticket. |
| `CONFIRM` | The customer agreed. Authorize once to collect the payment. |
| `COMPLETED` | Verify the ticket ID, total and reference before fulfilling the order. |
| `CANCEL` | Stop. The ticket expired or someone cancelled it. |

The client polls synchronously. A polling timeout leaves the ticket open if
it has not expired or changed state. [Check its status](errors.md) before trying again.

### Correct a phone number

Evertec rejects a second assignment with `BTRA_0041`, even for the same number.
Call `cancel_payment(ticket)` on the open ticket. Verify `CANCEL` with
`find_payment(ticket)` before creating a replacement.

## Refund a payment

Use the full reference you saved after authorization. The following example
issues a real $1.00 refund. Set `ATHM_PAYMENT_REFERENCE` to that reference.
Check the remaining refundable balance first.

```python
import os

from athm import ATHMovilClient

with ATHMovilClient(
    public_token=os.environ["ATHM_PUBLIC_TOKEN"],
    private_token=os.environ["ATHM_PRIVATE_TOKEN"],
) as client:
    result = client.refund_payment(
        reference_number=os.environ["ATHM_PAYMENT_REFERENCE"],
        amount="1.00",
        message="Returned item",
    )
    print(result.data.refund.status, result.data.refund.refunded_amount)
    print(result.data.original_transaction.total_refunded_amount)
```

The first amount covers this refund. The second includes previous refunds.
After an uncertain response, use the original ticket ID to check
`find_payment(ticket).data.total_refunded_amount` before issuing another refund.
If the lookup returns no data, reconcile the payment in ATH Business.

## Webhooks

Host an HTTPS endpoint with a valid certificate that accepts JSON POST requests.
Calling [subscribe_webhook()](api-reference.md#subscribe_webhook) changes the
business's listener and event settings. Check the current settings first.

Pass the decoded JSON object to `parse_webhook()`. This example runs offline.

```python
from athm import WebhookEventType, WebhookStatus, parse_webhook

event = parse_webhook(
    {
        "transactionType": "ECOMMERCE",
        "status": "CANCEL",
        "date": "2026-01-02 09:01:02",
        "ecommerceId": "example-ticket",
        "total": "5.00",
    }
)
if event.transaction_type == WebhookEventType.ECOMMERCE and event.status == WebhookStatus.CANCELLED:
    print(event.ecommerce_id)
```

Parsing validates the payload's structure. It does not authenticate the sender.
Before fulfilling an order, look up the ticket you stored, check its status and
amount, and make sure you have not already fulfilled it. Ignore simulated events
for fulfillment.
