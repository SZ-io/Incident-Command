// Builds each screen from data. Every text goes through el(), which uses textContent.
// Buttons carry data-act (and data-option, data-story, data-run, data-mode, data-id or data-kind);
// app.js handles the clicks.

const METERS = {
  uptime: "How much of the service stays available. Higher is better.",
  exposure: "How much data or access the attacker gets. Lower is better.",
  evidence: "How much proof is preserved. Higher is better.",
  speed: "How quickly the incident is contained. Higher is better.",
};
const LEVEL_COLOR = { CRIT: "r", ALERT: "a", WARN: "a" };
const RANK_COLOR = { S: "g", A: "g", B: "a", C: "r" };
const LOADING_STEPS = [
  "opening incident file",
  "connecting to log feed",
  "reading service meters",
  "preparing situation report",
];

// One line for each page. app.js has an action for each `act`.
const MENU = [
  { act: "game", icon: "play", text: "Play" },
  { act: "runs", icon: "clock", text: "My runs" },
  { act: "leaderboard", icon: "trophy", text: "Leaderboard" },
  { act: "profile", icon: "person", text: "Profile" },
  { act: "store", icon: "bag", text: "Store" },
];

export const SVG = "http://www.w3.org/2000/svg"; // a name, not an address: nothing is loaded
const ICONS = {
  play: "M6 4l13 8-13 8z",
  clock: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 7v5l3 2",
  trophy: "M7 4h10v5a5 5 0 0 1-10 0zM7 6H4c0 3 1 5 3.5 5M17 6h3c0 3-1 5-3.5 5M12 14v4M8 20h8",
  person: "M8 8a4 4 0 1 0 8 0a4 4 0 1 0-8 0M4 21c1-5 4-7 8-7s7 2 8 7",
  lock: "M7 11h10a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2zM8 11V8a4 4 0 0 1 8 0v3",
  bag: "M5 8h14l1 12H4zM9 8a3 3 0 0 1 6 0",
  exit: "M14 4H5v16h9M10 12h11M17 8l4 4-4 4",
  sound: "M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6M19 6a8.500 8.500 0 0 1 0 12",
  silent: "M4 9v6h4l5 4V5L8 9zM16.500 9.500l5 5M21.500 9.500l-5 5",
};
const BRAND = "M16 2l12 5v9c0 7-5 11-12 14C9 27 4 23 4 16V7zM9 17h4l2-6 3 10 2-4h3";

/** An element with a class and children. Strings become plain text, never HTML. */
export function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  for (const child of children) {
    if (child instanceof Node) {
      node.append(child);
    } else if (child) {
      const text = document.createTextNode("");
      text.textContent = child;
      node.append(text);
    }
  }
  return node;
}

function button(className, act, data, ...children) {
  const node = el("button", className, ...children);
  node.type = "button";
  Object.assign(node.dataset, { act, ...data });
  return node;
}

/** The element that gets the focus when its screen appears. */
export function focusTarget(node) {
  node.tabIndex = -1;
  node.dataset.focus = "";
  return node;
}

export function hidden(node) {
  node.setAttribute("aria-hidden", "true");
  return node;
}

/** Decoration that screen readers skip. */
const decoration = (tag, text) => hidden(el(tag, "", text));

/** A drawing of one line, in the color of the text. */
function drawing(className, size, line) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("class", className);
  svg.setAttribute("viewBox", `0 0 ${size} ${size}`);
  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", line);
  svg.append(path);
  return hidden(svg);
}

const icon = (name) => drawing("i", 24, ICONS[name]);
const brand = () => drawing("brand", 32, BRAND);

const modeBadge = (mode) =>
  el("span", "badge", mode === "live" ? "LIVE AI" : "OFFLINE");

/** `mode` is the run mode, or null for no badge. */
export function topBar(mode, right, name = "INCIDENT COMMAND // WAR ROOM") {
  const badge = mode && modeBadge(mode);
  return el(
    "header",
    "bar",
    el("h1", "", name),
    el("span", "", badge, right),
  );
}

/** A button whose words can be hidden. */
function namedButton(className, act, name, ...children) {
  const node = button(className, act, {}, ...children);
  node.ariaLabel = node.title = name;
  return node;
}

/** A picture. Leave out `alt` if its name stands beside it. */
export function image(className, url, alt = "") {
  const node = el("img", className);
  node.src = url;
  node.alt = alt;
  return node;
}

/**
 * The player's picture in its frame. Without a picture, or if it cannot be loaded, the
 * first letter. `frame` is null for none. Its ID is the class of its style.
 */
export function avatar(username, picture, frame) {
  const letter = hidden(el("span", "letter", username[0].toUpperCase()));
  let face = letter;
  if (picture) {
    face = image("", picture.url, `Picture: ${picture.name}`);
    face.addEventListener("error", () => face.replaceWith(letter));
  }
  if (!frame) return el("span", "avatar", face);
  const name = el("span", "sr", `Frame: ${frame.name}`);
  return el("span", `avatar framed ${frame.id}`, face, name);
}

