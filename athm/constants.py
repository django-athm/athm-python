"""Constants and error codes for ATH Móvil API."""

from enum import StrEnum


class ErrorCode(StrEnum):
    """ATH Móvil API error codes."""

    TOKEN_INVALID_HEADER = "token.invalid.header"
    TOKEN_EXPIRED = "token.expired"
    BTRA_0401 = "BTRA_0401"
    BTRA_0402 = "BTRA_0402"
    BTRA_0403 = "BTRA_0403"
    BTRA_0017 = "BTRA_0017"
    BTRA_0001 = "BTRA_0001"
    BTRA_0003 = "BTRA_0003"
    BTRA_0004 = "BTRA_0004"
    BTRA_0006 = "BTRA_0006"
    BTRA_0007 = "BTRA_0007"
    BTRA_0009 = "BTRA_0009"
    BTRA_0010 = "BTRA_0010"
    BTRA_0013 = "BTRA_0013"
    BTRA_0022 = "BTRA_0022"
    BTRA_0023 = "BTRA_0023"
    BTRA_0024 = "BTRA_0024"
    BTRA_0025 = "BTRA_0025"
    BTRA_0026 = "BTRA_0026"
    BTRA_0030 = "BTRA_0030"
    BTRA_0031 = "BTRA_0031"
    BTRA_0032 = "BTRA_0032"
    BTRA_0037 = "BTRA_0037"
    BTRA_0038 = "BTRA_0038"
    BTRA_0039 = "BTRA_0039"
    BTRA_0040 = "BTRA_0040"
    BTRA_0041 = "BTRA_0041"
    BTRA_0042 = "BTRA_0042"
    BTRA_0043 = "BTRA_0043"
    BTRA_0044 = "BTRA_0044"
    BTRA_0045 = "BTRA_0045"
    BTRA_0046 = "BTRA_0046"
    BTRA_0047 = "BTRA_0047"
    BTRA_0048 = "BTRA_0048"
    BTRA_0049 = "BTRA_0049"
    BTRA_0050 = "BTRA_0050"
    BTRA_0051 = "BTRA_0051"
    BTRA_0052 = "BTRA_0052"
    BTRA_0053 = "BTRA_0053"
    SEARCH_NOT_FOUND = "5010"
    BTRA_9998 = "BTRA_9998"
    BTRA_9999 = "BTRA_9999"


BASE_URL = "https://payments.athmovil.com"
API_VERSION = "v1"

# Merchant services use a separate host from checkout
# Ref: https://github.com/evertec/athmovil-webhooks?tab=readme-ov-file#using-a-web-service
MERCHANT_URL = "https://www.athmovil.com"
WEBHOOK_BASE_URL = MERCHANT_URL
SEARCH_URL = f"{MERCHANT_URL}/api/v4/searchTransaction"
REPORT_URL = f"{MERCHANT_URL}/transactions/v4/transactionReport"
WEBHOOK_SUBSCRIBE_ENDPOINT = "/transactions/webhook/post"

ENDPOINTS = {
    "payment": "/api/business-transaction/ecommerce/payment",
    "find_payment": "/api/business-transaction/ecommerce/business/findPayment",
    "authorization": "/api/business-transaction/ecommerce/authorization",
    "update_phone": "/api/business-transaction/ecommerce/business/updatePhoneNumber",
    "refund": "/api/business-transaction/ecommerce/refund",
    "cancel": "/api/business-transaction/ecommerce/business/cancel",
}

# Business rules from ATH Móvil API
MIN_AMOUNT = 1.00
MAX_AMOUNT = 1500.00
MIN_TIMEOUT = 120
DEFAULT_TIMEOUT = 600
MAX_METADATA_LENGTH = 40
MAX_MESSAGE_LENGTH = 50

# HTTP client configuration
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3

DEFAULT_HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
}

# Error code categories for exception mapping
AUTH_ERROR_CODES = frozenset(
    {
        ErrorCode.TOKEN_INVALID_HEADER.value,
        ErrorCode.TOKEN_EXPIRED.value,
        ErrorCode.BTRA_0401.value,
        ErrorCode.BTRA_0402.value,
        ErrorCode.BTRA_0403.value,
        ErrorCode.BTRA_0017.value,
    }
)

VALIDATION_ERROR_CODES = frozenset(
    {
        ErrorCode.BTRA_0001.value,
        ErrorCode.BTRA_0004.value,
        ErrorCode.BTRA_0006.value,
        ErrorCode.BTRA_0013.value,
        ErrorCode.BTRA_0023.value,
        ErrorCode.BTRA_0024.value,
        ErrorCode.BTRA_0025.value,
        ErrorCode.BTRA_0026.value,
        ErrorCode.BTRA_0038.value,
        ErrorCode.BTRA_0040.value,
        ErrorCode.BTRA_0042.value,
        ErrorCode.BTRA_0047.value,
        ErrorCode.BTRA_0048.value,
        ErrorCode.BTRA_0051.value,
        ErrorCode.BTRA_0052.value,
        ErrorCode.BTRA_0003.value,
        ErrorCode.BTRA_0009.value,
        ErrorCode.BTRA_0010.value,
    }
)

TRANSACTION_ERROR_CODES = frozenset(
    {
        ErrorCode.BTRA_0007.value,
        ErrorCode.BTRA_0022.value,
        ErrorCode.BTRA_0030.value,
        ErrorCode.BTRA_0031.value,
        ErrorCode.BTRA_0032.value,
        ErrorCode.BTRA_0037.value,
        ErrorCode.BTRA_0039.value,
        ErrorCode.BTRA_0041.value,
        ErrorCode.BTRA_0043.value,
        ErrorCode.BTRA_0044.value,
        ErrorCode.BTRA_0045.value,
        ErrorCode.BTRA_0046.value,
        ErrorCode.BTRA_0049.value,
        ErrorCode.BTRA_0050.value,
        ErrorCode.BTRA_0053.value,
        ErrorCode.SEARCH_NOT_FOUND.value,
    }
)
