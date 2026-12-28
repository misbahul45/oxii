import { existsSync } from "node:fs";

const { CI, HUSKY, NODE_ENV, OXII_DEV_CONTAINER } = process.env;

if (
  HUSKY === "0" ||
  (CI && CI !== "false") ||
  NODE_ENV === "production" ||
  OXII_DEV_CONTAINER === "1" ||
  !existsSync(".git") ||
  !existsSync("node_modules/husky/package.json")
) {
  process.exit(0);
}

const { default: husky } = await import("husky");
const message = husky();

if (message) {
  console.error(message);
  process.exitCode = 1;
}
