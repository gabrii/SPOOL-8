// SPDX-License-Identifier: MPL-2.0
// The app in a browser is for computers only: what its page (clients/shared/src/wasmJsMain/resources/index.html) takes for a
// phone or a tablet, by what browsers say of themselves.
//   node tests/host/browser_app_page_test.mjs
import { readFileSync } from "node:fs";

const page = readFileSync(new URL("../../clients/shared/src/wasmJsMain/resources/index.html", import.meta.url), "utf8");
const handheld = new Function(`${page.match(/^function handheld[^]*?^}/m)[0]}\nreturn handheld;`)();

const CHROME = "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0", SAFARI = "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0";
let fails = 0;
for (const [what, want, system, engine, fingers, byFinger] of [
  ["Chrome on an Android phone", "Android", "Linux; Android 10; K", `${CHROME} Mobile Safari/537.36`, 5, true],
  ["Chrome on an Android tablet", "Android", "Linux; Android 10; K", `${CHROME} Safari/537.36`, 10, true],
  ["the same, asking for computers' pages", "Android", "X11; Linux x86_64", `${CHROME} Safari/537.36`, 10, true],
  ["Firefox on an Android phone", "Android", "Android 15; Mobile; rv:146.0", "Gecko/146.0 Firefox/146.0", 5, true],
  ["Safari on an iPhone", "iPhone", "iPhone; CPU iPhone OS 18_7 like Mac OS X", `${SAFARI} Mobile/15E148 Safari/604.1`, 5, true],
  ["Chrome on an iPhone", "iPhone", "iPhone; CPU iPhone OS 18_7 like Mac OS X", "AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/143.0 Mobile/15E148 Safari/604.1", 5, true],
  ["Safari on an iPad", "iPad", "Macintosh; Intel Mac OS X 10_15_7", `${SAFARI} Safari/605.1.15`, 5, true],
  ["Safari on an iPad with a trackpad", "iPad", "Macintosh; Intel Mac OS X 10_15_7", `${SAFARI} Safari/605.1.15`, 5, false],
  ["an iPad asking for phones' pages", "iPad", "iPad; CPU OS 18_7 like Mac OS X", `${SAFARI} Mobile/15E148 Safari/604.1`, 5, true],
  ["Chrome on a Mac", "", "Macintosh; Intel Mac OS X 10_15_7", `${CHROME} Safari/537.36`, 0, false],
  ["Chrome on Windows", "", "Windows NT 10.0; Win64; x64", `${CHROME} Safari/537.36`, 0, false],
  ["Edge on a Windows tablet", "", "Windows NT 10.0; Win64; x64", `${CHROME} Safari/537.36 Edg/143.0.0.0`, 10, true],
  ["Chrome on Linux", "", "X11; Linux x86_64", `${CHROME} Safari/537.36`, 0, false],
  ["Chrome on a Linux laptop with a touch screen", "", "X11; Linux x86_64", `${CHROME} Safari/537.36`, 10, false],
  ["Chrome on a Chromebook, used by touch", "", "X11; CrOS x86_64 14541.0.0", `${CHROME} Safari/537.36`, 10, true],
]) {
  const got = handheld(`Mozilla/5.0 (${system}) ${engine}`, fingers, byFinger);
  console.log(`${`${what}: ${want || "a computer"}`.padEnd(74)} ${got === want ? "ok" : `FAIL (${got || "a computer"})`}`);
  if (got !== want) fails++;
}
process.exit(fails ? 1 : 0);
