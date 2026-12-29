from datetime import datetime, timezone
from uuid import UUID, uuid4
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from tessera_sdk.clients._base.exceptions import (
    TesseraAuthenticationError,
    TesseraValidationError,
)
from tessera_sdk.constants import HTTPMethods
from tessera_sdk.clients.custos import CustosClient
from tessera_sdk.clients.identies import IdentiesClient
from tessera_sdk.clients.modela import DocumentTypeCatalog, ModelaClient
from tessera_sdk.clients.modela.schemas import CompletionMessage
from tessera_sdk.clients.quore import QuoreClient
from tessera_sdk.clients.sendly import SendlyClient
from tessera_sdk.clients.sendly.schemas import (
    CreateEmailRequest,
    RenderRequest,
    SendBroadcastRequest,
    BroadcastRecipient,
)
from tessera_sdk.clients.vaulta import VaultaClient


class DummyResponse:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


def test_identies_userinfo_returns_user():
    user_id = uuid4()
    payload = {
        "id": str(user_id),
        "email": "user@example.com",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    client = IdentiesClient(base_url="https://identies.example.com")

    with patch.object(
        IdentiesClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.userinfo()

    mock_request.assert_called_once_with(HTTPMethods.GET, "/userinfo")
    assert result.id == user_id
    assert result.email == "user@example.com"


def test_identies_introspect_uses_post():
    payload = {
        "active": True,
        "user_id": str(uuid4()),
        "expires_at": datetime.now(timezone.utc).isoformat(),
    }
    client = IdentiesClient(base_url="https://identies.example.com")

    with patch.object(
        IdentiesClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.introspect()

    mock_request.assert_called_once_with(HTTPMethods.POST, "/api-keys/introspect")
    assert result.active is True


def test_identies_get_token_posts_oauth_token():
    payload = {
        "access_token": "jwt-here",
        "token_type": "Bearer",
        "expires_in": 900,
    }
    client = IdentiesClient(base_url="https://identies.example.com")

    with patch.object(
        IdentiesClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.get_token(
            client_id="cid",
            client_secret="secret",
            audience="https://api.example.com",
        )

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/oauth/token",
        data={
            "grant_type": "client_credentials",
            "client_id": "cid",
            "client_secret": "secret",
            "audience": "https://api.example.com",
        },
    )
    assert result.access_token == "jwt-here"
    assert result.token_type == "Bearer"
    assert result.expires_in == 900


def test_identies_get_me_returns_current_user():
    user_id = uuid4()
    payload = {
        "id": str(user_id),
        "email": "me@example.com",
        "first_name": "Grace",
        "last_name": "Hopper",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    client = IdentiesClient(base_url="https://identies.example.com")

    with patch.object(
        IdentiesClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.get_me()

    mock_request.assert_called_once_with(HTTPMethods.GET, "/me")
    assert result.id == user_id
    assert result.email == "me@example.com"


def test_identies_maps_auth_errors():
    client = IdentiesClient(base_url="https://identies.example.com")

    with patch.object(
        IdentiesClient,
        "_make_request",
        side_effect=TesseraAuthenticationError("nope"),
    ):
        with pytest.raises(TesseraAuthenticationError):
            client.userinfo()


def test_quore_summarize_builds_request():
    payload = {
        "summary": "Short summary",
        "prompt_id": "prompt-1",
        "labels": {"source": "doc"},
        "tokens_used": 12,
        "query": "what happened",
    }
    client = QuoreClient(base_url="https://quore.example.com")

    with patch.object(
        QuoreClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.summarize(
            project_id="project-1",
            prompt_id="prompt-1",
            text="Long text",
            query="what happened",
            labels={"source": "doc"},
        )

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/projects/project-1/summarize",
        data={
            "prompt_id": "prompt-1",
            "text": "Long text",
            "labels": {"source": "doc"},
            "query": "what happened",
        },
    )
    assert result.summary == "Short summary"


def test_quore_maps_validation_errors():
    client = QuoreClient(base_url="https://quore.example.com")

    with patch.object(
        QuoreClient,
        "_make_request",
        side_effect=TesseraValidationError("invalid"),
    ):
        with pytest.raises(TesseraValidationError):
            client.summarize(
                project_id="project-1",
                prompt_id="prompt-1",
                text="Long text",
                query="what happened",
            )


def test_sendly_create_email_uses_payload():
    request = CreateEmailRequest(
        project_id="7ffd064b-27c0-4a87-8065-46af46852db8",
        from_email="noreply@example.com",
        reply_to="support@example.com",
        subject="Welcome!",
        html="<p>Hello ${name}!</p>",
        to=["user@example.com"],
        template_variables={"name": "Ada"},
    )
    payload = {
        "from_email": "noreply@example.com",
        "reply_to": "support@example.com",
        "to_email": "user@example.com",
        "subject": "Welcome!",
        "body": "<p>Hello Ada!</p>",
        "status": "sent",
        "provider": "provider-1",
        "provider_message_id": "message-1",
        "project_id": "7ffd064b-27c0-4a87-8065-46af46852db8",
        "id": "email-1",
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.create_email(request)

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/emails",
        data=request.model_dump(mode="json"),
    )
    assert result.status == "sent"
    assert result.reply_to == "support@example.com"


def test_sendly_send_broadcast_uses_payload():
    request = SendBroadcastRequest(
        project_id="7ffd064b-27c0-4a87-8065-46af46852db8",
        from_email="news@example.com",
        reply_to="replies@example.com",
        subject="Hello ${first_name}",
        html="<p>Hi ${first_name}</p>",
        recipients=[
            BroadcastRecipient(email="a@example.com", first_name="Alice"),
            BroadcastRecipient(email="b@example.com", first_name="Bob"),
        ],
    )
    payload = {
        "batch_id": "b3f1c1d2-27c0-4a87-8065-46af46852db8",
        "queued_count": 2,
        "suppressed_count": 0,
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.send_broadcast(request)

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/broadcasts/send",
        data=request.model_dump(mode="json"),
    )
    assert result.batch_id == "b3f1c1d2-27c0-4a87-8065-46af46852db8"
    assert result.queued_count == 2
    assert result.suppressed_count == 0


def test_sendly_send_broadcast_requires_at_least_one_recipient():
    with pytest.raises(ValueError):
        SendBroadcastRequest(
            project_id="7ffd064b-27c0-4a87-8065-46af46852db8",
            subject="Hello",
            html="<p>Hi</p>",
            recipients=[],
        )


def test_sendly_send_broadcast_includes_client_reference_id():
    request = SendBroadcastRequest(
        project_id="7ffd064b-27c0-4a87-8065-46af46852db8",
        subject="Hello ${first_name}",
        html="<p>Hi ${first_name}</p>",
        recipients=[
            BroadcastRecipient(
                email="a@example.com",
                first_name="Alice",
                client_reference_id="9c3e0f2a-27c0-4a87-8065-46af46852db8",
            ),
        ],
    )
    payload = {
        "batch_id": "b3f1c1d2-27c0-4a87-8065-46af46852db8",
        "queued_count": 1,
        "suppressed_count": 0,
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        client.send_broadcast(request)

    sent_payload = mock_request.call_args.kwargs["data"]
    assert (
        sent_payload["recipients"][0]["client_reference_id"]
        == "9c3e0f2a-27c0-4a87-8065-46af46852db8"
    )


def test_sendly_send_broadcast_sends_layout_reference():
    request = SendBroadcastRequest(
        project_id="7ffd064b-27c0-4a87-8065-46af46852db8",
        from_email="news@example.com",
        subject="Hello ${first_name}",
        html="<p>Hi ${first_name}</p>",
        layout_id="3f1c0d2a-27c0-4a87-8065-46af46852db8",
        recipients=[BroadcastRecipient(email="a@example.com")],
    )
    payload = {
        "batch_id": "b3f1c1d2-27c0-4a87-8065-46af46852db8",
        "queued_count": 1,
        "suppressed_count": 0,
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        client.send_broadcast(request)

    sent_payload = mock_request.call_args.kwargs["data"]
    assert sent_payload["layout_id"] == "3f1c0d2a-27c0-4a87-8065-46af46852db8"
    assert sent_payload["layout_alias"] is None
    assert sent_payload["template_id"] is None


def test_sendly_render_posts_content_and_returns_rendered():
    request = RenderRequest(
        html="<p>Hi ${first_name}</p>",
        subject="Hello ${first_name}",
        layout_alias="brand",
        template_variables={"first_name": "Alice"},
    )
    payload = {
        "html": "<main><p>Hi Alice</p></main>",
        "subject": "Hello Alice",
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.render(request)

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/render",
        data=request.model_dump(mode="json"),
    )
    assert result.html == "<main><p>Hi Alice</p></main>"
    assert result.subject == "Hello Alice"


def test_sendly_get_template_returns_template():
    payload = {
        "id": "4a1c0d2a-27c0-4a87-8065-46af46852db8",
        "alias": "welcome",
        "name": "Welcome",
        "subject": "Hi ${first_name}",
        "html": "<p>Hello</p>",
        "from_email": "news@example.com",
        "reply_to": None,
        "layout_id": "3f1c0d2a-27c0-4a87-8065-46af46852db8",
        "tags": ["broadcast"],
        "created_at": "2026-10-01T00:00:00",
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.get_template("4a1c0d2a-27c0-4a87-8065-46af46852db8")

    mock_request.assert_called_once_with(
        HTTPMethods.GET, "/templates/4a1c0d2a-27c0-4a87-8065-46af46852db8"
    )
    assert result.subject == "Hi ${first_name}"
    assert str(result.layout_id) == "3f1c0d2a-27c0-4a87-8065-46af46852db8"
    assert result.tags == ["broadcast"]


def test_sendly_get_broadcast_returns_status():
    payload = {
        "batch_id": "b3f1c1d2-27c0-4a87-8065-46af46852db8",
        "queued_count": 2,
        "suppressed_count": 0,
        "prepared_count": 2,
        "finished": True,
        "delivered_count": 2,
        "bounced_count": 0,
        "complained_count": 0,
        "opened_count": 1,
        "clicked_count": 1,
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.get_broadcast("b3f1c1d2-27c0-4a87-8065-46af46852db8")

    mock_request.assert_called_once_with(
        HTTPMethods.GET,
        "/broadcasts/b3f1c1d2-27c0-4a87-8065-46af46852db8",
        params=None,
    )
    assert result.finished is True
    assert result.prepared_count == 2
    assert result.delivered_count == 2
    assert result.bounced_count == 0
    assert result.complained_count == 0
    assert result.opened_count == 1
    assert result.clicked_count == 1


def test_sendly_get_broadcast_passes_project_id_as_query_param():
    payload = {
        "batch_id": "b3f1c1d2-27c0-4a87-8065-46af46852db8",
        "queued_count": 2,
        "suppressed_count": 0,
        "prepared_count": 0,
        "finished": False,
        "delivered_count": 0,
        "bounced_count": 0,
        "complained_count": 0,
        "opened_count": 0,
        "clicked_count": 0,
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        client.get_broadcast(
            "b3f1c1d2-27c0-4a87-8065-46af46852db8", project_id="proj-42"
        )

    mock_request.assert_called_once_with(
        HTTPMethods.GET,
        "/broadcasts/b3f1c1d2-27c0-4a87-8065-46af46852db8",
        params={"project_id": "proj-42"},
    )


def test_sendly_get_broadcast_maps_not_found_errors():
    from tessera_sdk.clients._base.exceptions import TesseraNotFoundError

    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient,
        "_make_request",
        side_effect=TesseraNotFoundError("not found"),
    ):
        with pytest.raises(TesseraNotFoundError):
            client.get_broadcast("does-not-exist")


def test_sendly_list_emails_defaults_to_page_one():
    payload = {
        "items": [{"id": "email-1", "status": "opened"}],
        "page": 1,
        "size": 50,
        "total": 1,
        "pages": 1,
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.list_emails()

    mock_request.assert_called_once_with(
        HTTPMethods.GET,
        "/emails",
        params={"page": 1, "size": 50},
    )
    assert result == payload


def test_sendly_list_emails_filters_by_batch_id_and_status():
    payload = {"items": [], "page": 1, "size": 50, "total": 0, "pages": 0}
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        client.list_emails(
            batch_id="b3f1c1d2-27c0-4a87-8065-46af46852db8", status="opened"
        )

    mock_request.assert_called_once_with(
        HTTPMethods.GET,
        "/emails",
        params={
            "batch_id": "b3f1c1d2-27c0-4a87-8065-46af46852db8",
            "status": "opened",
            "page": 1,
            "size": 50,
        },
    )


def test_sendly_list_emails_passes_all_filters_and_pagination():
    payload = {"items": [], "page": 2, "size": 10, "total": 0, "pages": 0}
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        client.list_emails(
            project_id="proj-42",
            batch_id="batch-1",
            tag="campaign-x",
            status="delivered",
            page=2,
            size=10,
        )

    mock_request.assert_called_once_with(
        HTTPMethods.GET,
        "/emails",
        params={
            "project_id": "proj-42",
            "batch_id": "batch-1",
            "tag": "campaign-x",
            "status": "delivered",
            "page": 2,
            "size": 10,
        },
    )


def test_sendly_list_emails_maps_auth_errors():
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient,
        "_make_request",
        side_effect=TesseraAuthenticationError("nope"),
    ):
        with pytest.raises(TesseraAuthenticationError):
            client.list_emails()


def test_sendly_list_broadcast_recipients_defaults_to_page_one():
    payload = {
        "items": [
            {
                "id": "b6a1c1d2-27c0-4a87-8065-46af46852db8",
                "client_reference_id": "9c3e0f2a-27c0-4a87-8065-46af46852db8",
                "email": "a@example.com",
                "suppressed": False,
                "prepared": True,
                "email_id": "e0f2c1d2-27c0-4a87-8065-46af46852db8",
                "email_status": "delivered",
                "opened_at": None,
                "clicked_at": None,
            }
        ],
        "page": 1,
        "size": 50,
        "total": 1,
        "pages": 1,
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.list_broadcast_recipients(
            "b3f1c1d2-27c0-4a87-8065-46af46852db8"
        )

    mock_request.assert_called_once_with(
        HTTPMethods.GET,
        "/broadcasts/b3f1c1d2-27c0-4a87-8065-46af46852db8/recipients",
        params={"page": 1, "size": 50},
    )
    assert result.total == 1
    assert result.items[0].email == "a@example.com"
    assert result.items[0].client_reference_id == UUID(
        "9c3e0f2a-27c0-4a87-8065-46af46852db8"
    )
    assert result.items[0].email_status == "delivered"
    assert result.items[0].opened_at is None
    assert result.items[0].clicked_at is None


def test_sendly_list_broadcast_recipients_passes_project_id_and_pagination():
    payload = {"items": [], "page": 2, "size": 10, "total": 0, "pages": 0}
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        client.list_broadcast_recipients(
            "b3f1c1d2-27c0-4a87-8065-46af46852db8",
            project_id="proj-42",
            page=2,
            size=10,
        )

    mock_request.assert_called_once_with(
        HTTPMethods.GET,
        "/broadcasts/b3f1c1d2-27c0-4a87-8065-46af46852db8/recipients",
        params={"page": 2, "size": 10, "project_id": "proj-42"},
    )


def test_sendly_list_broadcast_recipients_shows_suppressed_recipient_as_null_email():
    payload = {
        "items": [
            {
                "id": "b6a1c1d2-27c0-4a87-8065-46af46852db8",
                "client_reference_id": None,
                "email": "suppressed@example.com",
                "suppressed": True,
                "prepared": False,
                "email_id": None,
                "email_status": None,
                "opened_at": None,
                "clicked_at": None,
            }
        ],
        "page": 1,
        "size": 50,
        "total": 1,
        "pages": 1,
    }
    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient, "_make_request", return_value=DummyResponse(payload)
    ):
        result = client.list_broadcast_recipients(
            "b3f1c1d2-27c0-4a87-8065-46af46852db8"
        )

    item = result.items[0]
    assert item.suppressed is True
    assert item.email_id is None
    assert item.email_status is None


def test_sendly_list_broadcast_recipients_maps_not_found_errors():
    from tessera_sdk.clients._base.exceptions import TesseraNotFoundError

    client = SendlyClient(base_url="https://sendly.example.com")

    with patch.object(
        SendlyClient,
        "_make_request",
        side_effect=TesseraNotFoundError("not found"),
    ):
        with pytest.raises(TesseraNotFoundError):
            client.list_broadcast_recipients("does-not-exist")


def test_vaulta_get_asset_returns_response():
    payload = {
        "id": "asset-1",
        "name": "Report",
        "filename": "report.pdf",
        "mime_type": "application/pdf",
        "size": 1024,
        "labels": {"type": "report"},
        "state": "completed",
    }
    client = VaultaClient(base_url="https://vaulta.example.com")

    with patch.object(
        VaultaClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.get_asset("asset-1")

    mock_request.assert_called_once_with(HTTPMethods.GET, "/assets/asset-1")
    assert result.id == "asset-1"


def test_custos_authorize_posts_request():
    payload = {
        "allowed": True,
        "user_id": "user-1",
        "action": "read",
        "resource": "account",
        "domain": "account:1",
    }
    client = CustosClient(base_url="https://custos.example.com")

    with patch.object(
        CustosClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.authorize(
            user_id="user-1",
            action="read",
            resource="account",
            domain="account:1",
        )

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/authorization/authorize",
        data={
            "user_id": "user-1",
            "action": "read",
            "resource": "account",
            "domain": "account:1",
        },
    )
    assert result.allowed is True


def test_custos_create_membership_posts_request():
    payload = {
        "membership_id": "membership-1",
        "role_id": "role-1",
        "user_id": "user-1",
        "domain": "account:1",
        "domain_metadata": {"tier": "gold"},
    }
    client = CustosClient(base_url="https://custos.example.com")

    with patch.object(
        CustosClient, "_make_request", return_value=DummyResponse(payload)
    ) as mock_request:
        result = client.create_membership(
            role_identifier="role-1",
            user_id="user-1",
            domain="account:1",
            domain_metadata={"tier": "gold"},
        )

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/roles/role-1/memberships",
        data={
            "user_id": "user-1",
            "domain": "account:1",
            "domain_metadata": {"tier": "gold"},
        },
    )
    assert result.membership_id == "membership-1"


def test_custos_delete_membership_uses_delete():
    client = CustosClient(base_url="https://custos.example.com")

    with patch.object(
        CustosClient, "_make_request", return_value=DummyResponse({})
    ) as mock_request:
        client.delete_membership(
            role_identifier="role-1",
            user_id="user-1",
            domain="account:1",
        )

    mock_request.assert_called_once_with(
        HTTPMethods.DELETE,
        "/roles/role-1/memberships",
        data={
            "user_id": "user-1",
            "domain": "account:1",
        },
    )


def test_custos_maps_validation_errors():
    client = CustosClient(base_url="https://custos.example.com")

    with patch.object(
        CustosClient,
        "_make_request",
        side_effect=TesseraValidationError("invalid"),
    ):
        with pytest.raises(TesseraValidationError):
            client.authorize(
                user_id="user-1",
                action="read",
                resource="account",
                domain="account:1",
            )


# --- ModelaClient ---

FAKE_COMPLETION_RESPONSE = {
    "id": "chatcmpl-abc123",
    "object": "chat.completion",
    "created": 1234567890,
    "model": "openai-gpt-4o",
    "choices": [
        {
            "index": 0,
            "message": {"role": "assistant", "content": "Hello!"},
            "finish_reason": "stop",
        }
    ],
    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
}


def test_modela_complete_posts_to_correct_endpoint():
    client = ModelaClient(base_url="https://modela.example.com")
    messages = [CompletionMessage(role="user", content="Hello")]

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_COMPLETION_RESPONSE),
    ) as mock_request:
        result = client.complete(messages=messages, model="openai-gpt-4o")

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/chat/completions",
        data={
            "messages": [{"role": "user", "content": "Hello"}],
            "model": "openai-gpt-4o",
        },
        params={"project_id": "*"},
    )
    assert result.id == "chatcmpl-abc123"
    assert result.model == "openai-gpt-4o"
    assert result.choices[0].message.content == "Hello!"
    assert result.usage.total_tokens == 15


def test_modela_complete_omits_model_when_not_provided():
    client = ModelaClient(base_url="https://modela.example.com")
    messages = [CompletionMessage(role="user", content="Hi")]

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_COMPLETION_RESPONSE),
    ) as mock_request:
        client.complete(messages=messages)

    call_data = mock_request.call_args.kwargs["data"]
    assert "model" not in call_data


def test_modela_complete_passes_project_id_as_query_param():
    client = ModelaClient(base_url="https://modela.example.com")
    messages = [CompletionMessage(role="user", content="Hi")]

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_COMPLETION_RESPONSE),
    ) as mock_request:
        client.complete(messages=messages, project_id="proj-42")

    assert mock_request.call_args.kwargs["params"] == {"project_id": "proj-42"}


def test_modela_complete_raises_on_auth_error():
    client = ModelaClient(base_url="https://modela.example.com")
    messages = [CompletionMessage(role="user", content="Hi")]

    with patch.object(
        ModelaClient,
        "_make_request",
        side_effect=TesseraAuthenticationError("unauthorized"),
    ):
        with pytest.raises(TesseraAuthenticationError):
            client.complete(messages=messages)


FAKE_SCAN_RESPONSE = {
    "data": {
        "full_name": "Jane Doe",
        "document_number": "X1234567",
        "date_of_birth": "1990-01-15",
    },
    "model": "default-scan",
    "request_id": "req-abc123",
}


def test_modela_scan_file_posts_to_correct_endpoint():
    client = ModelaClient(base_url="https://modela.example.com")

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_SCAN_RESPONSE),
    ) as mock_request:
        result = client.scan_file(
            file_url="https://example.com/passport.pdf",
            model="default-scan",
        )

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/scan/file",
        data={
            "file_url": "https://example.com/passport.pdf",
            "model": "default-scan",
        },
        params={"project_id": "*"},
    )
    assert result.data["full_name"] == "Jane Doe"
    assert result.model == "default-scan"
    assert result.request_id == "req-abc123"


