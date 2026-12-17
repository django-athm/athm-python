# ATH Móvil for Python

`athm` is a synchronous Python client for ATH Business. It runs on your server.
This community project has no affiliation with ATH Móvil or Evertec.

## Choose a task

| Task | Start here |
| --- | --- |
| Check your setup without contacting ATH Móvil | [Installation](installation.md) |
| Request a payment and verify the charge | [Checkout](guide.md#collect-a-payment) |
| Return part or all of a payment | [Refunds](guide.md#refund-a-payment) |
| Find a past payment by order ID or date | [Transaction history](api-reference.md#search_transactions) |
| Receive payment and refund notifications | [Webhooks](guide.md#webhooks) |
| Decide what to do after a timeout | [Error handling](errors.md) |

## Which identifier do I need?

| Value | Use |
| --- | --- |
| `payment.data.ecommerce_id` | Check the ticket, wait for confirmation, authorize it or cancel it. |
| `payment.data.auth_token` | Authorize the ticket if you use a different client instance. Keep it secret. |
| `receipt.reference_number` | Refund the completed payment. Save the full value from authorization. |
| `metadata1`, `metadata2` | Match a ticket to your own order or store. |

## Evertec documentation

- [Payment Button REST API](https://github.com/evertec/ATHM-Payment-Button-API)
- [Transaction search and reports](https://github.com/evertec/athmovil-javascript-api#services)
- [ATH Business webhooks](https://github.com/evertec/athmovil-webhooks)
