# Security boundary

Use synthetic data during evaluation. Report issues privately to the repository owner without personal records, cookies, passwords or recovery codes. No monitored public response channel is configured.

Passwords use Argon2id. Login creates a 32-byte random opaque token stored as a SHA-256 digest and returned via an HttpOnly SameSite Strict cookie. Production requires HTTPS ORIGIN and a PostgreSQL URL, sets Secure and uses the __Host- prefix. Sessions expire after eight hours. Login removes expired rows. Logout and successful recovery invalidate sessions. A random single-use recovery code is displayed at registration and rotated after use. Losing it and the password leaves no self-service recovery. This proves possession of a code only. Email ownership is unverified.

Writes require a custom header. The browser cannot supply it across origins without a successful preflight. CORS is closed and Origin is compared when present. The app uses a same-origin CSP, no framing, no-store and no-referrer. Development Swagger is an exception to CSP. These controls follow the [OWASP session guide](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html). Run with access logging disabled. Application events contain route templates, methods and status only. Keep request bodies and headers out of reverse proxy logs.

Per-process sliding windows allow 12 authentication attempts, 50 other writes and 180 reads per IP per minute. Health checks are exempt. Configure shared edge limits before running multiple workers. Require trusted proxy addresses, host validation, TLS, bounded bodies and connection limits. Enforce restricted database roles, encrypted volumes and backup encryption. The database stores readable private content. There is no end-to-end encryption.

## Social evaluation

Keep SOCIAL_ENABLED=0 publicly. In a private test environment operators with database credentials can run

```sh
python -m app.moderate list
python -m app.moderate dismiss 7
python -m app.moderate suspend 8
```

Use actual report IDs. Listing prints sensitive reasons to the operator terminal. Suspension revokes sessions and hides the account from social views. Reports refer to people, with the reporter supplying context. There is no preserved evidence snapshot, staffed review, appeals, automated filtering or moderator audit log. Deleting accounts can erase reports. Blocking prevents interaction and removes the relationship. It does not retract material already seen. No self-service unblock is available.

Before launch require independent review, verified contact and age processes, session and recovery monitoring, key management, abuse response, deletion and incident drills, and manual accessibility testing. A dependency scan cannot establish application security.
