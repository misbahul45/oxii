import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';
import { randomBytes } from 'k6/crypto';

const BASE_URL = 'http://api:8000';
const LOGIN_EMAIL = __ENV.K6_LOGIN_EMAIL || 'demo@oxii.local';
const LOGIN_PASSWORD = __ENV.K6_LOGIN_PASSWORD || '';
const PROFILE_NAME = __ENV.K6_PROFILE || 'smoke';

const LOGIN_PATH = '/api/v1/auth/login';
const REGISTRATION_PATH = '/api/v1/authentication/requests';
const WEAK_PASSWORD = 'k6-weak-pw';

const VALIDATION_REJECTIONS = new Set([400, 422]);
const registrationExpected = http.expectedStatuses(400, 422);

const PROFILES = {
  smoke: { vus: 1, rampUp: '10s', steady: '40s', rampDown: '10s', thinkMinMs: 1000, thinkMaxMs: 3000 },
  standard: { vus: 10, rampUp: '2m', steady: '6m', rampDown: '2m', thinkMinMs: 1000, thinkMaxMs: 5000 },
};

const fg02LoginDuration = new Trend('fg02_login_duration', true);
const fg02LoginAccepted = new Rate('fg02_login_accepted');
const fg02RegistrationInvalidDuration = new Trend('fg02_registration_invalid_duration', true);
const fg02RegistrationRejected = new Rate('fg02_registration_rejected');

if (!Object.prototype.hasOwnProperty.call(PROFILES, PROFILE_NAME)) {
  throw new Error(`Unsupported K6_PROFILE '${PROFILE_NAME}'. Expected one of: ${Object.keys(PROFILES).join(', ')}`);
}

function profileStages(profile) {
  return [
    { duration: profile.rampUp, target: profile.vus },
    { duration: profile.steady, target: profile.vus },
    { duration: profile.rampDown, target: 0 },
  ];
}

function thinkTimeSeconds(profile) {
  const span = profile.thinkMaxMs - profile.thinkMinMs;
  return (profile.thinkMinMs + Math.random() * span) / 1000;
}

function jsonHeaders(extra) {
  return Object.assign({ 'Content-Type': 'application/json', Accept: 'application/json' }, extra);
}

function parseJsonBody(response) {
  try {
    return response.json();
  } catch (error) {
    return null;
  }
}

export function uuidv4() {
  const bytes = new Uint8Array(randomBytes(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  let hex = '';
  for (let i = 0; i < bytes.length; i++) {
    hex += bytes[i].toString(16).padStart(2, '0');
  }
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

function syntheticEmail() {
  return `k6-fg02-${uuidv4()}@example.invalid`;
}

function loginOnce() {
  return http.post(
    `${BASE_URL}${LOGIN_PATH}`,
    JSON.stringify({ email: LOGIN_EMAIL, password: LOGIN_PASSWORD }),
    {
      headers: jsonHeaders({ 'X-Request-ID': uuidv4() }),
      tags: { endpoint: 'login', name: 'POST /api/v1/auth/login' },
    },
  );
}

function registrationInvalidOnce() {
  return http.post(
    `${BASE_URL}${REGISTRATION_PATH}`,
    JSON.stringify({ email: syntheticEmail(), password: WEAK_PASSWORD }),
    {
      responseCallback: registrationExpected,
      headers: jsonHeaders({
        'X-Request-ID': uuidv4(),
        'Idempotency-Key': uuidv4(),
      }),
      tags: {
        endpoint: 'registration_invalid',
        name: 'POST /api/v1/authentication/requests',
      },
    },
  );
}

export const options = {
  scenarios: {
    fg02_auth: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: profileStages(PROFILES[PROFILE_NAME]),
      gracefulRampDown: PROFILES[PROFILE_NAME].rampDown,
      exec: 'runIteration',
    },
  },
  maxRedirects: 0,
  thresholds: {
    http_req_failed: [{ threshold: 'rate<0.01', abortOnFail: true, delayAbortEval: '30s' }],
    'http_req_duration{endpoint:login}': ['p(95)<500'],
    fg02_login_accepted: ['rate>0.99'],
    fg02_registration_rejected: [{ threshold: 'rate>0.99', abortOnFail: true }],
    checks: ['rate>0.99'],
  },
};

export function setup() {
  if (!LOGIN_PASSWORD) {
    throw new Error('K6_LOGIN_PASSWORD is required. Use the plaintext of the local seeded demo user, never a real credential.');
  }

  const loginProbe = loginOnce();
  if (loginProbe.status !== 200) {
    throw new Error(`Login correctness probe returned ${loginProbe.status}. Verify the seed fixture and correct the environment before any load run.`);
  }

  const registrationProbe = registrationInvalidOnce();
  if (registrationProbe.status === 404) {
    throw new Error('API-AUT-001 POST /api/v1/authentication/requests is not implemented. The workload may not run until the endpoint exists and IT-AUT-001 passes.');
  }
  if (!VALIDATION_REJECTIONS.has(registrationProbe.status)) {
    throw new Error(`Registration validation probe returned ${registrationProbe.status}, expected 400 or 422. Correctness gate failed.`);
  }

  return { profile: PROFILE_NAME, target: BASE_URL };
}

export function runIteration() {
  const profile = PROFILES[PROFILE_NAME];

  const loginResponse = loginOnce();
  fg02LoginDuration.add(loginResponse.timings.duration);
  const loginBody = parseJsonBody(loginResponse);
  const loginChecks = check(loginResponse, {
    'login returns 200': (response) => response.status === 200,
    'login returns session token': () => typeof loginBody?.data?.token === 'string' && loginBody.data.token.length > 0,
    'login returns request id': () => typeof loginBody?.request_id === 'string',
  });
  fg02LoginAccepted.add(loginChecks);

  const registrationResponse = registrationInvalidOnce();
  fg02RegistrationInvalidDuration.add(registrationResponse.timings.duration);
  const rejected = VALIDATION_REJECTIONS.has(registrationResponse.status);
  fg02RegistrationRejected.add(rejected);
  if (rejected) {
    const registrationBody = parseJsonBody(registrationResponse);
    check(registrationBody, {
      'registration rejection carries stable error code': (body) =>
        typeof body?.error?.code === 'string' && body.error.code.length > 0,
    });
  } else {
    check(registrationResponse, {
      'registration rejects invalid password': () => false,
    });
  }

  sleep(thinkTimeSeconds(profile));
}