/** Shows whether the sounds are off. The name of the button stays the same. */
export function showMuted(node, muted) {
  node.setAttribute("aria-pressed", String(muted));
  node.replaceChildren(icon(muted ? "silent" : "sound"));
}

/**
 * Above every screen of a logged-in player. `page` is the `act` of the open page. The
 * mute button always works.
 */
function menu({ username, picture, frame, muted }, page = "game", disabled = false) {
  const pages = MENU.map((item) => {
    const words = el("span", "text", item.text);
    const node = namedButton("tab", item.act, item.text, icon(item.icon), words);
    if (item.act === page) node.setAttribute("aria-current", "page");
    return node;
  });
  const logOut = namedButton("out", "logout", "Log out", icon("exit"));
  for (const node of [...pages, logOut]) node.disabled = disabled;
  const mute = namedButton("out mute", "mute", "Mute sounds");
  showMuted(mute, muted);
  const name = el("span", "name", username);
  name.title = username;
  const words = el("span", "", "INCIDENT", el("br"), "COMMAND");
  const bar = el(
    "nav",
    "menu",
    hidden(el("span", "logo", brand(), words)),
    el("div", "pages", ...pages),
    el("div", "user", avatar(username, picture, frame), name, mute, logOut),
  );
  bar.ariaLabel = "Main";
  return bar;
}

// Meters

const goodness = (name, value) => (name === "exposure" ? 100 - value : value);
const color = (good) => (good >= 75 ? "g" : good >= 40 ? "a" : "r");

/** How far a meter moved in the last choice, or null if it did not. */
function movement(name, run, previous) {
  const change = previous ? run.meters[name] - previous.meters[name] : 0;
  if (!change) return null;
  return { change, better: goodness(name, change) > goodness(name, 0) };
}

function changeMark(change, better) {
  return el(
    "b",
    better ? "g" : "r",
    `${change > 0 ? "+" : "−"}${Math.abs(change)}`,
    el("span", "sr", better ? " better" : " worse"),
  );
}

function meter(name, run, previous) {
  const value = run.meters[name];
  const moved = movement(name, run, previous);
  const note = el(
    "small",
    "",
    el("span", "", name === "exposure" ? "lower is better" : "higher is better"),
  );
  if (moved) note.append(changeMark(moved.change, moved.better));
  const fill = el("i", color(goodness(name, value)));
  fill.style.width = `${previous ? previous.meters[name] : value}%`;
  fill.dataset.width = `${value}%`; // show() moves the bar there
  return el(
    "li",
    "",
    el("div", "", el("span", "", name.toUpperCase()), el("strong", "", `${value}%`)),
    note,
    el("div", "track", fill),
  );
}

const meters = (run, previous) =>
  el("ul", "meters", ...Object.keys(METERS).map((name) => meter(name, run, previous)));

/** What a button that starts such a run again needs. */
const sameKind = ({ mode, story }) => (mode === "live" ? { mode } : { story: story.id });

function chosenLine(run, previous) {
  if (!previous) return null;
  const letter = run.path.at(-1);
  const option = previous.turn.options.find(({ id }) => id === letter);
  return el("p", "chose", "You chose ", el("b", "", letter), `: ${option.text}`);
}

/** What the status line reads out: the last choice and the four meters. */
export function spokenState(run, previous) {
  const parts = Object.keys(METERS).map((name) => {
    const label = `${name[0].toUpperCase()}${name.slice(1)} ${run.meters[name]}`;
    const moved = movement(name, run, previous);
    if (!moved) return previous ? `${label}, no change.` : `${label}.`;
    const { change, better } = moved;
    const direction = change > 0 ? "up" : "down";
    return `${label}, ${direction} ${Math.abs(change)}, ${better ? "better" : "worse"}.`;
  });
  if (previous) parts.unshift(`You chose ${run.path.at(-1)}.`);
  return parts.join(" ");
}

// Messages

const alreadyCounted = (hasTurn) =>
  focusTarget(
    el(
      "p",
      "say",
      "That choice was already counted.",
      hasTurn ? " This is the current turn." : "",
    ),
  );

/** `doubt` is what may have been lost with the request, or nothing. */
const unreachable = (doubt) =>
  focusTarget(
    el(
      "div",
      "say",
      el(
        "p",
        "",
        "Can't reach the server.",
        doubt && ` ${doubt}`,
      ),
      button("go", "retry", {}, "Try again"),
    ),
  );

/** `message` is "counted", "unreachable" or nothing. */
function runMessage(message, run) {
  if (message === "counted") return alreadyCounted(run.status === "playing");
  if (message === "unreachable") return unreachable("Your choice may not have been counted.");
  return null;
}

// Screens. Each returns the page title and the content, and `page`, the `act` of its
// menu item. No `page` means the game.

const ACCESS = {
  login: {
    title: "Log in",
    submit: "Log in",
    waiting: "Logging in...",
    passwordKind: "current-password",
    usernameHint: [],
    passwordHint: [],
  },
  register: {
    title: "Create an account",
    submit: "Create account",
    waiting: "Creating account...",
    passwordKind: "new-password",
    usernameHint: ["3-20 characters: A-Z, a-z, 0-9 and _"],
    passwordHint: [
      "8-64 characters. Spaces count.",
      "There is no password reset, so keep it safe.",
    ],
  },
};

