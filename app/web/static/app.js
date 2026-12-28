// The game flow: which screen is shown, the saved run, clicks and keys.

import * as api from "./api.js";
import * as screens from "./screens.js";

const SAVED = "incident-command";
const HIGHLIGHT_MS = 280; // the chosen option stays lit at least this long
const PAUSE_MS = 500; // a new screen ignores input, so a double click counts once
const STEP_MS = 450; // each loading step
const LOADED_MS = 300; // the finished loading screen, before Turn 1

const game = document.getElementById("game");
const status = document.getElementById("status");

let run = null; // the run on screen
let previous = null; // the run before the last choice, or null
let startMeters = null; // the meters at the start of the run, or null if not known
let choiceFailed = false; // a choice got no answer and the run was not read since
let busy = false; // a request is on its way
let shownAt = 0;
let firstScreen = true;

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Showing a screen

function show(screen, { spoken = "", isError = false } = {}) {
  screens.show(game, screen, isError || !firstScreen);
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
  show(screens.warRoom(run, previous, message), {
    spoken: message === "unreachable" ? "" : screens.spokenState(run, previous),
    isError: Boolean(message),
  });
}

/** The movement rule: `previous` is kept only if it is one choice behind `next`. */
function accept(next, message) {
  if (!run || next.path !== run.path) {
    const oneAhead = run && next.path.length === run.path.length + 1;
    previous = oneAhead && next.path.startsWith(run.path) ? run : null;
  }
  if (!next.path) startMeters = next.meters;
  run = next;
  choiceFailed = false;
  save();
  showRun(message);
}

function showLost() {
  choiceFailed = false;
  show(screens.lost(run));
}

function showFailure() {
  if (choiceFailed) showRun("unreachable");
  else show(screens.offline(), { isError: true });
}

// The saved run, for a page refresh. Without sessionStorage the game still works.

function save() {
  try {
    const saved = { run, previous, start: startMeters };
    sessionStorage.setItem(SAVED, JSON.stringify(saved));
  } catch {}
}

function forget() {
  run = previous = startMeters = null;
  choiceFailed = false;
  try {
    sessionStorage.removeItem(SAVED);
  } catch {}
}

function restore() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(SAVED));
    if (saved.run.id && saved.run.story.id && typeof saved.run.path === "string") {
      ({ run, previous, start: startMeters = null } = saved);
      return;
    }
  } catch {}
  forget(); // nothing saved, or damaged
}

// Requests

async function loadPicker() {
  try {
    const stories = await api.listStories();
    forget();
    show(screens.picker(stories));
  } catch {
    showFailure();
  }
}

async function loadRun(message) {
  try {
    accept(await api.readRun(run.id), message);
  } catch (error) {
    // 422: the saved ID is damaged.
    if (error.status === 404 || error.status === 422) showLost();
    else showFailure();
  }
}

async function playSteps(loading) {
  for (let done = 0; done < loading.steps; done++) {
    loading.progress(done);
    await wait(STEP_MS);
  }
}

/** The last step runs until the reply is here. A failed request ends the wait at once. */
async function start(storyId) {
  const loading = screens.loading();
  show(loading, { spoken: "Loading incident." });
  try {
    const [next] = await Promise.all([api.startRun(storyId), playSteps(loading)]);
    loading.progress(loading.steps);
    await wait(LOADED_MS);
    forget();
    accept(next);
  } catch (error) {
    if (error.status === 404) {
      forget();
      await loadPicker();
    } else showFailure();
  }
}

async function choose(button) {
  button.classList.add("on");
  const [reply] = await Promise.allSettled([
    api.choose(run.id, run.turn.number, button.dataset.option),
    wait(HIGHLIGHT_MS),
  ]);
  if (reply.status === "fulfilled") return accept(reply.value);
  const { status: code } = reply.reason;
  if (code === 404) return showLost();
  choiceFailed = true;
  // Never send the choice again: it may have been counted.
  if (code === 409) await loadRun("counted");
  else showFailure();
}

const loadCurrent = () => (run ? loadRun() : loadPicker());

const actions = {
  start: (button) => start(button.dataset.story),
  choose,
  retry: loadCurrent,
  home: () => {
    forget();
    return loadPicker();
  },
};

// Input

async function act(button) {
  if (busy || performance.now() - shownAt < PAUSE_MS) return;
  busy = true;
  for (const other of game.querySelectorAll("button")) other.disabled = true;
  try {
    await actions[button.dataset.act](button);
  } finally {
    busy = false;
  }
}

/** The printed letter, or the key's position on a layout without Latin letters. */
function letterOf(event) {
  if (/^[a-z]$/i.test(event.key)) return event.key.toUpperCase();
  return event.code?.match(/^Key([A-Z])$/)?.[1];
}

game.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (button) act(button);
});

addEventListener("keydown", (event) => {
  if (event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
  const letter = letterOf(event);
  const button = letter && game.querySelector(`[data-option="${letter}"]:enabled`);
  if (button) act(button);
});

restore();
busy = true;
await loadCurrent();
busy = false;
