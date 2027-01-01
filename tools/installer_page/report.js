// SPDX-License-Identifier: MPL-2.0
// Report an issue (report.html): what GitHub's page for a new one opens with, and the device that this page is open on.

/* only what was chosen goes in the address: what happened is written on GitHub. firmware: null if it isn't ours */
function newIssue(repo, { synth, place, tag, firmware }) {
  const body = `- **Synth:** ${synth}
- **Where:** ${place}
${firmware ? `- **Firmware version:** ${firmware}\n` : ""}
### What happened



### What I expected



### How to make it happen again

1.${" "}

### Photo or video

<!-- Add one here if it helps. -->
`;
  return `${repo}/issues/new?title=${encodeURIComponent(`[${tag}] `)}&body=${encodeURIComponent(body)}`;
}

/* by what the browser says of itself: a phone or a tablet, or "" on a computer, as it may have happened on any device. iPads, and
   iPhones that ask for computers' pages, say they are a Mac, which has no touch screen; side: the screen's shorter one, in CSS pixels */
function deviceOf(agent, fingers, side) {
  if (/iPhone|iPod/.test(agent)) return "iPhone";
  if (/iPad/.test(agent)) return "iPad";
  if (/Macintosh/.test(agent) && fingers > 1) return side < 600 ? "iPhone" : "iPad";
  if (/Android/.test(agent)) return /Mobile/.test(agent) ? "Android phone" : "Android tablet";
  return "";
}