/** Beside the form, and above it on a phone. The only h1 of the login screen. */
function hero() {
  const line = (color, level, text) =>
    el("div", "", el("span", color, level), ` ${text}`);
  return el(
    "div",
    "hero",
    el(
      "div",
      "",
      brand(),
      el("h1", "", "INCIDENT COMMAND"),
      el("p", "", "Three turns. Four meters.", el("br"), "Every choice has a price."),
    ),
    hidden(
      el(
        "div",
        "feed",
        line("r", "CRIT", "build token used from outside"),
        line("a", "WARN", "backup bucket is being read"),
        line("g", ">", "waiting for a commander_"),
      ),
    ),
  );
}

/** The tab of a mode. The open one has no action, so pressing it keeps the form. */
function modeTab(mode, isOpen) {
  const node = isOpen ? el("button", "tab") : button("tab", "access", { mode });
  node.type = "button";
  node.textContent = ACCESS[mode].submit;
  node.setAttribute("aria-pressed", String(isOpen));
  return node;
}

/** A label, an input with an icon, its hint lines and a place for its error. */
function field(name, labelText, { type, symbol, value = "", autocomplete, hint }) {
  const label = el("label", "", labelText);
  label.htmlFor = name;
  const input = el("input", "");
  Object.assign(input, { id: name, name, type, value, autocomplete });
  const hints = el("div", "hint", ...hint.map((line) => el("p", "", line)));
  hints.id = `${name}-hint`;
  const error = el("p", "error");
  error.id = `${name}-error`;
  input.setAttribute("aria-describedby", `${hints.id} ${error.id}`);
  return {
    input,
    node: el("div", "field", label, el("div", "in", icon(symbol), input), hints, error),
    setError(text = "") {
      error.textContent = text;
      if (text) input.setAttribute("aria-invalid", "true");
      else input.removeAttribute("aria-invalid");
    },
  };
}

/**
 * The login screen. `mode` is "login" or "register".
 * waiting() is for a request on its way, and fail() shows what went wrong.
 */
export function access(mode, { username, password, message } = {}) {
  const words = ACCESS[mode];
  const name = field("username", "Username", {
    type: "text",
    symbol: "person",
    value: username,
    autocomplete: "username",
    hint: words.usernameHint,
  });
  name.input.autocapitalize = "none";
  name.input.spellcheck = false;
  const secret = field("password", "Password", {
    type: "password",
    symbol: "lock",
    value: password,
    autocomplete: words.passwordKind,
    hint: words.passwordHint,
  });

  const reveal = el("input", "");
  reveal.type = "checkbox";
  reveal.addEventListener("change", () => {
    secret.input.type = reveal.checked ? "text" : "password";
  });

  const submit = el("button", "go", words.submit);
  submit.type = "submit";

  const tabs = Object.keys(ACCESS).map((name) => modeTab(name, name === mode));
  const change = tabs.find((tab) => tab.dataset.act);
  const modes = el("div", "modes", ...tabs);
  modes.setAttribute("role", "group");
  modes.ariaLabel = "Log in or create an account";

  const form = el(
    "form",
    "",
    name.node,
    secret.node,
    el("label", "reveal", reveal, "Show password"),
    submit,
  );
  form.noValidate = true; // app.js checks the fields
  form.dataset.mode = mode;

  const general = focusTarget(el("p", "say"));
  const heading = focusTarget(el("h2", "sr", words.title));
  const box = el("div", "access", heading, modes, form);

  function say(text = "") {
    general.textContent = text;
    if (text) box.prepend(general);
    else general.remove();
  }

  function setState({ isWaiting, errors = {} }) {
    say(errors.general);
    name.setError(errors.username);
    secret.setError(errors.password);
    name.input.readOnly = secret.input.readOnly = isWaiting;
    submit.disabled = change.disabled = isWaiting;
    submit.textContent = isWaiting ? words.waiting : words.submit;
  }

  say(message);
  return {
    title: words.title,
    split: true,
    content: [hero(), box],
    waiting: () => setState({ isWaiting: true }),
    /** `focus` is "username" or "password", or nothing for the general message. */
    fail({ focus, ...errors }) {
      setState({ isWaiting: false, errors });
      const target = { username: name.input, password: secret.input }[focus] ?? general;
      target.focus();
      if (target === secret.input && errors.general) target.select();
    },
    /** Replaces the general message if it is still `from`. Returns whether it did. */
    notice(from, to) {
      if (!general.isConnected || general.textContent !== from) return false;
      general.textContent = to;
      return true;
    },
  };
}

/** On the story list and on My runs. */
const mapButton = () => button("go alt", "map", {}, "Story map");

const liveCard = () =>
  el(
    "li",
    "story",
    el("h3", "", "Live incident"),
    modeBadge("live"),
    el(
      "p",
      "",
      "The AI writes each turn from your choices, so no two runs are the same.",
    ),
    button("go", "start", { mode: "live" }, "Start live incident"),
  );

