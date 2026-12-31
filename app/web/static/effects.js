// Sounds, the mute setting, and the animations of rare unlocks. The server sends the name,
// the rule and the drawing of an unlock. An effect here is named after how it moves.

import { avatar, el, hidden, image } from "./screens.js";

// The sounds. To change one, change its values here.
// A tone: [Hz, start in seconds, length in seconds, wave, loudness, Hz at its end].
// A hit, which is a short dull noise: [start in seconds, loudness].

const VOLUME = 0.5; // of everything

/** Tones of the same kind, `gap` seconds apart. */
const row = (notes, at, gap, ...kind) =>
  notes.map((hz, i) => [hz, at + i * gap, ...kind]);

const SOUNDS = {
  start: {
    tones: [
      [196, 0, 0.18, "triangle", 0.12],
      [294, 0.18, 0.35, "triangle", 0.12],
    ],
  },
  choice: { tones: [[660, 0, 0.07, "triangle", 0.1]] },
  medal: {
    tones: [
      [523, 0, 0.3, "sine", 0.1],
      [784, 0.15, 0.3, "sine", 0.1],
    ],
  },
  still: { tones: [[660, 0, 0.4, "sine", 0.12]] }, // every rare unlock, with reduced motion
  burst: {
    tones: [
      [180, 0, 0.65, "sawtooth", 0.05, 900],
      ...row([523, 659, 784, 1047, 1319], 0.66, 0.09, 0.9, "triangle", 0.12),
      ...row([523, 784, 1047], 1.2, 0, 1.6, "sine", 0.09),
    ],
  },
  stack: {
    tones: row([392, 494, 587, 784], 1.95, 0.1, 0.9, "triangle", 0.12),
    hits: [
      [0.35, 0.3],
      [0.68, 0.3],
      [1, 0.3],
    ],
  },
  impact: {
    tones: [
      ...row([330, 311, 294], 1.7, 0.24, 0.28, "triangle", 0.13),
      [262, 2.42, 0.9, "triangle", 0.13],
    ],
    hits: [
      [0.42, 0.25],
      [1.2, 0.8],
    ],
  },
  flicker: {
    tones: [
      ...row([120, 120, 120], 0, 0.7, 0.14, "sine", 0.12, 80),
      // Three low notes, each with the one an octave below.
      ...row([196, 196], 1.88, 0.24, 0.2, "triangle", 0.16),
      ...row([98, 98], 1.88, 0.24, 0.2, "sine", 0.12),
      [147, 2.36, 1, "triangle", 0.16],
      [73.5, 2.36, 1, "sine", 0.12],
    ],
  },
  ring: {
    tones: [
      ...row([131, 196, 262, 330, 392, 523], 0.1, 0.22, 2.2, "sine", 0.08),
      ...row([523, 659, 784], 1.5, 0, 2.2, "triangle", 0.08),
    ],
  },
};
const LATE_MS = 300; // a sound that cannot play by then is dropped
const SILENT = 0.0001; // a ramp cannot reach 0

// The mute setting. It is for this browser, and holds nothing about the player.

const MUTED = "incident-command-muted";
let muted = false;
try {
  muted = localStorage.getItem(MUTED) === "yes";
} catch {} // storage is blocked: the setting lasts until the page is closed

export const isMuted = () => muted;

/** Turns all sounds off or on, and returns whether they are off now. */
export function toggleMuted() {
  muted = !muted;
  try {
    localStorage.setItem(MUTED, muted ? "yes" : "no");
  } catch {}
  try {
    if (muted) for (const stop of [...playing]) stop();
    if (audio) audio.volume.gain.value = muted ? 0 : VOLUME;
  } catch {}
  return muted;
}

// Playing a sound. Nothing here may ever stop the game, so every problem is ignored.

let audio = null; // made by the first sound, which always follows a click or a key
const playing = new Set(); // what stops each sound that has begun

/** Every sound and its echo go through one volume. */
function openAudio() {
  const context = new AudioContext();
  const [volume, input, echo] = [1, 2, 3].map(() => context.createGain());
  const delay = context.createDelay();
  volume.gain.value = VOLUME;
  delay.delayTime.value = 0.19;
  echo.gain.value = 0.28;
  volume.connect(context.destination);
  input.connect(volume);
  input.connect(delay).connect(echo).connect(delay);
  echo.connect(volume);
  return { context, volume, input };
}

function addTone(context, target, now, [hz, at, length, wave, loudness, last = hz]) {
  const [tone, gain] = [context.createOscillator(), context.createGain()];
  const [start, end] = [now + at, now + at + length];
  tone.type = wave;
  tone.frequency.setValueAtTime(hz, start);
  tone.frequency.exponentialRampToValueAtTime(last, end);
  gain.gain.setValueAtTime(SILENT, start);
  gain.gain.exponentialRampToValueAtTime(loudness, start + 0.012);
  gain.gain.exponentialRampToValueAtTime(SILENT, end);
  tone.connect(gain).connect(target);
  tone.start(start);
  tone.stop(end + 0.02);
}

