// The game flow: the page of the address, the login form, the saved run, clicks and keys.

import * as api from "./api.js";
import * as effects from "./effects.js";
import { storyMap } from "./map.js";
import { prepare } from "./picture.js";
import * as screens from "./screens.js";

const SAVED = "incident-command";
const HIGHLIGHT_MS = 280; // the chosen option stays lit at least this long
const PAUSE_MS = 500; // a new screen ignores input, so a double click counts once
const STEP_MS = 450; // each loading step
const LOADED_MS = 300; // the finished loading screen, before Turn 1
const ASK_MS = 1000; // between two questions whether a live turn is written
const MAX_MISSED = 3; // questions in a row without an answer

// The browser's copy of the rules in app/auth/accounts.py. A test compares them.
const USERNAME = /^[A-Za-z0-9_]{3,20}$/;
const PASSWORD_MIN = 8;
const PASSWORD_MAX = 64;

// The addresses besides the game. Any other hash is the game.
const RUNS = "#my-runs";
const LEADERBOARD = "#leaderboard";
const PROFILE = "#profile";
const STORE = "#store";
const MAP = "#story-map";
const ONE_RUN = /^#my-runs\/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})$/i;

const LOGIN_ENDED = "Your login has ended. Log in again to continue.";
const LOGGED_OUT = "You are logged out.";
const NOT_ACCEPTED = "The server did not accept this picture. Choose another one.";
const TOO_LARGE = "This picture is too large. Choose a smaller one.";

const game = document.getElementById("game");
const status = document.getElementById("status");

let run = null; // the run on screen
let previous = null; // the run before the last choice, or null
let startMeters = null; // the meters at the start of the run, or null if not known
let owner = null; // the username of the player of this run
let access = null; // the last login screen that was shown
let choiceFailed = false; // a choice got no answer and the run was not read since
let busy = false; // a request is on its way
let watched = 0; // raised to end watch(): only the one with this number goes on
let addressChanged = false; // while busy, so the page of the address is not shown yet
let loggedOut = false; // by the button, and nobody has logged in since
let shownAt = 0;
let firstScreen = true;

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Showing a screen

const currentUser = () => ({
  username: api.username(),
  picture: api.picture(),
  frame: api.frame(),
});

function show(screen, { spoken = "", isError = false } = {}) {
  const user = { ...currentUser(), muted: effects.isMuted() };
  screens.show(game, screen, isError || !firstScreen, user);
  status.textContent = spoken;
  firstScreen = false;
  shownAt = performance.now();
}

function showRun(message) {
  if (run.status === "finished") {
    show(screens.debrief(run, startMeters, message), {
      spoken: screens.spokenResult(run),
      isError: Boolean(message),
    });
    return;
  }
  if (run.status === "writing" && !run.path) {
    const loading = screens.loading("live", true);
    show(loading, { spoken: "Loading incident." });
    loading.progress(loading.steps - 1);
    watch(loading);
    return;
  }
  const { writing, failed, warRoom } = screens;
  const screen = { writing, failed }[run.status] ?? warRoom;
  show(screen(run, previous, message), {
    spoken: message === "unreachable" ? "" : screens.spokenState(run, previous),
    isError: Boolean(message),
  });
  if (run.status === "writing") watch();
}

/**
 * Makes `next` the current run and saves it, without showing it. The movement rule:
 * `previous` is kept only if it is one choice behind `next`.
 */
function keep(next) {
  if (!run || next.path !== run.path) {
    // Another tab can choose while this one still waits, so it has no turn to show.
    const oneAhead = run?.turn && next.path.length === run.path.length + 1;
    previous = oneAhead && next.path.startsWith(run.path) ? run : null;
  }
  if (!next.path) startMeters = next.meters;
  run = next;
  owner = api.username();
  choiceFailed = false;
  save();
}

function accept(next, message) {
  keep(next);
  showRun(message);
}

function showLost() {
  choiceFailed = false;
  show(screens.lost(run));
}

function showFailure() {
  if (choiceFailed) showRun("unreachable");
  else show(screens.offline(undefined, undefined, run?.mode), { isError: true });
}

// The saved run, for a page refresh. Without sessionStorage the game still works.

function save() {
  try {
    const saved = { run, previous, start: startMeters, user: owner };
    sessionStorage.setItem(SAVED, JSON.stringify(saved));
  } catch {}
}