def test_modela_scan_file_omits_optional_fields_when_not_provided():
    client = ModelaClient(base_url="https://modela.example.com")

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_SCAN_RESPONSE),
    ) as mock_request:
        client.scan_file(file_url="https://example.com/passport.pdf")

    call_data = mock_request.call_args.kwargs["data"]
    assert call_data == {"file_url": "https://example.com/passport.pdf"}
    assert "mime_type" not in call_data
    assert "model" not in call_data


def test_modela_scan_file_passes_project_id_as_query_param():
    client = ModelaClient(base_url="https://modela.example.com")

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_SCAN_RESPONSE),
    ) as mock_request:
        client.scan_file(
            file_url="https://example.com/id.jpg",
            mime_type="image/jpeg",
            project_id="proj-42",
        )

    assert mock_request.call_args.kwargs["params"] == {"project_id": "proj-42"}
    assert mock_request.call_args.kwargs["data"]["mime_type"] == "image/jpeg"


def test_modela_scan_file_sends_the_catalog():
    client = ModelaClient(base_url="https://modela.example.com")
    catalog = {
        "country": "ES",
        "types": [
            {
                "key": "es.vehicle.itv_card",
                "label": "Tarjeta ITV",
                "fields": ["license_plate"],
            }
        ],
    }

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_SCAN_RESPONSE),
    ) as mock_request:
        client.scan_file(
            file_url="https://example.com/itv.pdf",
            catalog=DocumentTypeCatalog.model_validate(catalog),
        )

    assert mock_request.call_args.kwargs["data"] == {
        "file_url": "https://example.com/itv.pdf",
        "catalog": catalog,
    }