/** `isLive` is whether live runs are offered. Then the list is for both modes. */
export function picker(stories, isLive) {
  const story = ({ id, title, intro }) =>
    el(
      "li",
      "story",
      el("h3", "", title),
      el("p", "", intro),
      button("go", "start", { story: id }, "Start incident"),
    );
  const about = Object.entries(METERS).map(([name, text]) =>
    el("div", "", el("dt", "", name.toUpperCase()), el("dd", "", text)),
  );
  return {
    title: "Choose an incident",
    content: [
      topBar(isLive ? null : "offline", "STANDBY"),
      el(
        "div",
        "pick",
        focusTarget(el("h2", "", "Choose an incident")),
        el("ul", "", isLive ? liveCard() : null, ...stories.map(story)),
        el(
          "div",
          "brief",
          el("p", "label g", "WHAT YOU ARE SCORED ON"),
          el("dl", "", ...about),
          mapButton(),
        ),
      ),
    ],
  };
}

/**
 * Shown while a run starts. progress(n) marks the first n of its `steps` as done.
 * `isStarted` is for a live run that the server has, but without Turn 1: the menu works.
 */
export function loading(mode = "offline", isStarted = false) {
  const marks = LOADING_STEPS.map(() => el("b", ""));
  const fill = el("i", "g");
  const percent = el("p", "pc");
  const step = (text, i) =>
    el("li", "", el("span", "", `> ${text}`), decoration("i", ".".repeat(80)), marks[i]);
  return {
    title: "Loading incident",
    content: [
      topBar(mode, "STANDBY"),
      el(
        "div",
        "load",
        focusTarget(el("h2", "", decoration("span", "▲ "), "INCOMING ALERT")),
        el("ul", "term", ...LOADING_STEPS.map(step)),
        el("div", "track", fill),
        percent,
        el(
          "p",
          "",
          "Tip: every option is a trade-off. There is no perfect answer, only a better one.",
        ),
      ),
    ],
    waits: !isStarted, // a request is on its way, so the menu is disabled
    steps: LOADING_STEPS.length,
    progress(done) {
      marks.forEach((mark, i) => {
        mark.textContent = i < done ? "OK" : i === done ? "RUNNING" : "";
        mark.className = i < done ? "g" : "a";
      });
      const share = `${Math.round((done / LOADING_STEPS.length) * 100)}%`;
      fill.style.width = share;
      percent.textContent = `LOADING INCIDENT · ${share}`;
    },
  };
}

function logLine(line) {
  const parts = line.match(/^(\[[^\]]*\]) ([A-Z]+) (\S+: .*)$/);
  if (!parts) return el("li", "", line);
  const [, time, level, text] = parts;
  return el("li", "", el("span", LEVEL_COLOR[level] ?? "b", `${time} ${level}`), ` ${text}`);
}

const turnNumber = (run) => run.path.length + 1;

/** The top of the war room, the same with and without a turn. */
const warRoomHead = (run, previous, message) => [
  topBar(
    run.mode,
    el("span", "", `TURN 0${turnNumber(run)} / 03 `, el("span", "r", "SEV-1 ACTIVE")),
  ),
  runMessage(message, run),
  meters(run, previous),
  chosenLine(run, previous),
];

const sitrep = (run) => el("p", "label a", `▶ SITREP // ${runTitle(run).toUpperCase()}`);

/** A live run whose next turn is being written. */
export function writing(run, previous, message) {
  return {
    title: `Writing turn ${turnNumber(run)} of 3`,
    content: [
      ...warRoomHead(run, previous, message),
      el(
        "section",
        "sit",
        sitrep(run),
        focusTarget(el("h2", "", "Writing the next turn")),
        el(
          "p",
          "",
          "The AI is writing what happens after your choice. This can take up to a minute.",
        ),
      ),
    ],
  };
}

const chooseStory = (className) => button(className, "home", {}, "Choose a story");

const NOT_LIVE = "Live mode isn't available right now. Trying again won't help.";

/** What a failed turn says, and what the player can do. */
function failureParts({ can_retry: canRetry, retries_left: left }) {
  if (canRetry) {
    const tries = `${left} ${left === 1 ? "try" : "tries"} left.`;
    return [
      `The AI could not write this turn. Your path and meters are kept. ${tries}`,
      button("go", "again", {}, "Try again"),
    ];
  }
  if (left) return [NOT_LIVE, chooseStory("go")];
  return [
    "The AI could not write this turn, and no tries are left.",
    button("go", "start", { mode: "live" }, "Start a new live run"),
    chooseStory("go alt"),
  ];
}

const failureBox = ([text, ...buttons]) =>
  focusTarget(el("div", "say", el("p", "", text), el("div", "acts", ...buttons)));

/** A live run whose next turn could not be written. */
export function failed(run, previous, message) {
  return {
    title: `Turn ${turnNumber(run)} of 3 is not written`,
    content: [
      ...warRoomHead(run, previous, message),
      failureBox(failureParts(run.failure)),
    ],
  };
}

