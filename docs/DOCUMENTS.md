# Part 6: Documents

Makes the files a student uploads. Built 2026-12-30 as version 0.6.0. Tests: `python3 tests/test_documents.py` (82), and `Edit` (17) and `Ground` (9) in `tests/test_tailor.py`.

| | What it does | In | Out | AI |
|---|---|---|---|---|
| **6.1 Layout** `layout.py` | One description of the page, used by both files, so they always say the same | contact details, finished resume | blocks, and the page as HTML | no |
| **6.2 PDF** `pdf.py` | Prints it with the person's own Chrome or Edge, in a throwaway profile, and counts the real pages | blocks | PDF, size used, what was left out | no |
| **6.3 Word** `word.py` | Writes the same blocks as a .docx, without any extra software | blocks, size | .docx | no |
| **6.4 Edit** (in `parts/tailor`) | Changes, takes out or restores a line | a line and the person's words | the resume with their words in it | only for **Compare again** (1) |
| **6.5 Cover letter** `letter.py` | Writes one page for the job: for every job when the switch is on, otherwise when asked | facts, posting, the person's own reason | checked sentences | 2, or 4 when a sentence is corrected, at most 8 |
| **6.6 Files** `part.py`, `web/files.js` | Downloads, and `documents.files` for the extension | job | file names, places | no |
| **6.7 Your folder** `save.py` | Saves a copy of every file in a folder the student chose, one folder for each job | finished files | the same files outside Job Hunter | no |

## How it decides
- **The student's folder:** nothing is saved outside Job Hunter until they answer where. A file they changed, deleted or already had is left alone. If the folder is gone, that is said, and it isn't made again. The extension uses Job Hunter's own copies, not files changed in that folder.
- **When files are made:** as soon as a resume or letter is finished or changed, in the background. This uses no AI, so the switch doesn't matter.
- **When letters are made:** with **Make resumes and cover letters automatically** on, for every job that has a resume and no letter, best match first. A failing one is tried three times, an hour apart. At a usage limit it waits.
- **Fitting:** normal size, then tighter spacing, then smaller text down to 10 points, then the least relevant lines. The page lists every line that was left out.
- **Changes by hand** are kept apart from the AI's text and found again by the facts under the line, so they survive a rewrite. One that no longer has a place is shown as such, never dropped.
- **Letters:** a sentence is about the employer or about the person, never both. So a posting can't prove something about the person. Greeting, first sentence and sign-off are placed by code. The AI may not make up a reason for wanting the job; the person can type one.
- **Old files are removed** when the resume changes, so an outdated one can't be sent by mistake.

## When something fails
| What | What happens |
|---|---|
| No Chrome or Edge | The page says so. The Word file still works, but nothing measures its length. |
| The browser hangs | It is stopped after 30 seconds. An older file stays until a new one is complete. |
| Full disk or damaged file | It is said, or made again. |
| AI at its limit, offline, signed out | The letter says why. An older letter stays. With the switch on it goes on by itself. |
| This part is broken | The resume page works without downloads. |

## Found by looking at real results, and fixed
1. Corrected letter sentences came back in resume style, without "I".
2. True sentences were refused when the AI named what was done but not the job it belonged to.
3. Two buttons were both called "Write it again".
4. The edit box covered the line being edited.
5. The Word font was set in a place some programs ignore.

## Checked
- 54 deliberate breaks: the tests missed 6 at first; tests were added and all are caught now.
- Browser: 26 checks with a pretend AI, light, dark and phone size.
- Live letters: five students with Claude Code (7 to 22 seconds) and one with Codex (31). No private detail was sent.
- The text of a PDF was read back with the PDF reader from part 3: right order, also with names such as 李 明 Nguyễn.
- A PDF was made from the Mac's background service, as in the installed copy.

## Not tested, or still weak
- **Word files were not opened in Word**, only in the Mac's preview, which ignores the right-aligned dates.
- The window for choosing a folder was not opened in a test, only checked for mistakes.
- Windows, Edge, Safari and Firefox.
- Codex once gave no answer for minutes; the next try worked.
- One design, US letter paper only, English headings.
- A letter that is true can still sound flat. The person should read it.
