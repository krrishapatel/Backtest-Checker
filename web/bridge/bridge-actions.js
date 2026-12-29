// What other sites' assistants can use. The check runs in a hidden frame on this site, inside the
// same sealed sandbox as the page's own checks. It sees only the code it is given, always uses
// random prices, and returns nothing about any visitor, so every site may call it.
import { CHECK_INPUT, CHECK_WORDS } from "../actions-shared.js";
import { Checker } from "../checker.js";
import { forAgent } from "../report.js";

const checker = new Checker();

export function registerActions(actions) {
  actions.register({
    name: "check_strategy",
    description: `${CHECK_WORDS} Uses random prices.`,
    effect: "read",
    availability: "bridge",
    callerOrigins: ["*"],
    inputSchema: CHECK_INPUT,
    execute: async ({ code, timing }) => {
      try {
        return forAgent(await checker.check({ code, timing }));
      } catch (error) {
        return { ok: false, verdict: "ERROR", reason: error.message };
      }
    },
  });
}
