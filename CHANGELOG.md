# Changelog

## Unreleased

- `VaultaClient.get_asset()` returns the asset's `project_id` and
  `classification` (tesserahq/vaulta#209), so a service can check that an asset
  ID it was sent belongs to the right project. Both are `None` when Vaulta
  doesn't return them.
- `ModelaClient.scan_file()` accepts `catalog=`, a `DocumentTypeCatalog` of the
  document types to choose from (tesserahq/modela#162). Requests without one
  are unchanged.
- `NatsEventPublisher` fails fast and says why when NATS rejects the
  connection. NATS's `Authorization Violation` (and other errors a retry
  cannot fix) now abort the connect at once on every faststream version;
  before, nats-py retried for about two minutes and reported
  `NoServersError`, which reads as a network problem. Connecting is bounded
  by the new `NATS_CONNECT_TIMEOUT` (default 10 s), and `publish_sync`
  holds a reference to its background task so it cannot be
  garbage-collected mid-publish.
- Fix concurrent requests sharing a bearer token: API-key validation and
  onboarding no longer set `Authorization` on the shared Identies client
  session (an inactive key was also left on it). `IdentiesClient.introspect()`
  and `userinfo()` accept `bearer_token=` for a single call.
- Run `AuthenticationMiddleware` token verification, API-key introspection,
  and user lookup, and `UserOnboardingMiddleware` Identies and user-service
  calls, in the threadpool so they no longer block the event loop.
- `authorize()` accepts a synchronous `domain_resolver` (run in the
  threadpool) and a `domain_dependency=` FastAPI dependency that shares the
  request session and the route's cached dependencies. The authorization
  cache and Custos call run in the threadpool.
- Add `DatabaseManager(pool_timeout=...)` (default 30 s, SQLAlchemy's default).
- Add the opt-in `async_database_access` architecture rule
  (`tessera_sdk.testing.transaction_guards.EVENT_LOOP_RULE_NAMES`): fails on
  `async def` functions that use a synchronous session, with a shrinking
  baseline and `async_db_allowlist`. Existing baselines are unaffected until a
  service adds the rule's test.

- Add `layout_id` / `layout_alias` to Sendly's `SendBroadcastRequest`, to wrap
  inline `html` in a Sendly layout (frozen for the whole batch at accept time).
- Add `SendlyClient.render()` (`POST /render`) with `RenderRequest` /
  `RenderResponse`, to preview content exactly as an inline send renders it.
- Add `SendlyClient.get_template()` returning `TemplateResponse`.
- Fix the authorization cache reading a different key (`authorized`) than it
  writes (`allowed`): with `AUTHORIZATION_CACHE_ENABLED=true`, every cached
  decision, including allowed ones, was answered with 403.
- Add first-class event and tool-execution include channels to `ModelaClient`
  streaming and non-streaming completions.
- Parse completion extensions using the shared MCP contracts and preserve
  committed events on Modela completion exceptions.
- Keep the legacy nested `extra_body.include` request shape compatible while
  rejecting conflicting include sources.
- Parse completion extensions best-effort: unreadable event and tool-execution
  records are dropped and logged instead of interrupting a stream or failing a
  completion, and execution records ignore fields added by newer Modela versions.
- Make every Modela client exception a subclass of `ModelaError`, so one handler
  can read committed `events` from any failed completion.
- Compare `include` and `extra_body.include` as sets of channel names.

## 0.2.0

- Add shared MCP event, diagnostic, origin-tag, and completion-channel contracts.
- Add bounded parsing for namespaced MCP result metadata with stable error codes.
- Add a stricter MCP event envelope that preserves producer-assigned event IDs
  and timestamps, requires `origin:mcp`, and accepts only object-shaped event data.
- Publish representative metadata fixtures for the Python parser contract.

The MCP contracts are additive. Existing SDK APIs and metadata-free MCP tools are
unchanged.