/** The server no longer offers live runs, so this one did not start. */
export function notLive() {
  return {
    title: "Live mode isn't available",
    content: [topBar("live", "STANDBY"), failureBox([NOT_LIVE, chooseStory("go")])],
  };
}

export function warRoom(run, previous, message) {
  const { turn } = run;
  const option = ({ id, text, hint }) => {
    const node = button(
      "",
      "choose",
      { option: id },
      el("b", "", id),
      el("span", "", text),
      el("small", "", hint),
    );
    node.disabled = message === "unreachable"; // read the run again before choosing
    return node;
  };
  return {
    title: `Turn ${turn.number} of 3: ${turn.title}`,
    content: [
      ...warRoomHead(run, previous, message),
      el(
        "section",
        "sit",
        sitrep(run),
        focusTarget(el("h2", "", turn.title)),
        el("p", "", turn.situation),
      ),
      el("ul", "term logs", ...turn.logs.map(logLine)),
      el("p", "mitre", `MITRE ATT&CK · ${turn.mitre.id} ${turn.mitre.name}`),
      el("div", "opts", ...turn.options.map(option)),
      el(
        "p",
        "keys",
        el("span", "", "Click an option or press A, B or C. "),
        "A choice is final.",
      ),
    ],
  };
}

// The debrief. results() and lessons() take plain data, so other screens can use them.

const chip = (turn, option) => el("span", "chip", `T${turn}: ${option}`);
const chips = (path) => [...path].map((option, i) => chip(i + 1, option));

function rankBox(rank) {
  const box = el("div", `rank ${RANK_COLOR[rank]}`, rank);
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", `Rank ${rank}`);
  return box;
}

/** The rank, the score, the points, how the score is computed and why the rank was lowered. `heading` is the score's element. */
const scoreHead = (result, heading, start) =>
  el(
    "div",
    "head",
    rankBox(result.rank),
    el(
      "div",
      "",
      heading,
      gain(result),
      el(
        "p",
        "dim",
        "The average of the four results below. S from 90, A from 75, B from 60.",
        start ? " The + and − show the change since the start." : "",
      ),
      result.rank_note ? el("p", "a", result.rank_note) : null,
    ),
  );

const scoreHeading = ({ score, rank }) =>
  el("h2", RANK_COLOR[rank], `FINAL SCORE ${score} / 100`);

const pathLine = (path) => el("p", "path", "YOUR PATH ", ...chips(path));

/** The four final results, higher is better. `start` is the starting meters, or null. */
function results(meters, start) {
  const result = (name) => {
    const value = goodness(name, meters[name]);
    const change = start ? value - goodness(name, start[name]) : 0;
    const fill = el("i", color(value));
    fill.style.width = `${value}%`;
    return el(
      "li",
      "",
      el("span", "", name === "exposure" ? "LOW EXPOSURE" : name.toUpperCase()),
      el("div", "track", fill),
      el("strong", "", `${value}`), // as text: el() skips the number 0
      change ? el("span", "", changeMark(change, change > 0)) : null,
    );
  };
  return el("ul", "fin", ...Object.keys(METERS).map(result));
}

const NO_LESSONS = {
  offline:
    "The lessons are not shown because this story was changed or removed after the run.",
  live: "The debrief of a live run is not saved.",
};

/** `debrief` is null for some saved runs. `mode` decides what is said about it. */
function lessons(debrief, mode) {
  const entry = ({ turn, title, option, text, lesson }) =>
    el(
      "li",
      "",
      chip(turn, option),
      el("div", "", el("p", "dim", title), el("h3", "", text), el("p", "", lesson)),
    );
  return el(
    "section",
    "less",
    el("p", "label g", "LESSONS FROM YOUR CHOICES"),
    debrief
      ? el("ol", "", ...debrief.lessons.map(entry))
      : el("p", "none", NO_LESSONS[mode]),
  );
}

/** "1 point", or "N points". */
export const count = (points) => `${points} point${Number(points) === 1 ? "" : "s"}`;

const gain = ({ points }) => el("p", "gain", `+${count(points)}`);

/** The medals and secrets that this run was the first to bring, or null for none. */
function won({ medals, secrets }) {
  if (!medals.length && !secrets.length) return null;
  const entry = (what, name, sign) =>
    el("li", "", sign, el("div", "", el("small", "", what), el("b", "", name)));
  const sign = ({ kind, id, name, url }) =>
    kind === "frame" ? hidden(avatar("★", null, { id, name })) : image("", url);
  return el(
    "ul",
    "won",
    ...medals.map(({ name, url }) => entry("Medal earned", name, image("", url))),
    ...secrets.map((secret) => entry("Secret unlocked", secret.name, sign(secret))),
  );
}

/** `start` is the starting meters, or null if this tab does not know them. */
export function debrief(run, start, message) {
  const { result } = run;
  return {
    title: "Post-incident debrief",
    content: [
      topBar(run.mode, "INCIDENT CLOSED", "POST-INCIDENT DEBRIEF"),
      runMessage(message, run),
      scoreHead(result, focusTarget(scoreHeading(result)), start),
      won(result),
      results(run.meters, start),
      lessons(result.debrief, run.mode),
      pathLine(run.path),
      el(
        "div",
        "acts",
        button("go", "start", sameKind(run), "Play again"),
        chooseStory("go alt"),
      ),
    ],
  };
}

