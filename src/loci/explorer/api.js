// The explorer's one way to the server: read-only GETs of the JSON API (explore.py).

export class ApiError extends Error {
  constructor(status, body) {
    super(body.message || `request failed (${status})`);
    this.status = status;
    this.code = body.error || "error";
    this.where = body.where || null;
    this.allowed = body.allowed || [];
  }
}

// `work` one run at a time: a call while it runs asks for exactly one more run after it, so the latest call always gets a run that started
// after it. `work` handles its own errors, and is told whether another run is already due (`due()`).
export function coalesced(work) {
  let running = false, again = false;
  return async () => {
    if (running) { again = true; return; }
    running = true;
    try {
      do {
        again = false;
        await work(() => again);
      } while (again);
    } finally {
      running = false;
    }
  };
}

export async function api(path, params = {}) {
  const url = new URL(path, location.origin);
  for (const [key, value] of Object.entries(params)) {
    if (value !== null && value !== undefined && value !== "") url.searchParams.set(key, value);
  }
  let res;
  for (let attempt = 0; attempt < 3; attempt++) {
    res = await fetch(url);
    if (res.status !== 503) break;                       // the place could not be read just now (a writer mid-checkpoint): ask again
    await new Promise((resolve) => setTimeout(resolve, 400));
  }
  const body = await res.json().catch(() => ({ message: res.statusText }));
  if (!res.ok) throw new ApiError(res.status, body);
  return body;
}
