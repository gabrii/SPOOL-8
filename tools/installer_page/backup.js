// SPDX-License-Identifier: MPL-2.0
// Step 2 of the install: the backup the backup page makes (backup/, where it is restored), made here. The protocol (PB),
// LOOM-8's own sections (EXTRAS) and Link are that page's: tools/make_installer_pages.py puts them before this, all in one
// function.

// picked: ports to ask too, whatever they are called. on: { status(text), progress(percent, or null: not known yet) }
// -> { file: its bytes, name, holds: what is in it, in words, notes: [what isn't] }; throws in plain words
async function save(midi, picked, on) {
  const dev = await PB.find(midi, (input, output) => new Link(input, output), picked);
  try {
    on.status("Reading your projects and presets…");
    on.progress(null);
    const { image, flags } = await PB.backup(dev.link), extras = EXTRAS.pick(dev.id), sections = [], holds = ["your projects and presets"];
    for (const ex of extras) {
      if (!ex.backup) continue;                          // (only restored)
      if (ex.what) on.status(`Reading ${ex.what}…`);     // (none: a mark)
      const data = await ex.backup(dev.link, (share) => { if (ex.what) on.progress(share * 100); });
      sections.push({ tag: ex.tag, data });
      if (ex.what) holds.push(ex.check(data));
    }
    const day = new Date(), two = (n) => String(n).padStart(2, "0"), notes = [];
    if (PB.parse(image).left) notes.push(extras.left.made);
    if (!extras.some((ex) => ex.backup && ex.what)) notes.push("Your samples are files on the card, so they aren't in it.");
    if (flags & 1) notes.push("The FM-1 was playing, so changes it hadn't saved yet aren't in it. To include them, stop it and back up again.");
    return { file: PB.join(image, sections), holds: holds.join(" and "), notes,
             name: `spool-8-backup-${day.getFullYear()}-${two(day.getMonth() + 1)}-${two(day.getDate())}.${FW.ext}` };
  } finally {
    dev.link.close();
  }
}