function forget() {
  run = previous = startMeters = owner = null;
  choiceFailed = false;
  try {
    sessionStorage.removeItem(SAVED);
  } catch {}
}

function restore() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(SAVED));
    const isKnown = saved.run.story.id || saved.run.mode === "live";
    if (saved.run.id && isKnown && typeof saved.run.path === "string") {
      ({ run, previous, start: startMeters = null, user: owner = null } = saved);
      return;
    }
  } catch {}
  forget(); // nothing saved, or damaged
}

// Requests

async function loadPicker() {
  try {
    // Without an answer about live mode, the stories can still be played.
    const isLive = api.liveMode().catch(() => false);
    const stories = await api.listStories();
    const picker = screens.picker(stories, await isLive);
    forget();
    show(picker);
  } catch {
    showFailure();
  }
}

async function loadRun(message) {
  try {
    accept(await api.readRun(run.id), message);
  } catch (error) {
    // 422: the saved ID is damaged.
    if (error.status === 401) loginEnded();
    else if (error.status === 404 || error.status === 422) showLost();
    else showFailure();
  }
}

async function playSteps(loading) {
  for (let done = 0; done < loading.steps; done++) {
    loading.progress(done);
    await wait(STEP_MS);
  }
}

/**
 * Asks for the run every second until its turn is written or has failed. It is not part of
 * `busy`, so the menu works. Every action and every new address ends it. `loading` is the
 * loading screen, if it is shown, and `steps` ends after its last step.
 */
async function watch(loading, steps) {
  const mine = ++watched;
  const isOver = () => mine !== watched;
  let missed = 0;
  while (true) {
    await wait(ASK_MS);
    if (isOver()) return;
    let next;
    try {
      next = await api.readRun(run.id);
      missed = 0;
    } catch (error) {
      if (isOver()) return;
      if (error.status === 401) return loginEnded();
      if (error.status === 404) return showLost();
      missed += 1;
      if (missed === MAX_MISSED) return showFailure();
      continue;
    }
    if (isOver()) return;
    if (next.status === "writing" && next.path === run.path) continue;
    if (loading && next.status === "playing") {
      await steps;
      if (isOver()) return;
      loading.progress(loading.steps);
      await wait(LOADED_MS);
      if (isOver()) return;
    }
    return accept(next);
  }
}

/** The server has the run at once, and Turn 1 later. So it is saved before Turn 1. */
async function startLive() {
  const loading = screens.loading("live");
  show(loading, { spoken: "Loading incident." });
  effects.sound("start");
  const steps = playSteps(loading);
  try {
    const next = await api.startRun();
    forget();
    keep(next);
    screens.enableMenu(game);
    watch(loading, steps);
  } catch (error) {
    if (error.status === 401) return loginEnded();
    // 503 is also the answer of a busy server.
    const isLive = error.status !== 503 || (await api.liveMode().catch(() => true));
    if (isLive) show(screens.offline(undefined, undefined, "live"), { isError: true });
    else show(screens.notLive(), { isError: true });
  }
}

/** Writes the failed turn again. */
async function again() {
  try {
    accept(await api.retryTurn(run.id, run.path.length + 1));
  } catch (error) {
    if (error.status === 401) loginEnded();
    else if (error.status === 404) showLost();
    else if (error.status === 409) await loadRun(); // another tab was faster
    else showFailure();
  }
}

/** The last step runs until the reply is here. A failed request ends the wait at once. */
async function start(storyId) {
  const loading = screens.loading();
  show(loading, { spoken: "Loading incident." });
  effects.sound("start");
  try {
    const [next] = await Promise.all([api.startRun(storyId), playSteps(loading)]);
    loading.progress(loading.steps);
    await wait(LOADED_MS);
    forget();
    accept(next);
  } catch (error) {
    if (error.status === 401) loginEnded();
    else if (error.status === 404) {
      forget();
      await loadPicker();
    } else showFailure();
  }
}

/** Only for a run that has just finished. The server sends `unlocks` once. */
function celebrate({ unlocks, medals }) {
  if (addressChanged) return; // the player has left the game
  if (unlocks.length) effects.play(unlocks, currentUser());
  else if (medals.length) effects.sound("medal");
}

