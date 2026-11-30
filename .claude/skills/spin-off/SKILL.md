---
name: spin-off
description: Create a spin-off of the show — interviews a creator for the creative inputs (theme, speaking entity, tone, characters, drama), writes a spin-off bible, then fills the show's skeleton template into a new running-script Google Doc. Use when asked to make a spin-off, a new piece or a variation based on Enter the Blackbox.
---

# Spin-off

A spin-off keeps the **skeleton** of the show and replaces its content. The
skeleton is what the software, the venue and the crew already run: two rooms
(stage room on tablets + headphones, auditorium on phones as cursors), one
speaking entity with two voices, three training epochs, casting into three
leads + chorus + stage crew, a play within the play, a collective climax over
twelve light fields, a change of sides and an epilogue. Every scene ID stays,
so the existing show graph can carry the new piece.

The skeleton lives in the **template**, a Google Doc next to the English script:

- Template: `1bv949O8pNZ9-wsxpKq0xWkacUE10WEJ8ZP_h9aCYbYE`
  (https://docs.google.com/document/d/1bv949O8pNZ9-wsxpKq0xWkacUE10WEJ8ZP_h9aCYbYE)
- Folder for new scripts: `1hH1q-qI4x6XzmFlmUp5oX4rfs_kztNds`

In the template, black text is skeleton, red `⟦…⟧` text is a **slot**, grey
`//` lines are writer guidance, and the bible entries **B1–B18** name every
creative input a slot refers to.

The interview answers, the bible and the script are **show content**: keep
them in the scratchpad and in Drive, never in this repository.

## 1. Read the template

Use the claude.ai Google Drive connector (`/mcp` → *claude.ai Google Drive* if
its tools are missing). If the user names another template or a filled script
to continue from, use that ID instead.

1. `download_file_content` with `exportMimeType: "text/html"`; copy the file
   into a new scratchpad folder.
2. Parse it and turn it into editable markup:

   ```bash
   python3 -I .claude/skills/check-script-updates/parse_script.py <export.html> <dir>/parsed.json
   python3 -I .claude/skills/spin-off/script_docx.py to-markup <dir>/parsed.json <dir>/script.txt
   ```

3. Read `script.txt` in full. Done when you can name what every bible entry
   B1–B18 feeds in the running script.

## 2. Interview

Run the interview in [interview.md](interview.md), one round at a time.
Questions are **freeform**: ask them as plain numbered text and wait for the
answer. Only the entity question is multiple choice (AskUserQuestion).

The creator owns the piece; you are the dramaturg. Follow up where an answer
is thin or contradicts an earlier one, offer two or three concrete examples
when someone is stuck, and accept "you decide" by proposing something and
marking it *proposal*.

Done when every bible entry B1–B18 has either the creator's answer or a
proposal the creator has seen.

## 3. Write the bible

Write `<dir>/bible.md`: B1–B18, each with the decision and one line of
why, then a short "voice sheet" for the back voice and the front voice (three
sample lines each). Show it to the creator and revise until they confirm it.
Done when the creator says the bible is right.

## 4. Write the script

Fill `script.txt` from the bible, scene by scene, in reading order:

- Replace each slot with finished text in black: remove the `⟦⟧`. Delete the
  `//` guidance lines and the "original:" hints.
- Keep every scene ID, every cue line, the countdowns, the 30-second group
  phases, the twelve light fields and the stage-room limits. When the piece
  needs a different mechanic, write it in, leave it red, and list it for step 5.
- Keep lengths close to the guidance: the waiting loop must loop, the three
  lead briefings run in parallel and should match in length, and act 1 is
  about four minutes.
- Text you could not settle stays red `⟦…⟧`, with a question for the creator.

Markup rules are in [markup.md](markup.md). Done when no slot is left except
those you kept red on purpose, and you can list each one.

## 5. Publish the draft

```bash
python3 -I .claude/skills/spin-off/script_docx.py build <dir>/script.txt <dir>/<Title>_Ablauf_DRAFT.docx
```

Upload with `create_file`: `parentId` = the folder above, `contentMimeType`
= `application/vnd.openxmlformats-officedocument.wordprocessingml.document`,
`base64Content` = `sha256:<hex>:<abs path>`. It becomes a new Google Doc; the
template stays untouched.

Round-trip check: export the new doc as HTML, run `parse_script.py`, and
compare its scene IDs with the template's and its red-run count with the
slots you kept. Report both.

Finish with the doc link, the open red items, any mechanic that needs
development, and the next step: `/check-script-updates <link>` checks the
draft against the software and the live show, then `/update-show` builds it.
