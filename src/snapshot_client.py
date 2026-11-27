"""Snapshot GraphQL API client (https://hub.snapshot.org/graphql)."""
import os
import time
from typing import Any
import requests

DEFAULT_ENDPOINT = os.environ.get("SNAPSHOT_ENDPOINT", "https://hub.snapshot.org/graphql")


def graphql_query(query: str, variables: dict | None = None, endpoint: str | None = None, timeout: int = 30,
                  api_key: str | None = None, retries: int = 4) -> dict[str, Any]:
    """POST a GraphQL query and return its data payload.

    Retries with back-off on HTTP 429 / 5xx / network errors. An optional API key
    (argument or SNAPSHOT_API_KEY env var) raises Snapshot's rate limit.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("GraphQL query must be a non-empty string.")
    if timeout < 1 or timeout > 120:
        raise ValueError("Timeout must be between 1 and 120 seconds.")
    endpoint = endpoint or DEFAULT_ENDPOINT
    api_key = api_key or os.environ.get("SNAPSHOT_API_KEY")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["x-api-key"] = api_key

    response, last_error = None, None
    for attempt in range(max(1, int(retries))):
        try:
            response = requests.post(endpoint, json={"query": query, "variables": variables or {}},
                                     headers=headers, timeout=timeout)
            if response.status_code == 429 or response.status_code >= 500:
                last_error = f"HTTP {response.status_code}"
                wait = response.headers.get("Retry-After")
                time.sleep(min(float(wait), 30) if wait and wait.replace(".", "").isdigit() else 2 ** attempt)
                response = None
                continue
            response.raise_for_status()
            break
        except requests.RequestException as exc:
            last_error = str(exc)
            response = None
            time.sleep(2 ** attempt)
    if response is None:
        raise RuntimeError(f"Snapshot API request failed after {retries} attempt(s): {last_error}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError("Snapshot API returned a non-JSON response.") from exc
    if payload.get("errors"):
        raise RuntimeError("Snapshot GraphQL error(s): " + "; ".join(str(e.get("message", e)) for e in payload["errors"]))
    if "data" not in payload:
        raise RuntimeError("Snapshot response is missing the 'data' field.")
    return payload["data"]
