// specone prompt-suggestion mod (NEXT-SUGGEST-AC05): when a main-loop reply
// ends with `Next: `<command>``, offer that command as the prompt suggestion.
// Uses only the Claude Code mods API: no import, no package.

// The last non-empty line is `Next: ` and one code span (same source in Python re).
const NEXT_LINE = /(?:^|\n)Next: `([^`\n]+)`\s*$/;

let pending = null;

async function suggestionsOff($) {
  const env = await $.env.get("CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION");
  if (env !== undefined) return env === "false" || env === "0";
  const settings = await $.settings.read();
  return Boolean(settings) && settings.promptSuggestionEnabled === false;
}

async function onTurnComplete($, e) {
  pending = null;
  if (e.reason !== "answer" || e.isAborted) return;
  const surfaces = await $.session.surfaces();
  if (!surfaces.includes("terminal")) return;
  if (await suggestionsOff($)) return;
  const match = NEXT_LINE.exec(e.answer || "");
  if (!match) return;
  pending = match[1];
}

export function register(on) {
  on("turn.complete", async ($, e, next) => {
    if (e.agentId !== undefined) return next(e);
    try {
      await onTurnComplete($, e);
    } catch {
      pending = null;
    }
    const result = await next(e);
    try {
      if (pending !== null) void $.prompt.suggest({ text: pending }).catch(() => {});
    } catch {
      // the suggestion is optional; the turn already passed on unchanged
    }
    return result;
  });

  on("prompt.suggest", async ($, e, next) => {
    let text = null;
    try {
      if (pending !== null && e.origin && e.origin.kind === "suggestion") text = pending;
    } catch {
      text = null;
    }
    return text === null ? next(e) : next({ ...e, text });
  });
}
