import http from 'k6/http';
import { check, fail } from 'k6';
import { randomBytes } from 'k6/crypto';
import { Trend } from 'k6/metrics';

const base = __ENV.KNO_BASE_URL || 'http://api:8000/api/v1';
const slug = __ENV.KNO_SLUG;
const email = __ENV.KNO_EDITOR_EMAIL || `editor@${slug}.local`;
const password = __ENV.KNO_EDITOR_PASSWORD || __ENV.OXII_DEMO_PASSWORD;
const publishDuration = new Trend('knowledge_publish_duration', true);
const searchDuration = new Trend('knowledge_search_duration', true);

export const options = {
  vus: 1,
  iterations: 3,
  thresholds: {
    checks: ['rate==1'],
    http_req_failed: ['rate<0.01'],
  },
};

function uuid() {
  const bytes = new Uint8Array(randomBytes(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (value) => value.toString(16).padStart(2, '0')).join('');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

export function setup() {
  if (!slug || !email || !password) fail('Knowledge k6 fixture is missing');
  const response = http.post(`${base}/auth/login`, JSON.stringify({ email, password }), {
    headers: { 'Content-Type': 'application/json' },
  });
  if (response.status !== 200) fail(`Editor login failed: ${response.status}`);
  return response.json('data.token');
}

export default function (token) {
  const documentId = uuid();
  const key = uuid();
  const marker = `retur-${documentId}`;
  const content = `Panduan ${marker}. Retur memerlukan nomor pesanan.`;
  const headers = { Authorization: `Bearer ${token}`, 'Idempotency-Key': key };
  const fields = {
    workspace_slug: slug,
    document_id: documentId,
    subject: marker,
    version: '1',
    file: http.file(content, 'retur.txt', 'text/plain'),
  };
  const published = http.post(`${base}/knowledge/uploads`, fields, {
    headers,
    tags: { name: 'KNO-001 publish' },
  });
  publishDuration.add(published.timings.duration);
  if (!check(published, { 'KNO-001 published': (res) => res.status === 200 })) {
    fail(`Knowledge publication failed: ${published.status}`);
  }
  const versionId = published.json('data.version_id');

  const searched = http.get(
    `${base}/knowledge/documents?workspace_slug=${encodeURIComponent(slug)}&q=${encodeURIComponent(marker)}`,
    { headers: { Authorization: `Bearer ${token}` }, tags: { name: 'KNO-001 search' } },
  );
  searchDuration.add(searched.timings.duration);
  if (!check(searched, {
    'KNO-001 search cites active version': (res) =>
      res.status === 200 && res.json('data.items.0.version_id') === versionId,
  })) fail(`Knowledge search failed: ${searched.status}`);

  const source = http.get(
    `${base}/knowledge/versions/${versionId}?workspace_slug=${encodeURIComponent(slug)}`,
    { headers: { Authorization: `Bearer ${token}` }, tags: { name: 'KNO-001 source' } },
  );
  if (!check(source, {
    'KNO-001 source re-read': (res) =>
      res.status === 200 && res.json('data.content') === content,
  })) fail(`Knowledge source read failed: ${source.status}`);

  const replay = http.post(`${base}/knowledge/uploads`, fields, {
    headers,
    tags: { name: 'KNO-001 replay' },
  });
  if (!check(replay, {
    'KNO-001 replay keeps version': (res) =>
      res.status === 200 && res.json('data.version_id') === versionId,
  })) fail(`Knowledge replay failed: ${replay.status}`);
}
