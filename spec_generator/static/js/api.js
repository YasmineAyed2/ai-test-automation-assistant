/** Thin client for the backend API. Every failure surfaces as an `ApiError`. */

export class ApiError extends Error {
  constructor(message) {
    super(message);
    this.name = 'ApiError';
  }
}

const JSON_HEADERS = { 'Content-Type': 'application/json' };

async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch (error) {
    throw new ApiError(`Network error: ${error.message}`);
  }

  const body = await response.json().catch(() => null); // body may not be JSON
  if (!response.ok) {
    throw new ApiError(body?.error ?? `Request failed (HTTP ${response.status}).`);
  }
  return body;
}

/** Generate a spec for an Azure DevOps test case. */
export function generateSpec(testCaseId) {
  return request('/api/specs', {
    method: 'POST',
    headers: JSON_HEADERS,
    body: JSON.stringify({ test_case_id: testCaseId }),
  });
}

/** Persist a human-reviewed spec. */
export function saveSpec(filename, spec) {
  return request(`/api/specs/${encodeURIComponent(filename)}`, {
    method: 'PUT',
    headers: JSON_HEADERS,
    body: JSON.stringify({ spec }),
  });
}
