// The only file that talks to the server.

const TIMEOUT_MS = 15000;

/** A failed request. `status` is the HTTP status, or null if no usable answer came. */
export class ApiError extends Error {
  constructor(status) {
    super(status ? `HTTP ${status}` : "no answer from the server");
    this.status = status;
  }
}

async function request(path, body) {
  const options = { signal: AbortSignal.timeout(TIMEOUT_MS) };
  if (body) {
    options.method = "POST";
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(body);
  }
  let response, data;
  try {
    response = await fetch(`/api${path}`, options);
    if (response.ok) data = await response.json();
  } catch {
    throw new ApiError(null); // no connection, timeout, or a reply cut short
  }
  if (!response.ok) throw new ApiError(response.status);
  return data;
}

const runPath = (id) => `/runs/${encodeURIComponent(id)}`;

export const listStories = () => request("/stories");
export const startRun = (storyId) => request("/runs", { story_id: storyId });
export const readRun = (id) => request(runPath(id));
export const choose = (id, turn, option) =>
  request(`${runPath(id)}/choices`, { turn, option });
