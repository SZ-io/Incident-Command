// Builds each screen from data. Every text goes through el(), which uses textContent.
// Buttons carry data-act (and data-option or data-story); app.js handles the clicks.

const METERS = {
  uptime: "How much of the service stays available. Higher is better.",
  exposure: "How much data or access the attacker gets. Lower is better.",
  evidence: "How much proof is preserved. Higher is better.",
  speed: "How quickly the incident is contained. Higher is better.",
};
const LEVEL_COLOR = { CRIT: "r", ALERT: "a", WARN: "a" };
const RANK_COLOR = { S: "g", A: "g", B: "a", C: "r" };

/** An element with a class and children. Strings become plain text, never HTML. */
function el(tag, className, ...children) {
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
function focusTarget(node) {
  node.tabIndex = -1;
  node.dataset.focus = "";
  return node;
}

function topBar(mode, ...right) {
  const badge = el("span", "badge", mode === "live" ? "LIVE AI" : "OFFLINE");
  return el(
    "header",
    "bar",
    el("h1", "", "INCIDENT COMMAND // WAR ROOM"),
    el("span", "", badge, ...right),
  );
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

function meter(name, run, previous) {
  const value = run.meters[name];
  const moved = movement(name, run, previous);
  const note = el(
    "small",
    "",
    el("span", "", name === "exposure" ? "lower is better" : "higher is better"),
  );
  if (moved) {
    const sign = moved.change > 0 ? "+" : "−";
    note.append(
      el(
        "b",
        moved.better ? "g" : "r",
        `${sign}${Math.abs(moved.change)}`,
        el("span", "sr", moved.better ? " better" : " worse"),
      ),
    );
  }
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

const alreadyCounted = (finished) =>
  focusTarget(
    el(
      "p",
      "say",
      "That choice was already counted.",
      finished ? "" : " This is the current turn.",
    ),
  );

const unreachable = (afterChoice) =>
  focusTarget(
    el(
      "div",
      "say",
      el(
        "p",
        "",
        "Can't reach the server.",
        afterChoice ? " Your choice may not have been counted." : "",
      ),
      button("go", "retry", {}, "Try again"),
    ),
  );

/** `message` is "counted", "unreachable" or nothing. */
function runMessage(message, run) {
  if (message === "counted") return alreadyCounted(run.status === "finished");
  if (message === "unreachable") return unreachable(true);
  return null;
}

// Screens. Each returns the page title and the content.

export function picker(stories) {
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
      topBar("offline", "STANDBY"),
      el(
        "div",
        "pick",
        focusTarget(el("h2", "", "Choose an incident")),
        el("ul", "", ...stories.map(story)),
        el(
          "div",
          "brief",
          el("p", "label g", "WHAT YOU ARE SCORED ON"),
          el("dl", "", ...about),
        ),
      ),
    ],
  };
}

function logLine(line) {
  const parts = line.match(/^(\[[^\]]*\]) ([A-Z]+) (\S+: .*)$/);
  if (!parts) return el("li", "", line);
  const [, time, level, text] = parts;
  return el("li", "", el("span", LEVEL_COLOR[level] ?? "b", `${time} ${level}`), ` ${text}`);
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
      topBar(
        run.mode,
        el("span", "", `TURN 0${turn.number} / 03 `, el("span", "r", "SEV-1 ACTIVE")),
      ),
      runMessage(message, run),
      meters(run, previous),
      chosenLine(run, previous),
      el(
        "section",
        "sit",
        el("p", "label a", `▶ SITREP // ${run.story.title.toUpperCase()}`),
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

/** The end of a run, until #13 builds the debrief. */
export function end(run, previous, message) {
  const { score, rank } = run.result;
  return {
    title: "Incident closed",
    content: [
      topBar(run.mode, "INCIDENT CLOSED"),
      runMessage(message, run),
      meters(run, previous),
      chosenLine(run, previous),
      el(
        "div",
        "head",
        focusTarget(
          el("h2", RANK_COLOR[rank], `Final score ${score} / 100 · Rank ${rank}`),
        ),
      ),
      el(
        "div",
        "acts",
        button("go", "start", { story: run.story.id }, "Play again"),
        button("go alt", "home", {}, "Choose a story"),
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
          button("go", "start", { story: run.story.id }, "Start a new run"),
          button("go alt", "home", {}, "Choose a story"),
        ),
      ),
    ],
  };
}

/** Nothing to show but the message: the story list, a start or a page load failed. */
export function offline() {
  return {
    title: "Can't reach the server",
    content: [topBar("offline", "STANDBY"), unreachable(false)],
  };
}

/** Put a screen on the page. A message comes before the heading, so it gets the focus. */
export function show(game, screen, moveFocus) {
  const win = el("div", "win", ...screen.content);
  game.replaceChildren(win);
  document.title = `${screen.title} - Incident Command`;
  for (const fill of win.querySelectorAll("[data-width]")) {
    fill.getBoundingClientRect(); // draw the old width first, so the bar moves
    fill.style.width = fill.dataset.width;
  }
  if (moveFocus) {
    win.querySelector("[data-focus]").focus({ preventScroll: true });
    const { top } = win.getBoundingClientRect();
    if (top < 0) scrollBy(0, top - 12);
  }
}
