// The story map: a tree of 27 endings for each story. The server sends only what the player
// has reached, so everything else is "not found yet" here, and there is nothing to hide.

import { el, focusTarget, hidden, image, SVG, topBar } from "./screens.js";

const LETTERS = ["A", "B", "C"];
const RANKS = ["S", "A", "B", "C"];
const ENDINGS = 27; // three choices, three times
const PICTURES = {
  "cicd-token-leak": "stolen-key",
  "mailbox-takeover": "phishing",
  "ransomware-clinic": "malware",
};
const FADE_MS = 400; // each found ending, one after another
const NEXT_MS = 40;

const pictureOf = ({ id }) => `/static/pictures/${PICTURES[id] ?? "radar"}.svg`;

/** Every point under this one, by its path: "A" to "CCC", each before its own points. */
const pointsFrom = (path) =>
  path.length === 3
    ? []
    : LETTERS.flatMap((letter) => [path + letter, ...pointsFrom(path + letter)]);
const POINTS = pointsFrom("");

/** What the player knows of one story, by path. */
function known({ situations, endings }) {
  const all = [...situations, ...endings];
  return new Map(all.map((point) => [point.path, point]));
}

/** A button of the map. It has no data-act, so app.js never sends anything for it. */
function plainButton(className, ...children) {
  const node = el("button", className, ...children);
  node.type = "button";
  return node;
}

function pointButton(path, point) {
  const letters = [...path].join(", ");
  const isEnding = path.length === 3;
  const what = isEnding ? "Ending" : "Situation";
  const state = !point
    ? "not found yet"
    : isEnding
      ? `rank ${point.rank}, score ${point.score}`
      : point.title;
  const words = isEnding ? (point?.rank ?? "?") : path.at(-1);
  const kind = isEnding ? "map-end" : "map-sit";
  const look = !point ? "" : isEnding ? ` map-found map-${point.rank}` : " map-found";
  const node = plainButton(kind + look, words);
  node.dataset.point = path;
  node.ariaLabel = `${what} ${letters}: ${state}`;
  return node;
}

/** One branch for each first choice: its situation, and three situations with endings. */
function tree(story, points) {
  const point = (path) => pointButton(path, points.get(path));
  const branch = (first) =>
    el(
      "div",
      "map-way",
      point(first),
      ...LETTERS.flatMap((letter) => {
        const second = first + letter;
        const ends = LETTERS.map((third) => point(second + third));
        return [point(second), el("div", "map-ends", ...ends)];
      }),
    );
  return el(
    "div",
    "map-tree",
    el("div", "map-core", image("", pictureOf(story))),
    ...LETTERS.map(branch),
  );
}

/** "N / 27 endings", and how many of each rank. */
function counts(endings) {
  const ofRank = (rank) => endings.filter((ending) => ending.rank === rank).length;
  return el(
    "div",
    "map-stat",
    el("p", "map-count", el("b", "", `${endings.length}`), ` / ${ENDINGS} endings`),
    el(
      "p",
      "map-ranks",
      ...RANKS.map((rank) =>
        el(
          "span",
          `map-${rank}`,
          el("span", "sr", "Rank "),
          el("b", "", rank),
          ` ${ofRank(rank)}`,
        ),
      ),
    ),
  );
}

/** The lines of the tree, from the real positions of the points. `lit` is a path or "". */
function drawLines(box, points, lit) {
  const svg = box.querySelector(".map-lines");
  const from = svg.getBoundingClientRect();
  const place = (path) => {
    const node = box.querySelector(path ? `[data-point="${path}"]` : ".map-core");
    const { left, right, top, height } = node.getBoundingClientRect();
    const [start, end] = [left - from.left, right - from.left];
    return { start, end, y: top - from.top + height / 2 };
  };
  const lines = POINTS
    // One line reaches all three endings of a situation.
    .filter((path) => path.length < 3 || path.endsWith("A"))
    .map((path) => {
      const before = path.slice(0, -1);
      const isLast = path.length === 3;
      const isLit = isLast
        ? lit.length === 3 && lit.startsWith(before)
        : lit.startsWith(path);
      const isFound = points.has(isLast ? before : path);
      const [a, b] = [place(before), place(path)];
      const bend = (b.start - a.end) / 2;
      const line = document.createElementNS(SVG, "path");
      line.setAttribute("class", isLit ? "map-lit" : isFound ? "map-known" : "");
      line.setAttribute(
        "d",
        `M${a.end} ${a.y}C${a.end + bend} ${a.y} ${b.start - bend} ${b.y} ${b.start} ${b.y}`,
      );
      return { line, order: isLit ? 2 : isFound ? 1 : 0 };
    })
    .sort((one, other) => one.order - other.order); // the lit ones are on top
  svg.replaceChildren(...lines.map(({ line }) => line));
}

function fadeIn(box) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  box.querySelectorAll(".map-end.map-found").forEach((node, i) => {
    const timing = { duration: FADE_MS, delay: i * NEXT_MS, fill: "backwards" };
    node.animate([{ opacity: 0 }, { opacity: 1 }], timing);
  });
}