/** What the status line reads out: the rank box comes before the focused heading. */
export function spokenResult({ result }) {
  const { score, rank, rank_note: note, points, medals, secrets } = result;
  const names = (things) => things.map(({ name }) => name).join(", ");
  return [
    `Incident closed. Score ${score}, rank ${rank}. ${count(points)} earned.`,
    note,
    medals.length && `Medal earned: ${names(medals)}.`,
    secrets.length && `Secret unlocked: ${names(secrets)}.`,
  ]
    .filter(Boolean)
    .join(" ");
}

// My runs and one saved run

const MY_RUNS = "INCIDENT COMMAND // MY RUNS";
const FINISHED_AT = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
  timeStyle: "short",
}); // in the computer's time zone

/** A live run has no story, and a removed story has no title. */
const runTitle = ({ mode, story }) =>
  mode === "live" ? "Live incident" : (story.title ?? story.id);

function runEntry(run) {
  const title = runTitle(run);
  const time = FINISHED_AT.format(new Date(run.finished_at));
  const when = el("time", "", time);
  when.dateTime = run.finished_at;
  return el(
    "li",
    "",
    rankBox(run.rank),
    el("p", "points", `${run.score} / 100`),
    el("h3", "", title),
    modeBadge(run.mode),
    el("div", "when", when, el("p", "chips", ...chips(run.path))),
    button("go alt", "open", { run: run.id }, "Open", el("span", "sr", ` ${title}, ${time}`)),
  );
}

export function myRuns(runs) {
  const list = [
    el("p", "dim", "Your finished runs, newest first."),
    el("ul", "", ...runs.map(runEntry)),
  ];
  const empty = el(
    "p",
    "dim",
    "You have no finished runs yet. Finish a run and it appears here.",
  );
  return {
    title: "My runs",
    page: "runs",
    content: [
      topBar(null, "STANDBY", MY_RUNS),
      el(
        "div",
        "runs",
        focusTarget(el("h2", "", "My runs")),
        ...(runs.length ? list : [empty]),
        el("div", "acts", button("go alt", "game", {}, "Back to the game"), mapButton()),
      ),
    ],
  };
}

// The leaderboard

const PODIUM = ["1st", "2nd", "3rd"];

/** The displayed medal beside a username. */
function pin({ name, url }) {
  const node = image("pin", url, `Medal: ${name}`);
  node.title = node.alt;
  return node;
}

/** The username and what stands next to it. `face` is the avatar, or null. */
const playerName = ({ username, medal, you }, face) =>
  el(
    "div",
    "player",
    face,
    el("span", "", username),
    medal && pin(medal),
    you ? el("span", "you", "You") : null,
  );

/** One place. `isLarge` is for the first three, where the score comes first. */
function placeEntry(entry, place, isLarge) {
  const score = el("span", "total", el("span", "sr", "Score "), `${entry.score}`);
  const face = avatar(entry.username, entry.picture, entry.frame);
  const title = el("span", "title", runTitle(entry));
  return el(
    "li",
    entry.you ? "me" : "",
    el("span", "place", place),
    rankBox(entry.rank),
    ...(isLarge
      ? [score, face, playerName(entry), title]
      : [playerName(entry, face), title, score]),
    modeBadge(entry.mode),
  );
}

/** `entries` are in order: the place is the position in the list. */
export function leaderboard(entries) {
  const large = PODIUM.length;
  const podium = entries
    .slice(0, large)
    .map((entry, i) => placeEntry(entry, PODIUM[i], true));
  const rows = entries
    .slice(large)
    .map((entry, i) => placeEntry(entry, `${large + 1 + i}`, false));
  const rowList = el("ol", "rows", ...rows);
  rowList.start = large + 1;
  const list = [
    el(
      "p",
      "dim",
      "The best run of each player. Equal scores: the earlier run is first.",
    ),
    el("ol", "podium", ...podium),
    rows.length ? rowList : null,
  ];
  const empty = el(
    "p",
    "dim",
    "No finished runs yet. Finish one and take first place.",
  );
  return {
    title: "Leaderboard",
    page: "leaderboard",
    content: [
      topBar(null, "STANDBY", "INCIDENT COMMAND // LEADERBOARD"),
      el(
        "div",
        "board",
        focusTarget(el("h2", "", "Leaderboard")),
        ...(entries.length ? list : [empty]),
      ),
    ],
  };
}

// The profile

const UPLOAD_TYPES = "image/png,image/jpeg,image/webp";

const tick = (isChosen) => (isChosen ? hidden(el("span", "tick", "✓")) : null);

/** A button that is chosen or not. `id` is what the server calls it. */
function choice(className, act, id, isChosen, ...children) {
  const node = button(className, act, { id }, ...children, tick(isChosen));
  node.setAttribute("aria-pressed", String(isChosen));
  return node;
}

