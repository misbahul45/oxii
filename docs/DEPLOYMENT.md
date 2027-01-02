# Deploy OXII to Vercel

Use one Vercel project named `oxii`. Select the Services framework preset and leave Root Directory at the repository root. Vercel builds Next.js and FastAPI separately and releases both in the same deployment. [Vercel Services](https://vercel.com/docs/services)

| Public path | Service |
| --- | --- |
| `/` and other page paths | Next.js |
| `/bff/*` | Next.js route handlers for browser sessions and jobs |
| `/api` and `/api/health` | FastAPI liveness |
| `/api/ready` | FastAPI readiness |
| `/api/v1/*` and `/api/openapi.json` | FastAPI public contract |
| `/api/internal/jobs/execute` and `/api/internal/jobs/recover-dispatch` | FastAPI receivers that verify QStash signatures |

Vercel injects `OXII_API_INTERNAL_URL` into the Next.js service. The Web server uses that binding for backend requests. Set `API_URL` for separate local services outside Vercel. Keep session and tenant responses uncached.

## Rehearse locally

Run `vercel dev --local` from the root with local development dependencies and credentials. Set `WEB_BASE_URL` to the local Vercel listener origin and `API_BASE_URL` to that origin followed by `/api`. The Docker rehearsal served both services on a single origin and exercised login, job listing, a signed local callback, and job events. Both callback routes rejected requests without signatures, and the OpenAPI contract matched the existing snapshot.

## Release checks for AI and subscriptions

Use a verified `USER` session to test business routes. Legacy workspace settings remain local. Check both `/api/health` and `/api/ready` after deployment. Confirm that an unauthenticated request to `/api/v1/knowledge/documents` requires authentication. The public health endpoint alone does not check database or Redis access.

Price decisions issued without a payload digest cannot authorize price changes. Review the proposal again and issue a fresh decision. A failed `verify_price` step may follow a successful write. Use the existing execution ID for verification and never resubmit the change as a new proposal to retry verification.

Set server-side `APP_ENV` to match `VERCEL_ENV` separately in Preview and Production. Set `LLM_PROVIDER=openai`, a live `LLM_MODEL`, and a server-only `OPENAI_API_KEY`. For Flaz set `OPENAI_API_BASE_URL=https://ai.flaz.id/v1` and verify model availability in each environment. Never expose credentials through public frontend variables.

Use isolated preview databases, queues and credentials. Verify Alembic revision `c4f9a2d81e73` or a successor and the approved plan catalog before trial activation. The sample catalog loader only supports local development and test databases. Verify readiness, login, trial activation, usage reservation and reconciliation, and an authorized Copilot response in preview before promoting.

## Configure and verify a preview

1. Create or select `oxii`, then run `vercel link --project oxii` from the repository root.
2. Configure Preview variables with a separate database and QStash credentials. Use the server environment names in `apps/api/.env.example` and `apps/web/.env.example`. Keep secrets in Vercel and set `APP_ENV=preview`. Enable the Vercel system environment variables.
3. Set `WEB_BASE_URL` to the public origin users open. Next.js checks that origin on login and other writes. Set `API_BASE_URL` to the same origin followed by `/api`. Use a stable preview alias if the deployment URL is unknown before the build. QStash must be able to reach the callback URL. If the preview is protected, arrange access for the signed receiver without opening the rest of the preview.
4. Run `bun run deploy` after approval. Verify the page at `/`, the public schema at `/api/openapi.json`, and both health endpoints. Exercise login, job submission, callback delivery, and job completion on the preview. Check that an unsigned callback is rejected.

## Promote to production

Configure Production variables separately with `APP_ENV=production` and the production origin in `WEB_BASE_URL` and `API_BASE_URL`. Use the same session secret where Web and API must agree on signing. Run migrations separately under the database release procedure when a schema change requires them. The Vercel build does not migrate or seed the database.

Use `bun run deploy --prod` after explicit approval. Type `deploy oxii` at the confirmation prompt. Keep the old projects available during cutover so existing callbacks can finish. Retire them only after the new production alias, login, and job delivery have been verified.

## Check performance

The service binding keeps Web requests to the API on the deployment's internal network. The API function bundle excludes tests. In Vercel, verify Fluid compute and place the services near the Neon database and Upstash resources. Choose the region from their actual locations. [Vercel function regions](https://vercel.com/docs/functions/configuring-functions/region)

The baseline from the previous two production projects was 550 ms median time to first byte for the Web homepage and 364 ms for API liveness. Each endpoint returned the expected body in five requests from the same client. The observed ranges were 369–1,915 ms and 359–5,347 ms, respectively. This measures client-to-deployment response, including the network, and does not isolate cold starts. The probes do not measure database requests or authenticated flows.

After preview verification, compare `/`, `/api/health`, and an authenticated Web flow against the old deployment from the same client. Record response status and median time to first byte over repeated requests. Check warm and first requests separately. Use Vercel build output for bundle size and function metrics for cold starts.

## Aktivasi langsung sementara

`AUTH_INSTANT_ACTIVATION=true` adalah nilai bawaan API pada tahap ini. Registrasi tetap mengembalikan 202. Status generik `registration_accepted` berlaku untuk alamat baru dan duplikat. Akun USER baru langsung aktif tanpa pengiriman email atau pembuatan token verifikasi. Login tetap memerlukan sandi. Audit `auth.registration_requested` mencatat metode `instant`. Kolom `email_verified_at` pada akun tersebut menunjukkan aktivasi otomatis dan tidak membuktikan kepemilikan kotak masuk.

Permintaan reset dan konfirmasi sandi dinonaktifkan. Tautan lama menuju login. Pengiriman ulang antrean email juga ditunda. Akun lama yang belum aktif tidak berubah karena pendaftaran ulang. Ketentuan ADMIN tetap terpisah.

Sebelum memulihkan alur email, verifikasi domain pengirim, konfigurasi Resend, periksa antrean dan masa berlaku token lama, lalu tinjau kembali kepemilikan email akun yang diaktivasi otomatis. Rilis ulang halaman dan BFF pemulihan bersama perubahan konfigurasi API. Jangan mengaktifkan reset hanya dengan mengubah satu variabel.
