// The page: an editor, one button and the result. The assistant uses the same methods.
import { Checker, MAX_CODE, TIMINGS } from "./checker.js";
import { proofChart, returnsChart } from "./charts.js";
import { EXAMPLES } from "./examples.js";
import { explain, forAgent, headline, moneyNote, percent, ratio } from "./report.js";

const $ = (id) => document.getElementById(id);

class Page {
  checker = new Checker();
  prices = null; // text of the visitor's CSV, which stays in this tab
  pricesName = "";
  result = null;
  checked = null; // the code and settings the result is about
  before = null; // what the editor held before the assistant replaced it
  running = 0;
  recent = []; // the last few results, since the assistant often shows code it just checked

  constructor() {
    for (const [key, { label }] of Object.entries(EXAMPLES)) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "link";
      button.textContent = label;
      button.addEventListener("click", () => this.setCode(EXAMPLES[key].code));
      $("examples").append(button);
    }
    $("code").addEventListener("input", () => this.codeChanged());
    $("code").addEventListener("scroll", () => this.syncScroll());
    $("code").addEventListener("keydown", (event) => this.indent(event));
    $("timing").addEventListener("change", () => this.codeChanged());
    $("prices").addEventListener("change", () => this.readPrices());
    $("random").addEventListener("click", () => this.useRandomPrices());
    $("check").addEventListener("click", () => this.checkEditor());
    $("stop").addEventListener("click", () => this.checker.stop("You stopped the check."));
    $("undo").addEventListener("click", () => this.undo());
    // Python is a big download, so it starts when someone first touches the tool.
    const warm = () => this.checker.load().catch(() => {});
    for (const kind of ["pointerdown", "focusin"]) document.querySelector(".tool").addEventListener(kind, warm, { once: true });
    this.setCode(EXAMPLES.missing_shift.code);
  }

  // Editor

  setCode(code) {
    $("code").value = code;
    $("code").scrollTop = 0;
    this.codeChanged();
  }

  codeChanged() {
    const count = $("code").value.split("\n").length;
    $("gutter").textContent = Array.from({ length: count }, (_, i) => i + 1).join("\n");
    this.markLine();
    const old = this.result && !this.isCurrent();
    $("stale").hidden = !old;
    this.syncScroll();
  }

  isCurrent() {
    const now = this.settings();
    return this.checked?.code === now.code && this.checked.timing === now.timing && this.checked.prices === now.prices;
  }

  settings() {
    return { code: $("code").value, timing: $("timing").value, prices: this.prices };
  }

  markLine() {
    const line = this.isCurrent() ? this.result?.cause?.line : null;
    $("mark").hidden = !line;
    if (line) $("mark").style.setProperty("--line", line - 1);
  }

  syncScroll() {
    $("gutter").style.transform = `translateY(${-$("code").scrollTop}px)`;
    $("mark").style.setProperty("--scroll", `${$("code").scrollTop}px`);
  }

  // Tab indents. Escape first, then Tab, leaves the editor with the keyboard.
  indent(event) {
    if (event.key === "Escape") this.leave = true;
    else if (event.key === "Tab" && !event.shiftKey && !this.leave) {
      event.preventDefault();
      $("code").setRangeText("    ", $("code").selectionStart, $("code").selectionEnd, "end");
      this.codeChanged();
    } else this.leave = false;
  }

  // Prices

  async readPrices() {
    const file = $("prices").files[0];
    if (!file) return;
    if (file.size > 2_000_000) {
      $("prices-note").textContent = "That file is over 2 MB. Use daily prices for one stock.";
      return;
    }
    this.prices = await file.text();
    this.pricesName = file.name;
    $("prices-note").textContent = `Using ${file.name}. It stays in this tab.`;
    $("random").hidden = false;
    this.codeChanged();
  }

  useRandomPrices() {
    this.prices = null;
    this.pricesName = "";
    $("prices").value = "";
    $("prices-note").textContent = "Using 750 days of random prices.";
    $("random").hidden = true;
    this.codeChanged();
  }

  // Checking

  /** Check any code without touching the page. */
  async run(settings, onVerdict = () => {}) {
    const same = (a) => ["code", "timing", "prices"].every((key) => a[key] === settings[key]);
    const known = this.recent.find((entry) => same(entry.settings));
    if (known) return known.result;
    const result = await this.runNow(settings, onVerdict);
    result.own_prices = Boolean(settings.prices); // also when it failed before reading them
    if (result.backtest) this.recent = [{ settings, result }, ...this.recent].slice(0, 5);
    return result;
  }

  async runNow(settings, onVerdict) {
    this.running += 1;
    $("check").disabled = true;
    $("stop").hidden = false;
    try {
      return await this.checker.check(settings, (state, verdict) => {
        $("status").textContent = {
          loading: "Loading Python. The first time takes a few seconds.",
          running: "Rewriting the future and rerunning the strategy.",
          replaying: "Now replaying it one day at a time, to see what it would really have earned.",
        }[state];
        if (verdict) onVerdict({ ...verdict, own_prices: Boolean(settings.prices) });
      });
    } catch (error) {
      return { verdict: "ERROR", message: error.message };
    } finally {
      this.running -= 1;
      if (!this.running) {
        $("check").disabled = false;
        $("stop").hidden = true;
        $("status").textContent = "";
      }
    }
  }

  async checkEditor() {
    const settings = this.settings();
    const show = (result) => {
      this.result = result;
      this.checked = settings;
      this.show();
    };
    const result = await this.run(settings, show);
    show(result);
    return result;
  }

  show() {
    const r = this.result;
    $("result").hidden = false;
    $("result").dataset.verdict = r.verdict;
    $("headline").textContent = headline(r);
    $("evidence").textContent = explain(r);
    $("cause").hidden = !r.cause;
    if (r.cause) {
      $("cause-line").textContent = `Line ${r.cause.line}`;
      $("cause-code").textContent = r.cause.code;
      $("cause-why").textContent = `It ${r.cause.why}.`;
      $("cause-fix").textContent = `To fix it, ${r.cause.fix}.`;
    }
    $("proof").hidden = !r.proof_chart;
    if (r.proof_chart) {
      $("proof-caption").textContent =
        `Only prices after ${r.proof.prices_changed_after} were changed. The position for ${r.proof.position_date} (red) was already chosen, and it moved anyway.`;
      $("proof-chart").replaceChildren(proofChart(r.proof_chart, r.proof));
    }
    $("returns").hidden = !r.curves;
    if (r.curves) {
      $("returns-chart").replaceChildren(returnsChart(r.curves));
      $("claimed-return").textContent = percent(r.backtest.return);
      $("claimed-sharpe").textContent = ratio(r.backtest.sharpe);
      $("honest-return").textContent = percent(r.replayed.return);
      $("honest-sharpe").textContent = ratio(r.replayed.sharpe);
      $("money-note").textContent = moneyNote(r);
    }
    this.codeChanged();
  }

  // For the assistant

  getState() {
    return {
      code: $("code").value,
      timing: $("timing").value,
      prices: this.prices ? "the visitor's own file" : "750 days of random prices",
      checking: this.running > 0,
      latest_result: this.result && this.isCurrent() ? forAgent(this.result) : null,
    };
  }

  /** Check code the assistant holds, always on random prices. The page stays as it is. */
  async checkCode({ code, timing }) {
    return forAgent(await this.run({ code, timing, prices: null }));
  }

  /** Put code in the editor and check it. The visitor can undo it. */
  async loadCode({ code, timing }) {
    if (!code.trim()) return { ok: false, reason: "There is no code to load." };
    if (code.length > MAX_CODE) return { ok: false, reason: `That is over ${MAX_CODE} characters.` };
    if (!TIMINGS.includes(timing)) return { ok: false, reason: `Timing must be ${TIMINGS.join(", ")}.` };
    this.before = { code: $("code").value, timing: $("timing").value };
    $("timing").value = timing;
    this.setCode(code);
    $("undo").hidden = false;
    return forAgent(await this.checkEditor());
  }

  undo() {
    if (!this.before) return;
    $("timing").value = this.before.timing;
    this.setCode(this.before.code);
    this.before = null;
    $("undo").hidden = true;
  }
}

export class App {
  static page = new Page();
}