function medalEntry(medal, shown) {
  const { id, name, url, rule, earned, progress } = medal;
  const goal = progress ? `${rule}: ${progress.done} of ${progress.goal}` : rule;
  const parts = [image("", url), el("b", "", name), el("small", "", goal)];
  const node = earned
    ? choice("medal", "medal", id, id === shown?.id, ...parts)
    : el("div", "medal locked", ...parts, el("span", "sr", "Not earned"));
  return el("li", "", node);
}

function pictureEntry({ id, name, url }, used) {
  const node = choice("pic", "picture", id, id === used?.id, image("", url));
  node.ariaLabel = node.title = name;
  return el("li", "", node);
}

const partHeading = (title, text) =>
  el("div", "sub", el("h2", "", title), el("p", "dim", text));

/** The picture in its frame, the name, the displayed medal and three numbers. */
function profileHead(profile, name) {
  const { username, picture, frame, medal, runs, best_score: best, medals } = profile;
  const stat = (label, value) =>
    el("div", "", el("dt", "", label), el("dd", "", `${value}`)); // el() skips the number 0
  const earned = medals.filter((medal) => medal.earned).length;
  const shown = medal
    ? [image("", medal.url), el("span", "", `Displaying: ${medal.name}`)]
    : ["No medal displayed"];
  return el(
    "div",
    "me1",
    avatar(username, picture, frame),
    el("div", "", name, el("p", "shown", ...shown)),
    el(
      "dl",
      "stats",
      stat(runs === 1 ? "run" : "runs", runs),
      stat("best score", best ?? "–"),
      stat("medals", `${earned} / ${medals.length}`),
    ),
  );
}

/**
 * `keep` is the control that keeps the focus after a change: "medal good",
 * "picture robot" or "upload". `message` says why an upload was not accepted.
 */
export function profile(profile, { keep, message } = {}) {
  const name = el("h2", "", profile.username);
  const file = el("input", "sr");
  Object.assign(file, { type: "file", accept: UPLOAD_TYPES });
  const hasUpload = profile.pictures.some(({ id }) => id === "upload");
  const choices = el(
    "div",
    "",
    partHeading(
      "Medals",
      "Choose one to show on the leaderboard. Press it again to show none.",
    ),
    el("ul", "meds", ...profile.medals.map((medal) => medalEntry(medal, profile.medal))),
    partHeading(
      "Picture",
      "Choose one, or upload your own. Press it again to show your first letter.",
    ),
    el("ul", "pics", ...profile.pictures.map((item) => pictureEntry(item, profile.picture))),
    el(
      "div",
      "up",
      el("label", "go upload", file, "Upload your own"),
      hasUpload ? button("go alt", "removeUpload", {}, "Remove my upload") : null,
      el("p", "", "PNG, JPEG or WebP, up to 10 MB. It is cropped to a square."),
    ),
  );
  const [act, id] = keep?.split(" ") ?? [];
  const kept =
    keep === "upload"
      ? file
      : choices.querySelector(`[data-act="${act}"][data-id="${id}"]`);
  if (kept) kept.dataset.focus = "";
  else focusTarget(name);
  return {
    title: "Profile",
    page: "profile",
    stays: Boolean(kept),
    content: [
      topBar(null, "STANDBY", "INCIDENT COMMAND // PROFILE"),
      message ? focusTarget(el("p", "say", message)) : null,
      profileHead(profile, name),
      choices,
    ],
  };
}

// The store

/** A price: the first press asks, and the second one buys. */
export function showPrice(node) {
  const { name, price } = node.dataset;
  node.dataset.act = "ask";
  node.replaceChildren(hidden(el("span", "coin")), price);
  node.ariaLabel = `Buy ${name} for ${count(price)}`;
}

/** After the first press. */
export function ask(node) {
  const { name, price } = node.dataset;
  node.dataset.act = "buy";
  node.textContent = `Buy for ${price}?`;
  node.ariaLabel = `Buy for ${price}? ${name}`;
}

function priceButton({ id, name, price, missing }) {
  const node = button("", "ask", { id, name, price });
  showPrice(node);
  node.disabled = missing > 0;
  return node;
}

/** For an owned item or an unlocked secret. A picture in use has no action. */
function wearButton({ id, kind, name, used }) {
  const node = button("", "wear", { id, kind }, used ? "✓ In use" : "Use");
  if (used && kind === "picture") delete node.dataset.act;
  node.ariaLabel = `Use ${name}`;
  node.setAttribute("aria-pressed", String(used));
  return node;
}

const LOCKED = { picture: "Secret picture", frame: "Secret frame" };

/**
 * `keep` is the ID of the item whose button keeps the focus. `message` says what happened
 * to a purchase.
 */
