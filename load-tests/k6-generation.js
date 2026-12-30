import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';

const jobCreateFailures = new Counter('job_create_failures');
const createLatency = new Trend('job_create_latency', true);
const baseUrl = __ENV.BASE_URL || 'http://127.0.0.1:8000';
const tokens = [__ENV.DEMO_USER_TOKEN, __ENV.SECOND_DEMO_USER_TOKEN].filter(Boolean);

export const options = {
  scenarios: { concurrent_generation: { executor: 'per-vu-iterations', vus: 50, iterations: 1, maxDuration: '60s' } },
  thresholds: {
    http_req_failed: ['rate<0.05'],
    job_create_latency: ['p(95)<1500'],
  },
};

export default function () {
  if (tokens.length < 2) throw new Error('Set both synthetic demo tokens');
  const token = tokens[(__VU - 1) % tokens.length];
  const key = `k6-${__VU}-${__ITER}-${Date.now()}`;
  const response = http.post(`${baseUrl}/api/generate`, JSON.stringify({
    prompt: `Synthetic k6 load-test advertisement from VU ${__VU}`,
  }), { headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`,
    'Idempotency-Key': key,
  }});
  createLatency.add(response.timings.duration);
  const ok = check(response, { 'job accepted (202)': r => r.status === 202 });
  if (!ok) jobCreateFailures.add(1);
  if (ok) {
    const id = response.json('job_id');
    check(http.get(`${baseUrl}/api/jobs/${id}`, { headers: { 'Authorization': `Bearer ${token}` } }), {
      'job status is accessible to owner': r => r.status === 200,
    });
  }
  sleep(1);
}
