# BotMatrix Security Hardening

## Applied controls

- **HTTP headers**: CSP, X-Frame-Options DENY, nosniff, Referrer-Policy no-referrer, HSTS (HTTPS), COOP, Permissions-Policy, no-store on /api and /v2
- **Rate limits**: Forced on in production (Railway); always on for login/OTP/admin/create/reveal/v2
- **API v2 keys**: Query `?api_key=` rejected; use `Authorization: Bearer` or JSON body only
- **Secrets redaction**: Bot tokens, enc blobs, bearer, api_key query stripped from logs
- **SECRET_KEY**: Production logs error if unset (tokens break after redeploy without durable key)
- **Bot isolation**: Each platform botid has separate engine BotData/UserData (no token reuse)
- **Database tab**: Hides API_HASH, API_ID, tokens, webhook signed URLs, platform keys
- **Sessions**: HttpOnly, SameSite=Lax, Secure on HTTPS
- **Webhooks**: HMAC verification with sticky secret
- **Sandbox**: AST deny-list, no dangerous imports, execution timeout

## Operator checklist

1. Set durable `SECRET_KEY` in Railway (never rotate without re-encrypt plan)
2. Keep `BASE_URL=https://...` so Secure cookies + HSTS apply
3. Prefer `RATE_LIMITS=1` explicitly
4. Rotate compromised API keys from Settings
5. After deploy, verify a **new** botid has empty Database until that bot saves data
