# Exchange-rate MCP server

Expose a deliberately small tool surface:

```text
convert_currency(
  amount: decimal,
  source_currency: ISO-4217 code,
  target_currency: ISO-4217 code
) -> {
  converted_amount,
  rate,
  source_currency,
  target_currency,
  observed_at,
  provider
}
```

Requirements:

- validate inputs before calling the provider;
- use decimal arithmetic;
- return the provider and timestamp;
- set explicit connect/read timeouts;
- distinguish provider, validation, authentication, and transport errors;
- never place credentials in tool output or traces;
- add a deterministic fake provider for tests; and
- require approval for consequential tools, although this MVP is read-only.

