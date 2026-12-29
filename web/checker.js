// Runs strategies in a sealed frame (sandbox.html) and stops the ones that take too long.

const FILES = [
  "web_check.py",
  ...["__init__", "blame", "check", "cli", "data", "program", "replay"].map(
    (name) => `backtest_checker/${name}.py`,
  ),
];
export const MAX_CODE = 20000;
export const TIMINGS = ["held", "open", "signal"];
const LOAD_MS = 90000;
const RUN_MS = 70000;

export class Checker {
  #frame = null;
  #ready = null;
  #jobs = new Map();
  #queue = Promise.resolve();
  #next = 1;

  /** Start Python, once. Later calls return the same promise. */
  load() {
    this.#ready ??= this.#open().catch((error) => {
      this.stop();
      throw error;
    });
    return this.#ready;
  }

  async #open() {
    const base = new URL("./", import.meta.url);
    const texts = await Promise.all(
      FILES.map(async (name) => {
        const reply = await fetch(new URL(`py/${name}`, base));
        if (!reply.ok) throw new Error("The checker's files could not be loaded.");
        return [name, await reply.text()];
      }),
    );
    const frame = document.createElement("iframe");
    frame.setAttribute("sandbox", "allow-scripts");
    frame.hidden = true;
    frame.title = "Strategy sandbox";
    this.#frame = frame;
    await new Promise((resolve, reject) => {
      const timer = setTimeout(
        () => reject(new Error("Python took too long to load. Check the connection and try again.")),
        LOAD_MS,
      );
      this.fail = (error) => {
        clearTimeout(timer);
        reject(error);
      };
      this.listen = (event) => {
        if (event.source !== frame.contentWindow) return;
        const message = event.data || {};
        if (message.frame) frame.contentWindow.postMessage({ files: Object.fromEntries(texts) }, "*");
        else if (message.ready) {
          clearTimeout(timer);
          resolve();
        } else if (this.#jobs.has(message.id)) this.#jobs.get(message.id)(message);
        else if (message.error) this.fail(new Error("Python could not load in this browser."));
      };
      addEventListener("message", this.listen);
      frame.src = new URL("sandbox.html", base).href;
      document.body.append(frame);
    });
  }

  #close() {
    if (this.listen) removeEventListener("message", this.listen);
    this.#frame?.remove();
    this.#frame = null;
    this.#ready = null;
  }

  /** Close the frame, which ends whatever is running. The next check starts a new one. */
  stop(reason = "Stopped.") {
    this.#close();
    this.fail?.(new Error(reason));
    this.fail = null;
    for (const finish of [...this.#jobs.values()]) finish({ error: reason });
    this.#jobs.clear();
  }

  /** Check one strategy. Checks run one at a time, in order. */
  check(job, onState = () => {}) {
    const run = this.#queue.then(() => this.#run(job, onState));
    this.#queue = run.catch(() => {});
    return run;
  }

  async #run({ code, timing = "held", prices = null }, onState) {
    if (typeof code !== "string" || !code.trim()) return refuse("There is no code to check.");
    if (code.length > MAX_CODE) return refuse(`That is over ${MAX_CODE} characters of code.`);
    if (!TIMINGS.includes(timing)) return refuse(`Timing must be ${TIMINGS.join(", ")}.`);
    onState("loading");
    await this.load();
    onState("running");
    const id = this.#next++;
    let verdict = null;
    let started = false;
    const reply = await new Promise((resolve) => {
      // Packages the strategy imports load first, so the clock starts when it runs.
      let timer = setTimeout(() => this.stop("It took too long to load."), LOAD_MS);
      this.#jobs.set(id, (message) => {
        if (message.running) {
          if (started) return; // a strategy could send this itself to win more time
          started = true;
          clearTimeout(timer);
          timer = setTimeout(
            () => this.stop("This strategy ran for over a minute, so it was stopped."),
            RUN_MS,
          );
          return;
        }
        if (message.verdict) {
          verdict = message.verdict;
          onState("replaying", verdict);
          return;
        }
        clearTimeout(timer);
        this.#jobs.delete(id);
        resolve(message);
      });
      this.#frame.contentWindow.postMessage({ id, code, timing, prices }, "*");
    });
    // Every check gets a new Python, so one strategy can't change what the next one sees.
    this.#close();
    this.load().catch(() => {});
    if (reply.result) return reply.result;
    // Stopped during the replay: the verdict was already in.
    if (verdict) return { ...verdict, message: "The day-by-day replay was stopped before it finished." };
    return refuse(reply.error || "The check failed.");
  }
}

function refuse(message) {
  return { verdict: "ERROR", message };
}