@pytest.mark.parametrize(
    "catalog",
    [
        {"country": "Spain"},
        {"country": "ES", "types": [{"key": "ITV card", "label": "ITV"}]},
        {"country": "ES", "types": [{"key": "itv", "label": " "}]},
        {"country": "ES", "types": [{"key": "itv", "label": "ITV", "fields": ["a b"]}]},
        {"country": "ES", "types": [{"key": "itv", "label": "ITV"}] * 2},
    ],
)
def test_modela_document_type_catalog_refuses_what_modela_refuses(catalog):
    with pytest.raises(ValidationError):
        DocumentTypeCatalog.model_validate(catalog)


FAKE_SUMMARIZE_RESPONSE = {
    "summary": "This is a summary.",
    "model": "default-summary",
    "request_id": "req-xyz789",
}


def test_modela_summarize_text_posts_to_correct_endpoint():
    client = ModelaClient(base_url="https://modela.example.com")

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_SUMMARIZE_RESPONSE),
    ) as mock_request:
        result = client.summarize_text(
            content="A long document about something interesting.",
            model="default-summary",
        )

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/summarize/text",
        data={
            "content": "A long document about something interesting.",
            "model": "default-summary",
        },
        params={"project_id": "*"},
    )
    assert result.summary == "This is a summary."
    assert result.model == "default-summary"
    assert result.request_id == "req-xyz789"