async function choose(button) {
  button.classList.add("on");
  effects.sound("choice");
  const [reply] = await Promise.allSettled([
    api.choose(run.id, run.turn.number, button.dataset.option),
    wait(HIGHLIGHT_MS),
  ]);
  if (reply.status === "fulfilled") {
    accept(reply.value);
    if (run.result) celebrate(run.result);
    return;
  }
  const { status: code } = reply.reason;
  if (code === 401) return loginEnded("That choice was not counted.");
  if (code === 404) return showLost();
  choiceFailed = true;
  // Never send the choice again: it may have been counted.
  if (code === 409) await loadRun("counted");
  else showFailure();
}

const loadCurrent = () => (run ? loadRun() : loadPicker());

// My runs, an opened run, the story map, the leaderboard, the profile and the store. They never
// touch the run in progress or its saved copy.

/** For a page that is not the game: a failed choice has nothing to do with it. */
function showPageError(error, page) {
  if (error.status === 401) loginEnded();
  else show(screens.offline(page), { isError: true });
}

/** A page made from one request. `page` is its menu item. */
async function openList(page, load, screen) {
  try {
    show(screen(await load()));
  } catch (error) {
    showPageError(error, page);
  }
}

async function openSaved(id) {
  try {
    const saved = await api.readRun(id);
    const finished = saved.status === "finished";
    show(finished ? screens.savedRun(saved) : screens.unavailable());
  } catch (error) {
    if (error.status === 404 || error.status === 422) show(screens.unavailable());
    else showPageError(error, "runs");
  }
}

// Changes on the profile page. The page always shows the profile as the server sent it.

const openProfile = (message) =>
  openList("profile", api.profile, (profile) => screens.profile(profile, { message }));

/** One change on the profile page. `keep` is the control that keeps the focus. */
async function changeProfile(send, keep, spoken) {
  try {
    const profile = await send();
    show(screens.profile(profile, { keep }), { spoken: spoken(profile) });
  } catch (error) {
    if (error.status === 409) await openProfile(); // it changed in another tab
    else if (error.status === 413) await openProfile(TOO_LARGE);
    else if (error.status === 415) await openProfile(NOT_ACCEPTED);
    else showPageError(error, "profile");
  }
}

/** The ID of a medal or picture button, or null if it was the chosen one. */
const chosenId = (button) =>
  button.getAttribute("aria-pressed") === "true" ? null : button.dataset.id;

const spokenMedal = ({ medal }) =>
  medal ? `Displaying ${medal.name}.` : "No medal displayed.";

const spokenPicture = ({ picture }) =>
  picture ? `Picture: ${picture.name}.` : "No picture. Your first letter is shown.";

async function uploadPicture(file) {
  let blob;
  try {
    blob = await prepare(file);
  } catch (error) {
    return openProfile(error.message);
  }
  return changeProfile(() => api.upload(blob), "upload", spokenPicture);
}

// The store. The page always shows the store as the server sent it.

const openStore = () =>
  openList("store", api.store, (store) => screens.store(store, api.username()));

/** The first press on a price. It sends nothing. */
function askToBuy(button) {
  screens.ask(button);
  const { name, price } = button.dataset;
  status.textContent = `Buy ${name} for ${screens.count(price)}? Press again to buy.`;
  shownAt = performance.now(); // so a double click is the first press only
}

/** A press elsewhere, or Escape, brings the price back. */
function stopAsking(pressed) {
  const asking = game.querySelector("[data-act=buy]");
  if (busy || !asking || asking.contains(pressed)) return;
  screens.showPrice(asking);
  status.textContent = "";
}

/** What to say about a purchase that did not work, from the store as it is now. */
function refused({ items }, id, code) {
  const item = items.find((item) => item.id === id);
  if (!item) return "This item is no longer for sale.";
  const { name, owned, missing } = item;
  if (code !== 409) {
    const late = "The server did not answer in time";
    return owned
      ? `${late}, but you own ${name}.`
      : `${late}. You do not own ${name} yet. Check before you buy again.`;
  }
  if (owned) return `You already own ${name}.`;
  if (missing) return `Not enough points for ${name}: ${screens.count(missing)} missing.`;
  return `${name} was not bought. You can try again.`;
}

/** One purchase. It is never sent again: after any problem the page shows what is true. */
async function buyItem({ dataset: { id, name } }) {
  let failed;
  try {
    const store = await api.buy(id);
    const spoken = `You bought ${name}. ${screens.count(store.balance)} left.`;
    return show(screens.store(store, api.username(), { keep: id }), { spoken });
  } catch (error) {
    failed = error;
  }
  if (failed.status === 401) return loginEnded();
  try {
    const store = await api.store();
    const message = refused(store, id, failed.status);
    show(screens.store(store, api.username(), { message }), { isError: true });
  } catch (error) {
    if (error.status === 401) return loginEnded();
    const doubt = "Your purchase may not have been counted.";
    show(screens.offline("store", doubt), { isError: true });
  }
}

