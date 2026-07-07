from collections.abc import Mapping

SECRET_KEY_PARTS = (
    "secret",
    "token",
    "email",
    "storage_key",
    "storagekey",
    "signed_url",
    "signedurl",
    "provider_url",
    "providerurl",
    "provider_payload",
    "providerpayload",
    "credential",
    "password",
)


def sanitize_mapping(value: Mapping | None) -> dict:
    if not value:
        return {}
    clean: dict = {}
    for key, item in value.items():
        normalized = str(key).lower().replace("-", "_")
        if any(part in normalized for part in SECRET_KEY_PARTS):
            clean[str(key)] = "[redacted]"
        elif isinstance(item, Mapping):
            clean[str(key)] = sanitize_mapping(item)
        elif isinstance(item, list):
            clean[str(key)] = [sanitize_mapping(v) if isinstance(v, Mapping) else v for v in item]
        else:
            clean[str(key)] = item
    return clean