def test_modela_summarize_text_omits_model_when_not_provided():
    client = ModelaClient(base_url="https://modela.example.com")

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_SUMMARIZE_RESPONSE),
    ) as mock_request:
        client.summarize_text(content="Some text.")

    call_data = mock_request.call_args.kwargs["data"]
    assert call_data == {"content": "Some text."}
    assert "model" not in call_data


def test_modela_summarize_file_posts_to_correct_endpoint():
    client = ModelaClient(base_url="https://modela.example.com")

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_SUMMARIZE_RESPONSE),
    ) as mock_request:
        result = client.summarize_file(
            file_url="https://example.com/doc.pdf",
            model="default-summary",
        )

    mock_request.assert_called_once_with(
        HTTPMethods.POST,
        "/summarize/file",
        data={
            "file_url": "https://example.com/doc.pdf",
            "model": "default-summary",
        },
        params={"project_id": "*"},
    )
    assert result.summary == "This is a summary."
    assert result.model == "default-summary"


def test_modela_summarize_file_omits_optional_fields_when_not_provided():
    client = ModelaClient(base_url="https://modela.example.com")

    with patch.object(
        ModelaClient,
        "_make_request",
        return_value=DummyResponse(FAKE_SUMMARIZE_RESPONSE),
    ) as mock_request:
        client.summarize_file(file_url="https://example.com/doc.pdf")

    call_data = mock_request.call_args.kwargs["data"]
    assert call_data == {"file_url": "https://example.com/doc.pdf"}
    assert "mime_type" not in call_data
    assert "model" not in call_data
