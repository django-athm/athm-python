# Error handling

## When a payment request times out

A lost response leaves the payment outcome unknown. Check the original order
before sending another request.

| Interrupted operation | What to check |
| --- | --- |
| Create | If you have no ticket ID, search by a unique order ID in `metadata1`. Check ATH Business if the result is inconclusive. |
| Poll | Call `find_payment()`. A local timeout does not cancel the ticket. |
| Authorize | Check the original ticket for `COMPLETED`, the expected total and a payment reference before fulfilling the order. |
| Cancel | Check for `CANCEL` before creating another ticket. |
| Refund | Compare the cumulative refunded amount with the balance before the request. Resolve any uncertainty before sending another refund. |

The client retries connection failures with exponential backoff. It can
also retry transient network failures on ticket lookups, searches and reports.
It does not replay writes after a read timeout. The default limit is three
additional attempts. Set `max_retries=0` to disable retries.

## Catch SDK exceptions

`ATHMovilError` is the base SDK exception. Its `error_code`, `status_code` and
`response_data` can be absent. The server can report an error with HTTP 200.
Log the error code and HTTP status. Raw response bodies, validation values and
exception messages can contain customer data or tokens.

```python
import os

from athm import ATHMovilClient, ATHMovilError, TransactionError

with ATHMovilClient(public_token=os.environ["ATHM_PUBLIC_TOKEN"]) as client:
    try:
        ticket = client.find_payment(os.environ["ATHM_ECOMMERCE_ID"])
    except TransactionError as exc:
        print("Check the ticket ID and business account", exc.error_code)
    except ATHMovilError as exc:
        print(type(exc).__name__, exc.status_code, exc.error_code)
    else:
        if ticket.data is not None:
            print(ticket.data.ecommerce_status)
```

| Exception | Meaning |
| --- | --- |
| `AuthenticationError` | A required token is missing, invalid or expired. Check which token the method needs. |
| `ValidationError` | The client or service rejected the input. Local validation failures can include field details in `errors`. |
| `TransactionError` | The service rejected the transaction or the customer cancelled the ticket. |
| `TimeoutError` | An HTTP request or the local polling loop timed out. Import this class from `athm`. |
| `NetworkError` | A network operation failed or the server returned unusable data. |
| `RateLimitError` | The service limited requests. Reduce the request rate. |
| `InternalServerError` | The service reported a server error. Check the outcome of any write. |

## Field errors

The client converts request validation errors into `athm.ValidationError`.
Each `FieldError` contains `field`, `message` and `value`. Nested fields use
paths such as `items.0.price`. Constructing a Pydantic model directly can
raise `pydantic.ValidationError` instead.

## Common error codes

| Code | Action |
| --- | --- |
| `token.invalid.header`, `token.expired`, `BTRA_0017`, `BTRA_0401` to `BTRA_0403` | Check the token for this operation. Authorization requires the token issued for the ticket. |
| `BTRA_0001`, `BTRA_0004`, `BTRA_0013` | Check that the payment total is between $1.00 and $1,500.00. |
| `BTRA_0003` | Check whether the payer and business are using the same card. |
| `BTRA_0006`, `BTRA_0038`, `BTRA_0040` | Check the request format, 40-character metadata limits and 50-character refund message limit. |
| `BTRA_0009`, `BTRA_0010` | Check that the business is active. |
| `BTRA_0007`, `BTRA_0031`, `BTRA_0043` | Verify that the transaction belongs to this merchant and the identifier is correct. |
| `BTRA_0023` to `BTRA_0026`, `BTRA_0047`, `BTRA_0048` | Check the start and end times, avoid future dates and shorten the reporting window. |
| `BTRA_0030` | Check the original transaction's refund balance. |
| `BTRA_0032` | Wait for customer confirmation before authorization. |
| `BTRA_0037`, `BTRA_0039` | Check for a cancelled, failed or expired ticket. |
| `BTRA_0041` | The ticket already has a phone number. [Correct the number](guide.md#correct-a-phone-number). |
| `BTRA_9998`, `BTRA_9999` | Reconcile any payment or refund after a service failure. |

Search treats `5010` and `BTRA_0053` as no match. Reports treat `BTRA_0022`
and `BTRA_0046` as no records. The SDK returns an empty list for these codes
only with HTTP 200, 400 or 404.

See [Evertec's error messages](https://github.com/evertec/ATHM-Payment-Button-API#error-messages)
for the service's full list.
