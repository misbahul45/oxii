import http from 'k6/http';
import { check, fail } from 'k6';
import { Trend } from 'k6/metrics';

const [slug, product, second, previous, failed] = JSON.parse(__ENV.LAB_FIXTURE);
const base = 'http://api:8000/api/v1/';
const duration = new Trend('workspace_duration', true);

export const options = {
  vus: 1,
  iterations: 1,
  thresholds: {
    checks: ['rate==1'],
    http_req_failed: ['rate<0.01'],
    workspace_duration: ['p(95)<500'],
  },
};

export function setup() {
  const tokens = {};
  for (const role of ['owner', 'editor', 'manager', 'operator', 'approver', 'analyst']) {
    const body = { email: role + '@' + slug + '.local', password: __ENV.LAB_PASSWORD };
    const res = http.post(base + 'auth/login', JSON.stringify(body), {
      headers: { 'Content-Type': 'application/json' },
    });
    if (res.status !== 200 || !res.json('data.token')) fail('Login failed ' + role + ' ' + res.status);
    tokens[role] = res.json('data.token');
  }
  return tokens;
}

export default function (tokens) {
  function post(name, role, path, fields, valid, key = name) {
    const res = http.post(base + path, JSON.stringify({ workspace_slug: slug, ...fields }), {
      headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + tokens[role],
        'Idempotency-Key': slug + '-' + key,
      },
      tags: { name },
    });
    duration.add(res.timings.duration, { name });
    if (!check(res, { [name]: (r) => r.status === 200 && valid(r.json('data')) })) {
      fail(name + ' unexpected response ' + res.status);
    }
    return res.json('data');
  }

  post('COP-001', 'owner', 'copilot/requests', { question: 'Apa syarat retur?' },
    d => d.answer.includes('nomor pesanan') && d.citations[0].quote === d.answer);
  const answer = post('COP-002', 'owner', 'copilot/answers',
    { subject: 'format', question: 'Apa format?' }, d => d.answer === 'IDR' && d.sources.length === 1);
  const version_id = answer.sources[0];
  post('KGR-001', 'editor', 'knowledge-graph/requests', { version_id, product_id: product },
    d => d.status === 'verified' && d.product_id === product);
  post('KGR-002', 'editor', 'knowledge-graph/entities/resolve',
    { version_id, candidate_ids: [product, second], selected_id: second }, d => d.product_id === second);
  const memory = post('MEM-001', 'owner', 'memory/requests', { preference: 'IDR', version_id },
    d => d.status === 'confirmed');
  post('MEM-002', 'owner', 'memory/' + memory.id + '/revoke',
    { expected_version: 1, correction: 'Review currency' }, d => d.status === 'revoked');
  const signal = post('SIG-001', 'owner', 'proactive-intelligence/requests', {
    baseline_start: '2026-01-01', baseline_end: '2026-01-02',
    current_start: '2026-01-02', current_end: '2026-01-03',
  }, d => d.change === -10000);
  post('SIG-002', 'owner', 'alerts/' + signal.alert_id + '/acknowledge',
    { expected_version: signal.evidence_version, reason: 'Reviewed totals' }, d => d.status === 'acknowledged');
  post('EXE-002', 'operator', 'executions/' + failed + '/retry', {},
    d => d.status === 'completed' && d.steps[0].attempts === 2);
  const proposal = { product_id: product, amount: 15000, reason: 'Local sale', expected_version: 1 };
  const propose = name => post(name, 'manager', 'action-center/requests', proposal, d => d.status === 'proposed');
  const first = propose('ACT-001');
  post('ACT-002', 'manager', 'actions/' + first.action_id + '/cancel',
    { expected_version: 1, reason: 'Reconsider' }, d => d.status === 'cancelled');
  const action_id = propose('second-proposal').action_id;
  post('APR-001', 'approver', 'approval/requests', { action_id, expected_version: 1 }, d => d.status === 'approved');
  const run = post('EXE-001', 'operator', 'execution/requests', { action_id }, d => d.status === 'completed');
  post('replay', 'operator', 'execution/requests', { action_id }, d => d.execution_id === run.execution_id, 'EXE-001');
  const metric = post('ANA-001', 'analyst', 'analytics/requests', { day: '2026-01-02' }, d => d.value === 20000);
  const outcome = post('OUT-001', 'analyst', 'outcome/requests',
    { execution_id: previous, metric_id: metric.metric_id, target: 25000 }, d => d.delta === -5000);
  const draft = post('LRN-001', 'analyst', 'learning/requests',
    { outcome_id: outcome.outcome_id, expected_version: 1, text: 'Review pricing' }, d => d.status === 'proposed');
  post('LRN-002', 'analyst', 'learning/hypotheses/' + draft.hypothesis_id + '/review',
    { decision: 'accept' }, d => d.status === 'reviewed' && d.decision === 'accept');
}