/** What the window says. An unknown point always gets the same words. */
function details(path, points) {
  const point = points.get(path);
  if (!point) {
    return ["Not found yet", el("p", "dim", "Play again and choose differently.")];
  }
  const title =
    path.length === 3 ? `Rank ${point.rank}, score ${point.score}` : point.title;
  const step = (letter, i) => {
    const { option } = points.get(path.slice(0, i + 1));
    return el("li", "", el("b", "", letter), el("span", "", option));
  };
  return [title, el("ol", "", ...[...path].map(step))];
}

/** The screen. `stories` are those of the server's answer, in its order. */
export function storyMap({ stories }) {
  let points; // of the story on screen
  let box;
  let open = ""; // the path of the point with the window

  const pop = el("div", "map-pop");
  pop.hidden = true;
  pop.setAttribute("role", "dialog");
  pop.ariaLabel = "Details";
  const hub = el("div", "map-hub");
  const nodeOf = (path) => box.querySelector(`[data-point="${path}"]`);

  function drawAgain() {
    if (!hub.isConnected) return;
    drawLines(box, points, points.has(open) ? open : "");
    if (open) placeWindow();
  }

  /** Below its point, inside the width of the map. */
  function placeWindow() {
    const around = hub.getBoundingClientRect();
    const at = nodeOf(open).getBoundingClientRect();
    const middle = at.left - around.left + at.width / 2;
    const most = around.width - pop.offsetWidth - 8;
    const left = Math.max(8, Math.min(most, middle - pop.offsetWidth / 2));
    pop.style.left = `${left}px`;
    pop.style.top = `${at.bottom - around.top + 12}px`;
  }

  function closeWindow() {
    if (!open) return;
    nodeOf(open).classList.remove("map-open");
    open = "";
    pop.hidden = true;
    drawAgain();
  }

  function openWindow(path) {
    closeWindow();
    open = path;
    const [title, content] = details(path, points);
    const heading = el("h3", "", title);
    heading.tabIndex = -1;
    const close = plainButton("map-close", "×");
    close.ariaLabel = "Close";
    const rank = path.length === 3 && points.get(path)?.rank;
    pop.className = rank ? `map-pop map-${rank}` : "map-pop";
    pop.replaceChildren(heading, content, close);
    pop.hidden = false;
    nodeOf(path).classList.add("map-open");
    drawAgain();
    heading.focus({ preventScroll: true });
    pop.scrollIntoView({ block: "nearest" });
  }

  /** For Escape and "×": the focus was in the window. */
  function closeAndReturn() {
    const node = nodeOf(open);
    closeWindow();
    node.focus();
  }

  const tabs = stories.map((story) => {
    const found = story.endings.length;
    const bar = el("i", "");
    bar.style.setProperty("--p", `${(found / ENDINGS) * 100}%`);
    const progress = el("span", "sr", ` ${found} of ${ENDINGS} endings found`);
    const picture = image("", pictureOf(story));
    const node = plainButton("", picture, el("b", "", story.title, progress), bar);
    node.addEventListener("click", () => showStory(story));
    return node;
  });

  function showStory(story) {
    closeWindow();
    points = known(story);
    tabs.forEach((tab, i) => {
      tab.setAttribute("aria-pressed", String(stories[i] === story));
    });
    const lines = document.createElementNS(SVG, "svg");
    lines.setAttribute("class", "map-lines");
    const letters = LETTERS.map((letter) => el("span", "", letter));
    box = el(
      "div",
      "map-box",
      hidden(lines),
      hidden(el("div", "map-cols", el("div", "map-abc", ...letters))),
      tree(story, points),
    );
    hub.replaceChildren(counts(story.endings), box, pop);
    drawAgain();
    fadeIn(box);
  }

  // These end themselves once another screen is shown.
  const ended = new AbortController();
  const size = new ResizeObserver(drawAgain);
  size.observe(hub);
  document.fonts.ready.then(drawAgain);
  const listen = (type, act) =>
    document.addEventListener(
      type,
      (event) => {
        if (hub.isConnected) return act(event);
        ended.abort();
        size.disconnect();
      },
      { signal: ended.signal },
    );
  listen("click", ({ target }) => {
    const path = target.closest("[data-point]")?.dataset.point;
    if (path) return path === open ? closeWindow() : openWindow(path);
    if (target.closest(".map-close")) return closeAndReturn();
    if (!target.closest(".map-pop")) closeWindow();
  });
  listen("keydown", ({ key }) => {
    if (key === "Escape" && open) closeAndReturn();
  });

  showStory(stories[0]);
  const choice = el("div", "map-stories", ...tabs);
  choice.setAttribute("role", "group");
  choice.ariaLabel = "Story";
  return {
    title: "Story map",
    page: "runs",
    content: [
      topBar(null, "STANDBY", "INCIDENT COMMAND // STORY MAP"),
      el(
        "div",
        "map-page",
        focusTarget(el("h2", "", "Story map")),
        el("p", "dim", "Click any point for details."),
        choice,
        hub,
      ),
    ],
  };
}
