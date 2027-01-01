"""Expose which project an asset belongs to, so services can check it."""

from unittest.mock import Mock

import pytest

from tessera_sdk.clients.vaulta import VaultaClient


@pytest.mark.parametrize(
    "fields",
    [
        {"project_id": "project-1", "classification": "private"},
        {"project_id": None, "classification": None},
        {},
    ],
)
def test_get_asset_returns_project_and_classification(fields):
    client = VaultaClient(base_url="https://vaulta.example.com", api_token="test-token")
    response = Mock(status_code=200)
    response.json.return_value = {
        "id": "asset-1",
        "name": "photo.jpg",
        "filename": "photo.jpg",
        "mime_type": "image/jpeg",
        "size": 1024,
        "state": "completed",
        **fields,
    }
    client.session.request = Mock(return_value=response)

    asset = client.get_asset("asset-1")

    assert asset.project_id == fields.get("project_id")
    assert asset.classification == fields.get("classification")
