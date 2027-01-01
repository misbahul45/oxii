import http from 'k6/http';
import { check, sleep } from 'k6';
import { test } from 'k6/execution';

const base = 'http://127.0.0.1:8001/api/v1';

export const options = {
  vus: 1,
  duration: '1m',
  thresholds: { checks: ['rate==1'], http_req_failed: ['rate==0'] },
};

export function setup() {
  const email = __ENV.OXII_DEMO_EMAIL;
  const password = __ENV.OXII_DEMO_PASSWORD;
  if (!email || !password) test.abort('Local USER fixture required');
  const login = http.post(base + '/auth/login', JSON.stringify({ email, password }), {
    headers: { 'Content-Type': 'application/json' },
  });
  if (login.status !== 200) test.abort('Local login failed');
  const headers = { Authorization: 'Bearer ' + login.json('data.token') };
  const workspace = http.get(base + '/workspaces/current', { headers });
  const slug = workspace.json('data.workspace_slug');
  if (!slug) test.abort('Missing workspace');
  return { headers, slug };
}

export default function ({ headers, slug }) {
  for (const [area, collection] of [['growth', 'customers'], ['commerce', 'orders'], ['insights', 'accounts']]) {
    const response = http.get(base + '/' + area + '?workspace_slug=' + encodeURIComponent(slug), {
      headers, tags: { name: area },
    });
    if (!check(response, {
      [area + ' snapshot']: r => r.status === 200 && Array.isArray(r.json('data.' + collection)),
    })) test.abort('Business snapshot failed');
  }
  sleep(1);
}
