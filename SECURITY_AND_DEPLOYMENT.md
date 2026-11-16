# Security and deployment

Protected endpoints require signed bearer sessions. Password verification uses PBKDF2-HMAC-SHA256. The AI-correction callbacks require a configured API key. **Access controls, request limits and end-to-end integration remain incomplete for grading and upload routes. Do not publicly deploy with real teacher/student data until these flows have been reviewed and tested.**

## Run locally
1. Set backend/.env with `DATABASE_URL`, a randomly generated `AUTH_SECRET`
   (at least 32 characters), and `CORS_ORIGINS=http://localhost:3000`.
2. Database accounts created under the old plaintext scheme cannot log in.
   Reset their passwords using the helper below rather than allowing insecure
   plaintext fallback. Retain a secure backup before modifying accounts.
3. Run `cd backend && python -m pip install -r requirements.txt`.
4. Run `python -m unittest discover -s tests -p 'test_security.py'`.
5. Launch `uvicorn main:app --reload` from backend; launch Next.js in the
   project root with `npm ci && npm run dev`.
6. Configure `NEXT_PUBLIC_API_URL` for the backend URL.

Generate a new password hash without changing any schema:

```bash
cd backend
python -c "from security import hash_password; import getpass; print(hash_password(getpass.getpass()))"
```

Use the generated hash to update `utilisateur.password_hash` for each
existing account through your authorized database administration interface.

## Known limitations
- Protected API routes require a signed token; only login, basic health/documentation routes and API-key-protected AI callbacks are unauthenticated by bearer token.
- QCM creation, publication and draft changes use the authenticated teacher identity. Further ownership checks are still needed on grading, PDF and scan routes before exposure to real student data.
- The browser keeps a token in sessionStorage. An HttpOnly secure-cookie design
  with CSRF protection is preferable for a production application.
- Login has no brute-force rate limiter; use infrastructure controls until
  server-side account lockouts/rate limiting are implemented.
- Token revocation happens at expiration; changed roles/deactivated users are
  checked whenever `_resolve_viewer` is called.
- AI model weights and PostgreSQL database must be configured separately.
