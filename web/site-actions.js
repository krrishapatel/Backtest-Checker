// What the page's assistant can do. Every action calls the method the page's own buttons use.
import { App } from "./app.js";
import { CHECK_INPUT, CHECK_WORDS } from "./actions-shared.js";

export function registerActions(actions) {
  actions.register({
    name: "get_page",
    description:
      "Read the code in the editor, when its positions are chosen, which prices are in use and the latest result for that code, if it has been checked. Call it when the visitor asks about their code or the result on the page, and again each turn: they can edit it at any time.",
    effect: "read",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    execute: () => App.page.getState(),
  });
  actions.register({
    name: "check_strategy",
    description: `${CHECK_WORDS} Uses random prices and leaves the page as it is.`,
    effect: "read",
    inputSchema: CHECK_INPUT,
    execute: (args) => App.page.checkCode(args),
  });
  actions.register({
    name: "show_strategy",
    description:
      "Put a strategy in the editor, check it and show the result with its charts. Replaces the code that is there, which the visitor can bring back with a button. Call it once you have the final version of a strategy the visitor asked for, or when they ask to see one. Returns the same result as website_check_strategy.",
    effect: "write",
    inputSchema: CHECK_INPUT,
    execute: (args) => App.page.loadCode(args),
  });
}