export function store(store, username, { keep, message } = {}) {
  /** A picture, or the player's own one in the frame. The name stands below it. */
  const look = ({ id, kind, name, url }) =>
    kind === "frame"
      ? hidden(avatar(username, store.picture, { id, name }))
      : el("span", "avatar", image("", url));
  const item = (item) => {
    const { name, owned, missing } = item;
    return el(
      "li",
      owned ? "own" : missing ? "poor" : "",
      look(item),
      el("h3", "", name),
      missing ? el("small", "", `${count(missing)} missing`) : null,
      owned ? wearButton(item) : priceButton(item),
    );
  };
  const secret = (secret) =>
    secret.id
      ? el(
          "li",
          "own",
          look(secret),
          el("h3", "", secret.name),
          el("small", "", secret.rule),
          wearButton(secret),
        )
      : el(
          "li",
          "",
          hidden(el("span", "unknown", "?")),
          el("h3", "", secret.name),
          el("small", "", LOCKED[secret.kind]),
        );
  const goods = (kind) =>
    el("ul", "goods", ...store.items.filter((item) => item.kind === kind).map(item));

  const pictures = partHeading("Pictures", "Threats and tools");
  const list = el(
    "div",
    "",
    pictures,
    goods("picture"),
    partHeading("Frames", "Around your picture, in the menu and on the leaderboard"),
    goods("frame"),
    partHeading("Not for sale", "Two secrets. Find them yourself."),
    el("ul", "goods", ...store.secrets.map(secret)),
  );
  const kept = keep && list.querySelector(`button[data-id="${keep}"]`);
  if (kept) kept.dataset.focus = "";
  else focusTarget(pictures.querySelector("h2"));
  return {
    title: "Store",
    page: "store",
    stays: Boolean(kept),
    content: [
      topBar(null, "STANDBY", "INCIDENT COMMAND // STORE"),
      message ? focusTarget(el("p", "say", message)) : null,
      el(
        "div",
        "balance",
        el(
          "strong",
          "",
          hidden(el("span", "coin")),
          `${store.balance}`, // as text: el() skips the number 0
          el("span", "sr", " points"),
        ),
        el(
          "p",
          "",
          "A live run earns its score in points. " +
            "An offline story pays only when you beat your best score in it.",
        ),
      ),
      list,
    ],
  };
}

const backToRuns = () =>
  el("div", "acts", button("go", "runs", {}, "Back to My runs"));

/** The debrief of a run opened from My runs: no changes and nothing to play. */
export function savedRun(run) {
  const { result } = run;
  return {
    title: "Saved run",
    page: "runs",
    content: [
      topBar(run.mode, "INCIDENT CLOSED", "POST-INCIDENT DEBRIEF"),
      focusTarget(el("h2", "saved", runTitle(run))),
      scoreHead(result, scoreHeading(result), null),
      won(result),
      results(run.meters, null),
      // The server may still have the lessons of a live run, but they are not saved.
      lessons(run.mode === "live" ? null : result.debrief, run.mode),
      pathLine(run.path),
      backToRuns(),
    ],
  };
}

/** The address of a run that is unknown, another user's or not finished. */
export function unavailable() {
  return {
    title: "Run not available",
    page: "runs",
    content: [
      topBar(null, "STANDBY", MY_RUNS),
      el(
        "div",
        "lost",
        focusTarget(el("h2", "", "This run is not available.")),
        backToRuns(),
      ),
    ],
  };
}

export function lost(run) {
  return {
    title: "Run not available",
    content: [
      topBar(run.mode, "STANDBY"),
      el(
        "div",
        "lost",
        focusTarget(el("h2", "", "THIS RUN IS NO LONGER AVAILABLE")),
        el(
          "p",
          "",
          "The server no longer has it, usually because it restarted. " +
            "You can start again from the first turn.",
        ),
        el(
          "div",
          "acts",
          button("go", "start", sameKind(run), "Start a new run"),
          chooseStory("go alt"),
        ),
      ),
    ],
  };
}

/**
 * Nothing to show but the message: the story list, a start or a page load failed.
 * `page` is the menu item of the page that failed, or nothing for the game. `doubt` is
 * what may have been lost. `mode` is that of the run.
 */
export function offline(page, doubt, mode = "offline") {
  return {
    title: "Can't reach the server",
    page,
    content: [topBar(mode, "STANDBY"), unreachable(doubt)],
  };
}

/** The end of `waits`: the request is answered, and the screen stays. */
export function enableMenu(game) {
  for (const node of game.querySelectorAll("nav button")) node.disabled = false;
}

/**
 * Put a screen on the page, under the menu if `user.username` is not null.
 * A message comes before the heading, so it gets the focus. A screen that `stays` is
 * a change of the one before it, so the page does not scroll.
 */
export function show(game, screen, moveFocus, user) {
  const win = el("div", screen.split ? "win split" : "win", ...screen.content);
  game.replaceChildren(win);
  if (user.username) game.prepend(menu(user, screen.page, Boolean(screen.waits)));
  document.title = `${screen.title} - Incident Command`;
  for (const fill of win.querySelectorAll("[data-width]")) {
    fill.getBoundingClientRect(); // draw the old width first, so the bar moves
    fill.style.width = fill.dataset.width;
  }
  if (moveFocus) {
    win.querySelector("[data-focus]").focus({ preventScroll: true });
    const { top } = win.getBoundingClientRect();
    if (top < 0 && !screen.stays) scrollBy(0, top - 12);
  }
}
