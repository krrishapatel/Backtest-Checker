// Turns the checker's raw result into the words the page, the assistant and other sites use.

export const percent = (x) =>
  x == null ? "n/a" : `${x < 0 ? "−" : "+"}${Math.abs(x * 100).toFixed(1)}%`;
export const ratio = (x) => (x == null ? "n/a" : x.toFixed(2).replace("-", "−"));

const HEADLINES = {
  LEAK: "This strategy uses future prices.",
  CLEAN: "No future prices found.",
  IDLE: "It never trades on these prices, so there is nothing to check.",
  UNSTABLE: "It gives different answers on the same data, so it can't be checked.",
  UNFINISHED: "It ran out of time before the check was done.",
  ERROR: "This code couldn't be checked.",
};

export function headline(result) {
  return HEADLINES[result.verdict] ?? HEADLINES.ERROR;
}

/** One or two sentences of evidence. */
export function explain(result) {
  const note = result.message ? ` ${sentence(result.message)}` : "";
  if (result.verdict === "LEAK") {
    const p = result.proof;
    return (
      `It saw ${result.sees}. When only the prices after ${p.prices_changed_after} were changed, ` +
      `its position for ${p.position_date} moved from ${p.before} to ${p.after}.${note}`
    );
  }
  if (result.verdict === "CLEAN") {
    let text = `The future was rewritten and the strategy rerun, ${result.runs} runs in all, and no past position moved.`;
    if (result.depends_on_file_length)
      text += " Its past positions do depend on how long the file is, which is normal for a train and test split and worth a look otherwise.";
    else if (result.days_replay_differs)
      text += ` The day-by-day replay took a different position on ${result.days_replay_differs} days, so check how it treats its newest row.`;
    return text + note;
  }
  const missing = /No module named '([^']+)'/.exec(result.message || "");
  if (missing) return `It imports ${missing[1]}, which isn't available in the browser. The command line version can use it.`;
  return note.trim();
}

function sentence(text) {
  return text[0].toUpperCase() + text.slice(1) + (/[.!?]$/.test(text) ? "" : ".");
}

export function moneyNote(result) {
  if (!result.backtest) return "";
  return result.own_prices
    ? "Returns are before trading costs."
    : "These prices are random, so nobody can predict them and any profit here is luck.";
}

/** The result without the chart data, for an agent. The verdict comes from code, not a model. */
export function forAgent(result) {
  // An error message or a return could give away the visitor's own prices, and whatever the
  // assistant sees goes to an AI provider. So it gets the verdict and the line, no more.
  if (result.own_prices) {
    const out = { ok: result.verdict !== "ERROR", verdict: result.verdict, headline: headline(result) };
    if (result.cause) {
      out.line_number = result.cause.line;
      out.why = result.cause.why;
      out.suggested_fix = result.cause.fix;
    }
    out.details = "On the page. The visitor is using their own prices, so the numbers and messages aren't shared here.";
    return out;
  }
  const out = {
    ok: result.verdict !== "ERROR",
    verdict: result.verdict,
    headline: headline(result),
    evidence: explain(result),
  };
  if (result.verdict === "ERROR") out.reason = out.evidence || out.headline;
  if (result.cause) {
    out.line_number = result.cause.line;
    out.line_code = result.cause.code;
    out.why = result.cause.why;
    out.suggested_fix = result.cause.fix;
  }
  if (result.backtest) {
    out.as_backtested = { return: percent(result.backtest.return), sharpe: ratio(result.backtest.sharpe) };
    out.replayed_day_by_day = { return: percent(result.replayed.return), sharpe: ratio(result.replayed.sharpe) };
    out.about_the_returns = moneyNote(result);
  }
  if (result.verdict === "CLEAN")
    out.limits = "Clean means no future data was found. It says nothing about whether the strategy will make money.";
  return out;
}