function addHit(context, target, now, [at, loudness]) {
  const length = Math.floor(context.sampleRate * 0.3);
  const buffer = context.createBuffer(1, length, context.sampleRate);
  const samples = buffer.getChannelData(0);
  for (let i = 0; i < length; i++) {
    samples[i] = (Math.random() * 2 - 1) * (1 - i / length) ** 4;
  }
  const [noise, gain] = [context.createBufferSource(), context.createGain()];
  const filter = context.createBiquadFilter();
  noise.buffer = buffer;
  filter.frequency.value = 900;
  gain.gain.value = loudness;
  noise.connect(filter).connect(gain).connect(target);
  noise.start(now + at);
  addTone(context, target, now, [95, at, 0.4, "sine", 0.4, 38]);
}

/** Plays one of SOUNDS. Returns what stops it. */
export function sound(name) {
  const { tones, hits = [] } = SOUNDS[name] ?? SOUNDS.still;
  const askedAt = performance.now();
  let stopped = muted;
  let own; // the volume of this sound only

  function stop() {
    stopped = true;
    playing.delete(stop);
    if (!own) return;
    const { currentTime } = audio.context;
    own.gain.setTargetAtTime(0, currentTime, 0.02);
    setTimeout(() => own.disconnect(), 200);
  }

  function begin() {
    if (stopped || performance.now() - askedAt > LATE_MS) return;
    const { context, input } = audio;
    own = context.createGain();
    own.connect(input);
    playing.add(stop);
    const now = context.currentTime;
    for (const tone of tones) addTone(context, own, now, tone);
    for (const hit of hits) addHit(context, own, now, hit);
    const ends = [...tones.map(([, at, length]) => at + length), 0.5];
    setTimeout(() => playing.delete(stop), Math.max(...ends) * 1000);
  }

  if (muted) return stop;
  try {
    audio ??= openAudio();
    if (audio.context.state === "running") begin();
    else audio.context.resume().then(begin).catch(() => {});
  } catch {}
  return () => {
    try {
      stop();
    } catch {}
  };
}

// The animations. Times are in milliseconds from the start of each. At most three flashes
// in any second: one white flash each, or three times light in `flicker`.

const LENGTH_MS = 3400;
const PAUSE_MS = 500; // a click or Escape is ignored, so a double click skips nothing
const EASING = "cubic-bezier(.2,.8,.2,1)";
const TILT = "rotate(-11deg)"; // of the stamp
const SPARK_MS = 1000 / 60; // one step of the sparks, on every screen

/** What an effect can do with its card. */
function stageOf(card) {
  const animate = (parts, frames, options) => {
    for (const node of card.querySelectorAll(parts)) {
      node.animate(frames, { fill: "both", easing: EASING, ...options });
    }
  };
  return {
    card,
    animate,
    wave: (delay) =>
      animate(
        ".fx-wave",
        [
          { transform: "scale(.6)", opacity: 1 },
          { transform: "scale(4.5)", opacity: 0 },
        ],
        { duration: 900, delay, fill: "forwards" }, // not shown before it starts
      ),
    flash: (delay) =>
      animate(
        ".fx-flash",
        [{ opacity: 0 }, { opacity: 0.55, offset: 0.15 }, { opacity: 0 }],
        { duration: 380, delay },
      ),
    shake: (delay) =>
      animate(
        ".fx-in",
        [0, -14, 12, -9, 7, -4, 0].map((x) => ({
          transform: `translate(${x}px,${x / 3}px)`,
        })),
        { duration: 420, delay, easing: "linear" },
      ),
    /** The words below the picture. */
    words: (delay) =>
      animate(
        ".fx-words",
        [
          { opacity: 0, transform: "translateY(22px)" },
          { opacity: 1, transform: "none" },
        ],
        { duration: 500, delay },
      ),
    sparks: (colors, delay, options) => sparks(card, colors, delay, options),
  };
}

