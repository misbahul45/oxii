import http from 'k6/http';
import { check, sleep } from 'k6';
import { test } from 'k6/execution';

const port = __ENV.LOCAL_PORT || '8001';
if (!/^\d{4,5}$/.test(port)) throw new Error('Invalid local port');
const base = 'http://127.0.0.1:' + port + '/api/v1/';

export const options = {
  vus: 1,
  duration: '1m',
  thresholds: { checks: ['rate==1'], http_req_failed: ['rate==0'] },
};

function login(email, password) {
  if (!email || !password) test.abort('Local USER and ADMIN fixtures required');
  const response = http.post(base + 'auth/login', JSON.stringify({ email, password }), {
    headers: { 'Content-Type': 'application/json' },
  });
  if (response.status !== 200) test.abort('Local login failed');
  return { Authorization: 'Bearer ' + response.json('data.token') };
}

export function setup() {
  const user = login(__ENV.OXII_DEMO_EMAIL, __ENV.OXII_DEMO_PASSWORD);
  const admin = login(__ENV.OXII_ADMIN_EMAIL, __ENV.OXII_ADMIN_PASSWORD);
  const slug = http.get(base + 'workspaces/current', { headers: user }).json('data.workspace_slug');
  if (!slug) test.abort('Missing business');
  return { user, admin, slug };
}

function read(path, headers, query = '') {
  const response = http.get(base + path + query, { headers, tags: { name: path } });
  if (!check(response, {
    [path]: r => r.status === 200 && !!r.json('data') && !!r.json('request_id'),
  })) test.abort(path + ' returned ' + response.status);
}

export default function ({ user, admin, slug }) {
  for (const path of ['multimodal', 'integrations', 'import-sync']) {
    read(path, user, '?workspace_slug=' + encodeURIComponent(slug));
  }
  for (const path of ['support/requests', 'payments/invoices', 'subscriptions']) read(path, user);
  for (const path of ['admin/accounts', 'admin/tickets', 'admin/support-grants', 'plans']) read(path, admin);
  sleep(1);
}
