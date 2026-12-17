# ATH Móvil Unofficial Python Library

![PyPI - Version](https://img.shields.io/pypi/v/athm)
[![Python Versions](https://img.shields.io/pypi/pyversions/athm.svg)](https://pypi.org/project/athm/)
[![codecov](https://codecov.io/gh/django-athm/athm-python/graph/badge.svg?token=97F3WYLT3M)](https://codecov.io/gh/django-athm/athm-python)
[![Read the Docs](https://img.shields.io/readthedocs/athm-python)](https://athm-python.readthedocs.io/en/latest/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://github.com/django-athm/athm-python/actions/workflows/test.yml/badge.svg)](https://github.com/django-athm/athm-python/actions/workflows/test.yml)

A typed Python client for accepting ATH Móvil payments through ATH Business.

> **Note**: This project is independent of ATH Móvil and Evertec.
> See Evertec's [Payment Button API](https://github.com/evertec/ATHM-Payment-Button-API) for the official documentation.

> Developed with AI assistance using Claude Code and Codex.

## Features

- Create, track, authorize, and cancel payments
- Issue full and partial refunds
- Subscribe to webhooks and parse incoming events
- Search transactions and generate reports by date range
- Synchronous HTTPX client with Pydantic validation and type checking with ty
- Automatic retries for connection failures and read-only lookups

## Installation

```bash
python -m pip install athm
```

Or with uv:

```bash
uv add athm
```

## Quick Start

Set `ATHM_PUBLIC_TOKEN` and `ATHM_ECOMMERCE_ID` in your environment.
This example reads an existing ticket without sending a new request to the customer.

```python
import os

from athm import ATHMovilClient

with ATHMovilClient(public_token=os.environ["ATHM_PUBLIC_TOKEN"]) as client:
    payment = client.find_payment(os.environ["ATHM_ECOMMERCE_ID"])
    if payment.data is not None:
        print(payment.data.ecommerce_status)
```

A customer confirmation puts the ticket in `CONFIRM`. Call `authorize_payment()` to
collect the payment. Verify `COMPLETED` and the expected total before fulfilling the order.
Keep the full payment reference for refunds.

## Find an order

Search and reports require both merchant tokens. Run this on your server.

```python
import os

from athm import ATHMovilClient

with ATHMovilClient(
    public_token=os.environ["ATHM_PUBLIC_TOKEN"],
    private_token=os.environ["ATHM_PRIVATE_TOKEN"],
) as client:
    for record in client.search_transactions(metadata1="Order-123"):
        print(record.date, record.total, record.total_refunded_amount)
```

## Documentation

- [Install and validate a payment offline](https://github.com/django-athm/athm-python/blob/main/docs/installation.md)
- [Collect a payment, issue a refund, or receive webhooks](https://github.com/django-athm/athm-python/blob/main/docs/guide.md)
- [Client methods and return types](https://github.com/django-athm/athm-python/blob/main/docs/api-reference.md)
- [Recover from timeouts and API errors](https://github.com/django-athm/athm-python/blob/main/docs/errors.md)
- [Published documentation](https://athm-python.readthedocs.io/en/latest/)

## Development

```bash
uv sync --locked
uv run pytest
uv run ty check athm tests
uv run ruff check --no-fix athm tests
uv run ruff format --check athm tests
uv run mkdocs build --strict
```

The tests mock HTTP requests. They need no merchant credentials.
See [Contributing](https://github.com/django-athm/athm-python/blob/main/CONTRIBUTING.md) and the [MIT license](https://github.com/django-athm/athm-python/blob/main/LICENSE).
