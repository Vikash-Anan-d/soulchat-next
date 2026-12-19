# HTTP interface

The base path is /api. Development exposes Swagger at /docs and the generated schema at /openapi.json. Swagger depends on CDN assets. The application itself uses local assets. All writes including login require the X-Soul header with value 1. Supply JSON for request bodies. Use a same-origin browser or a cookie jar. Swagger's default write requests lack this header, so use the client or an HTTP tool for mutations.

| Method and path | Contract |
| --- | --- |
| GET /health, /ready | Process and schema checks. Readiness can return 503 |
| POST /register | email, password, display_name, adult true. Returns recovery once |
| POST /login, /logout | Login accepts email and password. Logout revokes all sessions |
| POST /recover | email, code and replacement password. Returns a new recovery code |
| GET /me, PUT /preferences | Full preference replacement. Include consent, zone, display_name, themes, context, discoverable and all tag arrays to preserve them |
| GET, POST /checkins | day YYYY-MM-DD, mood great/good/okay/low/anxious, energy 1–5, optional note, sleep, activity and comfort |
| PUT, DELETE /checkins/{id} | Replace or remove an owned entry |
| GET, POST /journal, PUT, DELETE /journal/{id} | Journal writes use body |
| GET /timeline, /insights | Chronological observations and aggregate windows |
| GET, PUT /activity-plan | Save idea, title and state planned/done/dismissed |
| GET, POST /chat, DELETE /chat/{id} | Send body and optional thread. Returns mode, reply and thread |
| GET /people, POST /people/{id}/{action} | request, accept, decline or block |
| GET, POST /communities | Create with name, topic and description |
| GET /communities/{id}, POST /communities/{id}/{action} | Member discussion, join or leave |
| POST /posts/{room}, /react/{id} | Post body with optional parent. Toggle a reaction by post ID |
| GET, POST /messages/{id} | Peer ID, body for writes |
| GET /notifications, POST /report/{id} | Recent events and report body about a user |
| GET /export, DELETE /account | Download own records or permanently remove account |

A typical check-in request after login is

```js
await fetch('/api/checkins', {
  method: 'POST',
  headers: {'Content-Type': 'application/json', 'X-Soul': '1'},
  body: JSON.stringify({day: localDay, mood: 'good', energy: 4})
})
```

Set localDay to the today field from /me. Error responses include detail. Handle 401 by signing in, 403 by reviewing permissions, 404 for missing resources, 409 for conflicts, 413 for body size, 422 for invalid values and 429 by pausing for a minute. Request schemas are more detailed than response schemas.