/** Small pieces that fly out of the picture. `up` and `pull` are the way they fall. */
function sparks(card, colors, delay, { count = 130, up = 0, pull = 0.13, speed = 9 } = {}) {
  const canvas = card.querySelector("canvas");
  const context = canvas.getContext("2d");
  const [width, height] = [canvas.clientWidth, canvas.clientHeight];
  Object.assign(canvas, { width, height });
  // Where the picture stands. Its box may be moving, but not the one around it.
  const { offsetTop, offsetHeight } = card.querySelector(".fx-pic");
  const middle = card.querySelector(".fx-in").offsetTop + offsetTop + offsetHeight / 2;
  const pieces = Array.from({ length: count }, () => {
    const angle = Math.random() * 2 * Math.PI;
    const force = speed * (0.25 + Math.random());
    return {
      x: width / 2,
      y: middle,
      dx: Math.cos(angle) * force,
      dy: Math.sin(angle) * force - up,
      size: 2 + Math.random() * 4,
      color: colors[Math.floor(Math.random() * colors.length)],
      left: 60 + Math.random() * 80, // steps
      turn: Math.random() * 6,
    };
  });
  const step = (piece) => {
    piece.left--;
    piece.x += piece.dx;
    piece.y += piece.dy;
    piece.dx *= 0.975;
    piece.dy = piece.dy * 0.975 + pull;
    piece.turn += 0.15;
  };
  const draw = ({ x, y, size, color, left, turn }) => {
    context.save();
    context.globalAlpha = Math.min(1, left / 35);
    context.fillStyle = color;
    context.translate(x, y);
    context.rotate(turn);
    context.fillRect(-size, -size / 2, size * 2, size * (0.4 + Math.abs(Math.sin(turn))));
    context.restore();
  };
  let next = performance.now() + delay;
  const frame = (now) => {
    if (!canvas.isConnected) return;
    for (; next <= now; next += SPARK_MS) pieces.forEach(step);
    context.clearRect(0, 0, width, height);
    const flying = pieces.filter(({ left }) => left > 0);
    flying.forEach(draw);
    if (flying.length) requestAnimationFrame(frame);
  };
  setTimeout(() => requestAnimationFrame(frame), delay);
}

const EFFECTS = {
  burst({ animate, wave, flash, sparks, words }) {
    animate(
      ".fx-pic",
      [
        { transform: "scale(0) rotate(-200deg)" },
        { transform: "scale(1.25) rotate(12deg)", offset: 0.75 },
        { transform: "none" },
      ],
      { duration: 900 },
    );
    wave(650);
    flash(650);
    const colors = ["#ffb020", "#39ff88", "#fff", "#ffe28a"];
    sparks(colors, 660, { count: 220, up: 5, speed: 13 });
    words(900);
  },

  stack({ card, animate, wave, flash, sparks, words }) {
    const from = [
      "translate(-560px,-40px) rotate(-70deg)",
      "translate(560px,-40px) rotate(70deg)",
      "translate(0,-420px) rotate(40deg)",
    ];
    const tilt = [-7, 5, -1];
    card.querySelectorAll(".fx-file").forEach((file, i) => {
      const lies = `translateY(${10 - i * 12}px) rotate(${tilt[i]}deg)`;
      file.animate(
        [
          { transform: from[i] },
          { transform: lies, offset: 0.35 },
          { transform: lies, opacity: 1, offset: 0.8 },
          { transform: "scale(.2) rotate(180deg)", opacity: 0 },
        ],
        { duration: 2000 - i * 330, delay: i * 330, fill: "both", easing: EASING },
      );
    });
    animate(
      ".fx-face",
      [
        { transform: "scale(0)", opacity: 0 },
        { transform: "scale(1.2)", opacity: 1, offset: 0.7 },
        { transform: "none", opacity: 1 },
      ],
      { duration: 600, delay: 1850 },
    );
    wave(1950);
    flash(1950);
    sparks(["#4db8ff", "#bfe6ff", "#fff"], 1950);
    words(2150);
  },

  impact({ animate, wave, flash, shake, sparks, words }) {
    animate(
      ".fx-pic",
      [
        { transform: "translateY(-70vh) rotate(-30deg)" },
        { transform: "none", offset: 0.6 },
        { transform: "translateY(-26px) rotate(5deg)", offset: 0.78 },
        { transform: "none" },
      ],
      { duration: 700 },
    );
    animate(
      ".fx-stamp",
      [
        { transform: `${TILT} scale(6)`, opacity: 0 },
        { transform: `${TILT} scale(1)`, opacity: 1 },
      ],
      { duration: 220, delay: 1000, easing: "ease-in" },
    );
    animate(
      ".fx-stamp",
      [
        { transform: TILT, opacity: 1 },
        { transform: "rotate(-18deg) translateY(100vh)", opacity: 1 },
      ],
      { duration: 600, delay: 2000, easing: "ease-in", fill: "forwards" },
    );
    shake(1210);
    wave(1200);
    flash(1200);
    sparks(["#ff5a5a", "#8a2020", "#ffd0d0"], 1210, { count: 90 });
    words(2200);
  },

  /** No white flash: the light has just gone on for the third time. */
  flicker({ animate, wave, shake, sparks, words }) {
    animate(
      ".fx-dark",
      [
        { opacity: 1 },
        { opacity: 1, offset: 0.3 },
        { opacity: 0.35, offset: 0.32 },
        { opacity: 1, offset: 0.36 },
        { opacity: 1, offset: 0.6 },
        { opacity: 0.3, offset: 0.62 },
        { opacity: 1, offset: 0.66 },
        { opacity: 1, offset: 0.8 },
        { opacity: 0, offset: 0.82 },
        { opacity: 0 },
      ],
      { duration: 2300, easing: "linear" },
    );
    animate(
      ".fx-pic",
      [
        { transform: "scale(.6)" },
        { transform: "scale(.8)", offset: 0.75 },
        { transform: "scale(1.35)", offset: 0.84 },
        { transform: "none" },
      ],
      { duration: 2400 },
    );
    wave(1880);
    shake(1880);
    sparks(["#ff3b3b", "#ffb020", "#5a1010"], 1880, { count: 120, speed: 11 });
    words(2100);
  },

  ring({ animate, wave, flash, sparks, words }) {
    animate(
      ".fx-face",
      [
        { filter: "brightness(.1)" },
        { filter: "brightness(.1)", offset: 0.6 },
        { filter: "brightness(2)", offset: 0.8 },
        { filter: "none" },
      ],
      { duration: 2000 },
    );
    animate(
      ".fx-halo",
      [
        { transform: "scale(4) rotate(0)", opacity: 0 },
        { transform: "scale(1) rotate(420deg)", opacity: 1 },
      ],
      { duration: 1500 },
    );
    animate(
      ".fx-halo",
      [{ transform: "rotate(60deg)" }, { transform: "rotate(420deg)" }],
      { duration: 7000, delay: 1500, easing: "linear", fill: "none" },
    );
    wave(1450);
    flash(1450);
    sparks(["#ffd76a", "#fff3b0", "#ffb020"], 1450, { count: 200, pull: -0.03, speed: 7 });
    words(1700);
  },
};

