# ATH Móvil for Python

![PyPI - Version](https://img.shields.io/pypi/v/athm)
[![Python Versions](https://img.shields.io/pypi/pyversions/athm.svg)](https://pypi.org/project/athm/)
[![codecov](https://codecov.io/gh/django-athm/athm-python/graph/badge.svg?token=97F3WYLT3M)](https://codecov.io/gh/django-athm/athm-python)
[![Read the Docs](https://img.shields.io/readthedocs/athm-python)](https://athm-python.readthedocs.io/en/latest/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://github.com/django-athm/athm-python/actions/workflows/test.yml/badge.svg)](https://github.com/django-athm/athm-python/actions/workflows/test.yml)

`athm` is an unofficial Python client for ATH Business. Use it to request and authorize payments, issue refunds, and parse webhook notifications. It uses HTTPX for synchronous requests and Pydantic for validation.

ATH Móvil and Evertec do not maintain or endorse this project.

## Installation

```bash
python -m pip install athm
```

The command installs the [published package](https://pypi.org/project/athm/).
This branch requires Python 3.11 or later and adds transaction search and reports.
Those methods are absent from 0.4.1. To try the branch, run `uv sync --locked`
in a checkout and use `uv run python`.

## Check a payment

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

- [Install and validate a payment offline](docs/installation.md)
- [Collect a payment, issue a refund, or receive webhooks](docs/guide.md)
- [Client methods and return types](docs/api-reference.md)
- [Recover from timeouts and API errors](docs/errors.md)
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
See [Contributing](CONTRIBUTING.md) and the [MIT license](LICENSE).

Development credits include Claude Code and Codex.
