# Installation

This checkout requires Python 3.11 or later. Install the published package with
`python -m pip install athm` or add it to a project with `uv add athm`.

Version 0.4.1 lacks `search_transactions()` and `transaction_report()`.
To use this checkout, run `uv sync --locked` from the repository root.
Run the examples with `uv run python`.

## Verify the installation offline

The following example validates an order locally. It needs no account or network access.

```python
import athm

item = athm.PaymentItem(name="Coffee", description="One bag", quantity="1", price="5.00")
order = athm.PaymentRequest(
    public_token="offline-example",
    phone_number="7875550100",
    items=[item],
    metadata1="Order-123",
    metadata2="Web",
    total="5.00",
)
print(athm.__version__, order.total)
```

## Configure credentials

Get your merchant tokens in ATH Business settings. Store them in your server's
secret manager or environment. The examples read these variables with `os.environ`.
The SDK does not load a `.env` file.

| Credential | When you need it |
| --- | --- |
| `ATHM_PUBLIC_TOKEN` | Pass it to every client. It identifies your business. |
| `ATHM_PRIVATE_TOKEN` | Add it for refunds, transaction history and webhook subscriptions. |
| Ticket `auth_token` | The client remembers it after payment creation. Another instance needs it for authorization or phone assignment. |

Keep the private token and ticket tokens out of browser code, logs and source control.
Parsing an incoming webhook requires no tokens.

!!! warning "Live requests"
    The client contacts production by default. Creating a ticket can notify a real customer.
    Authorization moves money. Use the [checkout guide](guide.md) only with a consenting payer.
    The repository tests use mocked HTTP responses.
