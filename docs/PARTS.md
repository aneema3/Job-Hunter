# How the parts fit together

Each part is a folder in `parts/` with a `part.py` that has one function, `start(part)`. The base loads each one separately. If a part fails, the page shows it and everything else keeps running.

- `part.route('GET' or 'POST', 'name', fn)`: adds `/api/<part>/name`. `fn` takes a dict and returns a dict.
- `part.door(name, ids, fn)`: like a POST route, but only for the browser extension with one of these ids. Pages and websites can't use it. Raise `part.Unavailable` for anything the person should read; other errors are logged without their message.
- `part.command(name, title, explain, mac, win)`: adds a terminal button.
- `part.data()`: the part's own private folder.
- `part.read(name)` and `part.write(name, value)`: the shared files, which are the only way parts exchange anything.
- `part.offer(name, fn)` and `part.call('part.name', ...)`: how one part uses another without importing it. `part.Unavailable` is raised when it can't right now; its `kind` says why and `until` says when to try again.
- `part.step(order, title, fn)`: adds a setup step to the home page. `fn()` returns `done`, and optionally `note`, `action` (the button's words) and `link`. Every step has a page to itself: a part's own page if it gives a `link`, or `/?step=<part>` if it has a `card.js`. Job Hunter opens the first step that isn't done.
- `web/card.js` in the part's folder: draws the step's contents, when it has no link. Call `done()` when it's finished.

- `web/page.html` in the part's folder: a full page at `/<part>`. Pages use `/web/api.js` to talk to Job Hunter, `/web/look.js` for icons, rings and pictures, `/web/draft.js` for **Draft with AI** (every question that takes the person’s own words gets it), and `/web/steps.js` for the frame: the picture and the steps during setup, a way back to the dashboard afterwards.
- `/` shows the first unfinished step. Once every step was done, `ready` is saved in the base settings and `/` shows the dashboard from then on. A step that needs attention later appears on the dashboard.

## What parts offer
- **ai:** `part.call('ai.ask', instructions, material, shape)` returns an answer in exactly that JSON shape. Every object in the shape needs `additionalProperties: false` and all its keys in `required`. Kinds of `Unavailable`: `setup`, `signin`, `missing`, `limit`, `offline`, `slow`, `shape`, `failed`.
- **tailor:** `part.call('tailor.list')` returns {job id: {status, before, after, gap}}. `gap` is the most important thing the finished resume doesn't show, in a few words. `part.call('tailor.told')` returns what the person added, said yes to or told in the interview, without name and contact details. `status` is none, waiting, working, ready or failed. `before` and `after` are the match of the original and the tailored resume, or null. `part.call('tailor.auto')` says whether resumes and letters are made automatically. `part.call('tailor.hide', text)` returns a text without the person's name and contact details. `part.call('tailor.ground', job)` returns what a letter may rest on, with name and contact details hidden, and `part.call('tailor.prove', job, paragraphs, reason)` is the fact check for it.
- **autofill:** the shared file `applied` holds {job id: {when, how, company, title, url}}. `when` is in seconds; `how` is site (the site confirmed it) or hand. Read it with `part.read('applied', {})`.
- **autofill:** `part.call('autofill.mark', job, on, when, how)` adds or removes an application, and `part.call('autofill.same', jobs)` returns {job id: application id} for the jobs that were applied to, also when the same job is listed in another place.
- **documents:** `part.call('documents.files', job, letter=False)` returns {resume: {pdf, docx}, letter: {pdf, docx, text}}: where the finished files are, or null for one that couldn't be made. With `letter=True` a cover letter is written if there is none yet, which uses the AI and takes about half a minute. With `letter='kept'` nothing is ever written: `letter` is null if there is none, and `writing` says whether one is being written right now.

## The base
- `base/update.py` is the Update button. It takes only `Job-Hunter.zip` of a newer release of this repository, checks its size, fingerprint, names and version, and starts that release's own `setup.py`, which puts the old version back if the new one doesn't start. A folder with `.git` is never replaced.
- Read and save files with `places.read`, `places.write` and `places.swap`. They wait when Windows has a file busy for a moment.

## Rules
- A part never imports another part, and never opens another part's private folder.
- Each shared file has one part that writes it. Others only read it.
- Every shared file's format is written down here before it is used.
- Every part has its own tests, and updates SETUP.md and PRIVACY.md.

## Shared files
The first three are written by **profile**, only once everything required is filled in and the person has confirmed it. Until then they don't exist. Text the person hasn't filled in is empty or missing. Dates are text such as `May 2027` or `Present`.
- **profile:** `contact` {name, email, phone, street, city, state, zip, country, linkedin, github, website}, `education` [{school, degree, field, start, end, gpa, place}] with the main one first, `work` [{title, org, place, start, end, main, points}], `projects` [{name, link, tools, start, end, main, points}], `skills` [{group, items}], `extras` [text], `resume` (true if they gave a resume, false if they typed it all), `saved` (time). `points` are plain text the person confirmed. `main` is true for the ones that matter most.
- **search:** `roles` [text], `types` [Internship, Co-op, New grad, Full-time, Part-time], `cities` [text, may include Remote], `start` (2027-06-01).
- **answers:** `authorized` and `sponsorship` (Yes or No), and optional: `status` (U.S. citizen, Green card holder, Student visa, Work visa, Refugee or asylee, Other), `onsite`, `relocate`, `adult`, `license`, `before` (Yes or No; `before` is “worked somewhere that isn’t in the profile”), `heard`, `preferred`, `salary`, `pronouns`, `gender`, `race` [text], `asian` (which part of Asia), `veteran` (Not a veteran, Protected veteran, Veteran, but not protected), `disability`, `trans`, `orientation`. All but the yes/no ones may be “Prefer not to say” where the profile offers it. **Never send this file to an AI.**

Written by **hunt**, best match first, after every check:
- **jobs:** [{id, kind, board, company, title, url, places, remote, posted, found, type, text, autofill, via, score, why, gap, hidden, mine, unknown}]. `kind` is the job system (`greenhouse`, `workday`, `pasted` and so on). `autofill` says whether the extension can fill it. `posted` and `found` are seconds since 1970, and `posted` can be null. `score` is 0 to 100, or null until the AI has compared it. `mine` marks a job the person added. `unknown` is the website's name when it isn't a known job system. `via` is a site that must be credited with a link back.

Written by **tailor**, after every finished resume:
- **resumes:** {job id: {title, company, made, resume}}. `resume` is what the page shows, with the person's own changes, and nothing hidden: `order` (which sections, in order), `pages` (1 or 2), `headline` (the line under the name, or empty), `summary`, `education` [{school, degree, field, start, end, gpa, place}], `work` [{title, org, place, start, end, points, bold}], `projects` [{name, link, tools, start, end, about, points, bold}] (`bold` holds the words to print in bold, one for each point, or empty), `skills` [{group, items}], `extras` [text]. The name and contact details come from `profile`.

Written by **dashboard**:
- **progress:** {application id: {log: [[stage, when]]}}. `stage` is interview, offer or closed. An application without an entry is waiting. The ids are the ones in `applied`; ids starting with `own:` were added by the person.
