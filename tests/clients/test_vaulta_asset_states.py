"""Accept Vaulta's lifecycle states without losing failure information."""

from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from tessera_sdk.clients.vaulta import VaultaClient


@pytest.mark.parametrize(
    "state",
    [
        "pending",
        "uploading",
        "processing",
        "completed",
        "processing_failed",
        "failed",
        "cancelled",
    ],
)
def test_get_asset_accepts_current_and_legacy_lifecycle_states(state):
    client = VaultaClient(base_url="https://vaulta.example.com", api_token="test-token")
    response = Mock(status_code=200)
    response.json.return_value = {
        "id": "asset-1",
        "name": "photo.jpg",
        "filename": "photo.jpg",
        "mime_type": "image/jpeg",
        "size": 1024,
        "state": state,
        "state_message": "Processing failed: no result from data extraction",
    }
    client.session.request = Mock(return_value=response)

    asset = client.get_asset("asset-1")

    assert asset.state == state
    assert asset.state_message == response.json.return_value["state_message"]
    assert asset.id == "asset-1"
    client.session.request.assert_called_once()


def test_get_asset_still_rejects_unknown_states():
    client = VaultaClient(base_url="https://vaulta.example.com")
    response = Mock(status_code=200)
    response.json.return_value = {
        "id": "asset-1",
        "name": "photo.jpg",
        "filename": "photo.jpg",
        "mime_type": "image/jpeg",
        "size": 1024,
        "state": "unknown-state",
    }
    client.session.request = Mock(return_value=response)

    with pytest.raises(ValidationError, match="Invalid state"):
        client.get_asset("asset-1")
