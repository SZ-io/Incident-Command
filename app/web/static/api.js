// The only file that talks to the server, and the only one that knows the login token.

const TIMEOUT_MS = 15000;
const SAVED_LOGIN = "incident-command-login";

/** A failed request. `status` is the HTTP status, or null if no usable answer came. */
export class ApiError extends Error {
  constructor(status) {
    super(status ? `HTTP ${status}` : "no answer from the server");
    this.status = status;
  }
}

// The login of this tab: { token, username, picture }, or null. The picture is null for
// the first letter of the username. sessionStorage keeps the login for a refresh. Without
// sessionStorage it lasts until the page is closed or refreshed.

let login = null;

function setLogin(next) {
  login = next;
  try {
    if (next) sessionStorage.setItem(SAVED_LOGIN, JSON.stringify(next));
    else sessionStorage.removeItem(SAVED_LOGIN);
  } catch {}
}

/** A damaged token would make every fetch() throw, so it counts as no login. */
function restoreLogin() {
  try {
    const { token, username, picture } = JSON.parse(sessionStorage.getItem(SAVED_LOGIN));
    const isText = typeof token === "string" && typeof username === "string";
    if (isText && /^[\w-]+$/.test(token) && username) {
      const isPicture = ["name", "url"].every((key) => typeof picture?.[key] === "string");
      login = { token, username, picture: isPicture ? picture : null };
      return;
    }
  } catch {}
  setLogin(null); // nothing saved, or damaged
}

restoreLogin();

/** The logged-in username, or null. */
export const username = () => login?.username ?? null;

/** The picture of the logged-in user, or null. */
export const picture = () => login?.picture ?? null;

// Requests

/** `body` is sent as JSON, and `file` as it is. */
async function request(
  path,
  { body, file, method, token = login?.token, keepalive } = {},
) {
  const options = {
    method: method ?? (body ? "POST" : "GET"),
    headers: {},
    signal: AbortSignal.timeout(TIMEOUT_MS),
    keepalive,
    cache: "no-store", // after logout, no answer stays in the browser
  };
  if (body) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  if (file) options.body = file; // fetch takes the Content-Type from the blob
  if (token) options.headers.Authorization = `Bearer ${token}`;
  let response, data;
  try {
    response = await fetch(`/api${path}`, options);
    if (response.ok && response.status !== 204) data = await response.json();
  } catch {
    throw new ApiError(null); // no connection, timeout, or a reply cut short
  }
  // Only the login that was refused: a newer one may have replaced it.
  if (response.status === 401 && token && token === login?.token) setLogin(null);
  if (!response.ok) throw new ApiError(response.status);
  return data;
}

const runPath = (id) => `/runs/${encodeURIComponent(id)}`;

export const listStories = () => request("/stories");
export const startRun = (storyId) => request("/runs", { body: { story_id: storyId } });
export const listRuns = () => request("/runs");
export const leaderboard = () => request("/leaderboard");
export const readRun = (id) => request(runPath(id));
export const choose = (id, turn, option) =>
  request(`${runPath(id)}/choices`, { body: { turn, option } });

// The profile. Every answer is the whole profile, and holds the picture for the menu.

async function profileRequest(path, options) {
  const profile = await request(`/profile${path}`, options);
  if (login) setLogin({ ...login, picture: profile.picture });
  return profile;
}

/** `id` is null for no medal, and for no picture. */
export const profile = () => profileRequest("");
export const setMedal = (id) =>
  profileRequest("/medal", { method: "PUT", body: { medal: id } });
export const setPicture = (id) =>
  profileRequest("/picture", { method: "PUT", body: { picture: id } });
export const upload = (blob) => profileRequest("/upload", { method: "PUT", file: blob });
export const removeUpload = () => profileRequest("/upload", { method: "DELETE" });

/** Creates the account. It does not log in. */
export const register = (username, password) =>
  request("/register", { body: { username, password } });

export async function logIn(name, password) {
  const body = { username: name, password };
  const { token, username, picture } = await request("/login", { body });
  setLogin({ token, username, picture });
}

/** Clears the tab first, then tells the server. False if the server may not know. */
export async function logOut() {
  const { token } = login;
  setLogin(null);
  try {
    // keepalive: closing the tab does not stop the request.
    await request("/logout", { method: "POST", token, keepalive: true });
    return true;
  } catch (error) {
    return error.status === 401; // the login had already ended
  }
}
