# Script markup

`script_docx.py` converts between this plain text and a running-script .docx.
`parse_script.py` reads the .docx (or its Google Doc export) back unchanged:
scene IDs, cue highlights and text status survive the round trip.

| Markup | In the doc |
| :- | :- |
| `=== ROW` then `--- K` … `--- T` … | two-column table row: stage room (K) left, auditorium (T) right |
| `=== FULL` | one full-width table row |
| `# Title`, `## Section` | headings, outside the tables |
| `[v] …` | green highlight: video |
| `[m] …` | sage highlight: monitors M1–M4 |
| `[l] …` | yellow highlight: light / stage |
| `[mu] …` | cyan highlight: music |
| `[c] …` | magenta highlight: code (timing, votes, triggers) |
| `[sm] …` | orange highlight: stage management |
| `⟦…⟧` | red text: slot, not written yet |
| `// …` | grey italic: guidance for the writer |
| anything else | black text: final |

A cue prefix applies to the whole line; `[c,mu] …` uses the first cue's
colour. A line inside a row belongs to the current column until the next
`--- K`, `--- T` or `===`. Scene headings start with the scene ID
(`K2.4.1 – …`, `T1.1.3`); keep it at the start of its line so the parser sees
the scene.

Purple text (approved change, needs a new recording) has no markup:
`to-markup` reads it as a slot. Headings come back from a Google Doc export as
plain lines.