/** Use a picture or a frame. A second press on a frame takes it off. */
async function wear(button) {
  const { id, kind } = button.dataset;
  try {
    const isFrame = kind === "frame";
    const store = await (isFrame ? api.wearFrame(chosenId(button)) : api.wearPicture(id));
    const { name } = store[kind] ?? {};
    const spoken = isFrame ? `Frame: ${name ?? "none"}.` : `Picture: ${name}.`;
    show(screens.store(store, api.username(), { keep: id }), { spoken });
  } catch (error) {
    if (error.status === 409) await openStore(); // it changed in the meantime
    else showPageError(error, "store");
  }
}

// The address decides which page is shown. Buttons only change the address.

function loadPage() {
  watched += 1;
  const id = location.hash.match(ONE_RUN)?.[1];
  if (id) return openSaved(id);
  if (location.hash === RUNS) return openList("runs", api.listRuns, screens.myRuns);
  if (location.hash === MAP) return openList("runs", api.storyMap, storyMap);
  if (location.hash === LEADERBOARD) {
    return openList("leaderboard", api.leaderboard, screens.leaderboard);
  }
  if (location.hash === PROFILE) return openProfile();
  if (location.hash === STORE) return openStore();
  return loadCurrent();
}

function go(hash) {
  if (location.hash === hash) return loadPage(); // no event for the same address
  location.hash = hash; // the hashchange listener loads the page
}

const clearAddress = () => history.replaceState(null, "", location.pathname);

// Login, registration and logout. The password is never kept: it is only in the form.

function showAccess(mode, options = {}) {
  access = screens.access(mode, options);
  show(access, { isError: Boolean(options.message) });
}

function showErrors(errors) {
  access.fail(errors);
  status.textContent = errors.general ?? "";
}

/** The broken rules, or null. The server checks them again. */
function brokenRules(mode, username, password) {
  const errors = {};
  if (mode === "register") {
    const length = [...password].length; // characters, as the server counts them
    if (!USERNAME.test(username)) {
      errors.username = "Use 3-20 characters: A-Z, a-z, 0-9 and _.";
    }
    if (length < PASSWORD_MIN || length > PASSWORD_MAX) {
      errors.password = "Use 8-64 characters.";
    }
  } else {
    if (!username) errors.username = "Enter your username.";
    if (!password) errors.password = "Enter your password.";
  }
  const [focus] = Object.keys(errors); // the username comes first
  return focus ? { ...errors, focus } : null;
}

/** What to show for a failed request of the login screen. */
function refusal(mode, code) {
  // 413: no real password is that long.
  if (mode === "login" && (code === 401 || code === 413)) {
    return { general: "Wrong username or password.", focus: "password" };
  }
  if (mode === "register" && code === 409) {
    return {
      username: "This username is taken. Choose another, or log in if it is yours.",
      focus: "username",
    };
  }
  if (code === 422) {
    return {
      general:
        "The server did not accept this username or password. Check the rules.",
      focus: "username",
    };
  }
  if (code !== null) return { general: "The server had a problem. Try again." };
  const lost = mode === "register" ? " Your account may already exist." : "";
  return { general: `Can't reach the server. Try again.${lost}` };
}

async function submit(form) {
  const { mode } = form.dataset;
  const username = form.elements.username.value.trim();
  const password = form.elements.password.value;
  status.textContent = "";
  const errors = brokenRules(mode, username, password);
  if (errors) return showErrors(errors);

  access.waiting();
  let registered = false;
  try {
    if (mode === "register") {
      await api.register(username, password);
      registered = true;
    }
    await api.logIn(username, password);
  } catch (error) {
    if (!registered) return showErrors(refusal(mode, error.status));
    const message = "Your account was created. Log in to continue.";
    return showAccess("login", { username, password, message });
  }
  await enter();
}

/** After a login: the saved run is shown only to the user who played it. */
function enter() {
  loggedOut = false;
  if (owner !== api.username()) forget();
  return loadPage();
}

/** The server refused the token. The run stays saved, for the same user. */
function loginEnded(extra) {
  showAccess("login", { message: extra ? `${LOGIN_ENDED} ${extra}` : LOGIN_ENDED });
}