const isCalm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** One unlock. A frame stands around the player's own picture, or first letter. */
function cardOf({ effect, kind, name, rule, url }, { username, picture }, still) {
  const face = kind === "frame" ? avatar(username, picture, null) : image("", url);
  face.classList.add("fx-face");
  const files = !still && effect === "stack" ? [1, 2, 3] : [];
  const pic = el(
    "div",
    kind === "medal" ? "fx-pic" : "fx-pic fx-round",
    face,
    still ? null : el("div", "fx-wave"),
    kind === "frame" ? el("div", "fx-halo") : null,
    ...files.map(() => el("div", "fx-file")),
  );
  const what = kind === "medal" ? "Rare medal earned" : "Secret unlocked";
  const words = [
    el("span", "fx-words", what),
    el("b", "fx-words", name),
    el("small", "fx-words", rule),
  ];
  const card = el("div", `fx-card fx-${effect}`, el("div", "fx-rays"));
  card.append(el("div", "fx-in", pic, ...words));
  if (still) return card;
  card.append(el("canvas", ""), el("div", "fx-flash"));
  if (effect === "impact") card.append(el("div", "fx-stamp", name));
  if (effect === "flicker") card.append(el("div", "fx-dark"));
  return card;
}

let stopAll = () => {};

/** Ends all animations and their sound. */
export const stop = () => stopAll();

/**
 * Shows one unlock after another over the page. The debrief below keeps the focus and
 * stays readable for screen readers, so the layer is hidden from them.
 */
export function play(unlocks, user) {
  stop();
  const layer = hidden(el("div", "fx-layer"));
  const focused = document.activeElement;
  const listeners = new AbortController();
  const waiting = [...unlocks];
  let timer, silence, shownAt;

  function next() {
    clearTimeout(timer);
    silence?.();
    const unlock = waiting.shift();
    if (!unlock) return stop();
    const still = isCalm();
    const card = cardOf(unlock, user, still);
    layer.replaceChildren(card);
    shownAt = performance.now();
    timer = setTimeout(next, LENGTH_MS);
    silence = sound(still ? "still" : unlock.effect);
    if (!still) EFFECTS[unlock.effect]?.(stageOf(card));
  }

  function skip() {
    if (performance.now() - shownAt >= PAUSE_MS) next();
  }

  stopAll = () => {
    stopAll = () => {};
    clearTimeout(timer);
    silence?.();
    listeners.abort();
    layer.remove();
  };

  const { signal } = listeners;
  layer.addEventListener("mousedown", (event) => event.preventDefault()); // keeps the focus
  layer.addEventListener("click", skip);
  addEventListener(
    "keydown",
    ({ key, repeat }) => {
      if (key === "Escape" && !repeat) skip();
      if (key === "Tab") stop(); // the focus moves to a button that must be visible
    },
    { signal },
  );
  // Also without Tab, for example from a screen reader. Coming back to the window is no move.
  document.addEventListener("focusin", ({ target }) => target !== focused && stop(), {
    signal,
  });
  document.body.append(layer);
  next();
}
