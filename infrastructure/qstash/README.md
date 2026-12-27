# QStash local development

The local QStash server is Upstash's official in-memory development server. It
is started by `scripts/qstash-dev.sh` (or `bun run dev:qstash`) through the
official `@upstash/qstash-cli` package and binds to `127.0.0.1:8080`.

State is in memory only and is lost when the process exits. The local server
uses the public test-user token and signing keys printed by the CLI on start.
The keys in `apps/api/.env.example` are the documented local development
test-user values. They are not production credentials.

- QSTASH_URL=http://127.0.0.1:8080
- QSTASH_TOKEN=<local test user token printed by qstash dev>
- QSTASH_CURRENT_SIGNING_KEY=<local test signing key>
- QSTASH_NEXT_SIGNING_KEY=<local test signing key>

Do not expose the local server to the network or reuse its keys in production.
