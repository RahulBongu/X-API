# SubQ API documentation notes (documented extract)

Retrieved 2026-12-05 via the web fetch tool from official SubQ pages. This is a
documented extract, not the full documentation text.

Sources:
- https://subq.ai/ (homepage: quickstart, pricing)
- https://docs.subq.ai/ (docs index)
- https://docs.subq.ai/endpoints/chat-completions-api/ (Chat Completions reference)
- https://docs.subq.ai/using-the-api/function-calling/ (function calling)

Verified statements:
- Base URL `https://api.subq.ai/v1`; endpoint `POST /v1/chat/completions`; model `subq-savant-1.4`; key env `SUBQ_API_KEY`.
- Authentication: `Authorization: Bearer <key>` (OpenAI-compatible).
- `temperature` is fixed at `1`; any other value returns `400 unsupported_value`. Omit it or send `1`.
- `max_tokens` caps generated tokens including reasoning; docs recommend omitting it or setting it above 16,000 for Savant.
  A response can be billed with `content: null` and `finish_reason: "length"` if reasoning consumes the cap.
- `reasoning_effort`: `low`, `high` (default) or `max`; reasoning cannot be disabled.
- Function tools use `tools` with nested `function` objects on Chat Completions; tool calls arrive as
  `tool_calls[]` on the assistant message (`id`, `function.name`, `function.arguments`), and results are sent as
  `role: "tool"` messages with `tool_call_id`. `tool_choice` supports only `auto` or `none`.
- Structured output via `response_format` is supported.
- Images are accepted on Chat Completions as an `image_url` content part containing a base64 data URI;
  remote image URLs are rejected. Audio and video are unsupported on Chat Completions.
- Usage fields include `prompt_tokens`, `completion_tokens`, `total_tokens`,
  `prompt_tokens_details.cached_tokens` and `completion_tokens_details.reasoning_tokens`.
- Pricing on the homepage: $0.10 input, $0.50 output, $0.01 cached input per 1M tokens.
- Error codes documented include `invalid_api_key` (401), `insufficient_credits` (402),
  `model_not_allowed` (403), `rate_limit_exceeded` (429), and retryable 502/503/504/529 backend errors.

Not verified: whether a specific API key has access to the model, and any live response. No request was made
because `SUBQ_API_KEY` is not set in this environment.