/** Does not wait for the server, so the next user can log in at once. */
function logOut() {
  const reply = api.logOut();
  forget();
  loggedOut = true;
  clearAddress();
  showAccess("login", { message: LOGGED_OUT });
  const shown = access;
  reply.then((ended) => {
    if (ended) return;
    const message =
      "You are logged out in this tab. The server could not be reached, " +
      "so this login ends by itself within 24 hours.";
    if (shown.notice(LOGGED_OUT, message)) status.textContent = message;
  });
}

const actions = {
  start: ({ dataset: { mode, story } }) => (mode === "live" ? startLive() : start(story)),
  choose,
  again,
  retry: loadPage,
  runs: () => go(RUNS),
  map: () => go(MAP),
  leaderboard: () => go(LEADERBOARD),
  profile: () => go(PROFILE),
  store: () => go(STORE),
  buy: buyItem,
  wear,
  medal: (button) =>
    changeProfile(
      () => api.setMedal(chosenId(button)),
      `medal ${button.dataset.id}`,
      spokenMedal,
    ),
  picture: (button) =>
    changeProfile(
      () => api.setPicture(chosenId(button)),
      `picture ${button.dataset.id}`,
      spokenPicture,
    ),
  removeUpload: () =>
    changeProfile(api.removeUpload, "upload", () => "Your upload was removed."),
  open: (button) => go(`${RUNS}/${button.dataset.run}`),
  /** A finished run is left behind: it stays in My runs. */
  game: () => {
    if (run?.status === "finished") forget();
    return go("");
  },
  home: () => {
    forget();
    return loadPicker();
  },
  access: (button) =>
    showAccess(button.dataset.mode, { username: game.querySelector("#username").value }),
  logout: logOut,
};

// Input

function disableButtons() {
  const controls = game.querySelectorAll("button:not([data-act=mute]), input[type=file]");
  for (const control of controls) control.disabled = true;
}

/** Input is ignored until `action` is done. Then a changed address gets its page. */
async function whileBusy(action) {
  busy = true;
  try {
    await action();
    while (addressChanged) {
      addressChanged = false;
      if (!api.username()) continue; // the next login loads the page
      disableButtons();
      await loadPage();
    }
  } finally {
    busy = false;
  }
}

/** Works at any time, also during a request. */
function mute(button) {
  screens.showMuted(button, effects.toggleMuted());
  effects.sound("choice"); // heard only if the sounds are on now
}

function act(button) {
  if (button.dataset.act === "mute") return mute(button);
  if (busy || performance.now() - shownAt < PAUSE_MS) return;
  if (button.dataset.act === "ask") return askToBuy(button);
  watched += 1;
  disableButtons();
  whileBusy(() => actions[button.dataset.act](button));
}

/** The printed letter, or the key's position on a layout without Latin letters. */
function letterOf(event) {
  if (/^[a-z]$/i.test(event.key)) return event.key.toUpperCase();
  return event.code?.match(/^Key([A-Z])$/)?.[1];
}

// Before the listener below, so a press on another price moves the question there.
addEventListener("click", (event) => stopAsking(event.target), true);

game.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-act]"); // not the form's submit button
  if (button) act(button);
});

// The one file input is "Upload your own". Closing its window without a file does nothing.
game.addEventListener("change", (event) => {
  const [file] = event.target.files ?? [];
  if (!file || busy) return;
  disableButtons();
  whileBusy(() => uploadPicture(file));
});

game.addEventListener("submit", (event) => {
  event.preventDefault();
  // No pause after a new screen: a password manager can submit at once.
  if (!busy) whileBusy(() => submit(event.target));
});

// A button of this page, Back, Forward or a typed address.
addEventListener("hashchange", () => {
  effects.stop();
  if (loggedOut) {
    clearAddress(); // so the next user does not start on a page of the last one
  } else if (busy) {
    addressChanged = true;
  } else if (api.username()) {
    disableButtons();
    whileBusy(loadPage);
  }
});

addEventListener("keydown", (event) => {
  if (event.key === "Escape") return stopAsking();
  // Holding Enter on a price is one press, not two.
  if (event.repeat && event.target.closest?.("[data-act=buy]")) event.preventDefault();
  if (event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target instanceof HTMLInputElement) return; // typing in a form
  const letter = letterOf(event);
  const button = letter && game.querySelector(`[data-option="${letter}"]:enabled`);
  if (button) act(button);
});

restore();
await whileBusy(() => (api.username() ? enter() : showAccess("login")));
