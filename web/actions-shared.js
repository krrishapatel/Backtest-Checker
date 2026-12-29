// The words and input for check_strategy, shared by the page's assistant and other sites.
import { MAX_CODE, TIMINGS } from "./checker.js";

export const CODE = {
  type: "string",
  minLength: 1,
  maxLength: MAX_CODE,
  description:
    "Python with one function, strategy(df). df has a date index and the columns open, high, low, close and volume. It returns one position per day: 1 long, 0 flat, -1 short.",
};

export const TIMING = {
  type: "string",
  enum: TIMINGS,
  description:
    "When each day's position is chosen. held: before the day starts, so it may use data up to yesterday. open: at that day's open. signal: at that day's close, for the next day. Use held unless told otherwise.",
};

export const CHECK_INPUT = {
  type: "object",
  additionalProperties: false,
  required: ["code", "timing"],
  properties: { code: CODE, timing: TIMING },
};

export const CHECK_WORDS =
  "Run a trading strategy's code and find out whether it uses future prices. Call it before saying anything about whether a strategy is clean. Returns the verdict (LEAK, CLEAN, IDLE, UNSTABLE, UNFINISHED or ERROR), the evidence, the line at fault with a suggested fix, and the return as backtested next to the return when replayed day by day. Takes up to a minute.";
