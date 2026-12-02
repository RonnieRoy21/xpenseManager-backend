# xpenseManager-backend

Backend app for handling user expenses, budgets, and transactions.

## Browser frontend CORS

The API allows local Vite origins `http://localhost:5173` and
`http://127.0.0.1:5173` by default. For a deployed frontend, set `CORS_ORIGINS`
in the backend host environment to a comma-separated list of exact frontend
origins (scheme and host, with no path), then redeploy the API. For example:

```text
CORS_ORIGINS=https://your-frontend.example,http://localhost:5173,http://127.0.0.1:5173
```

The allowlist supports the API's bearer `Authorization` header and JSON
requests; it does not enable cookie credentials or wildcard origins.

## Alerts

The authenticated alerts routes use the existing `alert_settings` and
`devices` tables. They load/save preferences and register/remove Android or
iOS provider-issued device tokens without changing the database schema.
`alert_log` is not used by these settings/device routes. Push delivery still
requires a configured provider and delivery worker.
