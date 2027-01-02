# Part 7: the autofill extension

The student opens an application, the extension fills it in, and the student checks it and presses Submit. It never submits, signs, agrees to terms, or handles passwords.

## Status
| Sub-part | Status |
|---|---|
| 7.1 Connection | done |
| 7.2 Setup step | done |
| 7.3 Filling | done |
| 7.4 Answers | done |
| 7.5 Greenhouse, Lever, Ashby | done |
| 7.6 SmartRecruiters, Workable, Recruitee, Rippling | done (Workable, Recruitee) |
| 7.7 Workday | done on a copy; waiting for the user’s own try |
| 7.8 Fill this page | done |
| 7.9 Panel | done |
| 7.10 Applied | done |
| Final round | done |

## 7.1 Connection
**Purpose:** the extension and Job Hunter talk to each other on this computer, and nobody else can use that line.

**Files:** `parts/autofill/part.py` (Job Hunter's side), `parts/autofill/sites.py` (which job a page address belongs to), `extension/manifest.json`, `extension/background.js`, `extension/link.js`.

**Input:** the address of the application page, taken from the browser itself and never from what the page says.

**Output**
- `hello` {version} → {app, version, current, ready}. `current` is the extension version on disk; `ready` is whether there is a finished profile.
- `find` {url} → {job: {id, company, title} or null, resume: true or false}.
- `fill` {url} → {job (with its places), contact, education, work, answers, start}. Only for a page that belongs to a job in the list.
- `file` {url} → {name, data}: that job's resume as PDF.

**Limits**
- Job Hunter answers these four only when the browser says the request comes from the extension's fixed id. A website can't fake that.
- The page itself never gets the answers, only the fields that are filled. The extension keeps only the number of the address Job Hunter was found at.
- Works when Job Hunter uses another address, restarts, or isn't running (then it says so).
- Errors are never logged with their contents.

**Tests:** 31 in `tests/test_autofill.py` (29 for Job Hunter's side, 1 that runs 19 small tests of the extension's code, 1 that runs 13 checks in a real browser). First run before any code: 8 ran, all failing only because the files didn't exist.

**The test browser:** Chrome for Testing 156 with a new empty profile. All website names lead to a server on this computer, and the copy of the extension looks for a test Job Hunter, never the person's own.

**Attacks:** wrong and faked origins (12 kinds), another host name, two origins, two hosts, no host, encoded and odd paths, a second request hidden in the first, the page's own key with a website's origin, damaged and wrong shared files, 60 pages at once, look-alike website names (17), a page naming a job that isn't its own.

**Bugs found and fixed**
1. A timer kept running after every answer.
2. Only 5 pages could wait at once; opening many tabs dropped some.
3. A damaged resume entry gave an error instead of the profile's own work.
4. A request naming two origins was accepted when the right one came first.
5. Job Hunter's own page, which holds its key, could be read by an extension's script. Now only a person opening the page gets it.

**Deliberate breaks:** 29 tried, 26 caught at first. Two needed a better test and one length limit had none; all are caught now.

**Not covered:** another extension that the person gave access to every website can read Job Hunter's pages, like any page. Another program running on the computer could pretend to be Job Hunter, but it could read the files anyway.

## 7.2 Setup step
**Purpose:** add the extension with the fewest steps, know by itself when it is there, and keep it up to date.

**Files:** `web/page.html`, `web/page.js`, `web/page.css`, `extension/update.js`, and the steps in `part.py`.

**Input:** which browser the page is open in, and whether the extension answers. **Output:** `data/autofill/state.json` {seen: {when, version, stuck}, skip}, and a setup step that is done once the extension has answered or the person skipped it.

**What the student does:** 1) copy the address `chrome://extensions`, paste it in the address bar and turn on Developer mode. 2) Click **Show the folder** and drag it onto that page. If that doesn't work: **Load unpacked**, and paste the folder's path. No page is allowed to do this for them.

**Updates:** the extension compares itself with the version on disk whenever it meets Job Hunter. If it is older it reloads itself, once per version, then brings the open application page back. It waits while another application is being filled in. If it is still old after that, it was added from another folder, and the page says what to do.

**Limits:** Chrome, Edge and Brave from version 120. Safari and Firefox are told to use one of those. The folder stays in the same place across updates.

**Tests:** 12 for Job Hunter's side, 16 more small tests of the extension's code, and 18 checks in three real browsers at once (`setup.browser.mjs`): without the extension, with Job Hunter being updated, and with the extension added from another folder.

**Bugs found and fixed**
1. Two application pages opened together made it reload twice.
2. If the page was open before the extension was added, "Connected" went back to the instructions after 20 seconds.
3. Found on the way: Chrome switches off extensions added by hand when Developer mode is off. The page now says to leave it on.

4. An application opened at the very moment the extension updates itself lost its extension. It now asks again, or refreshes the page if nobody has touched it yet (`extension/say.js`, 5 tests).

**Attacks:** other local websites pretending to be Job Hunter's page, https and look-alike names, another program at the right address, an extension that can never update (tries once, not forever), an update while another form is being filled in (it waits), a closed page, damaged state files (6 kinds), a full disk, false versions, asking to show another folder, two pages at once.

**Deliberate breaks:** 23 tried, 18 caught at first, all caught now.

**Not tested:** the real drag onto the extensions page. The test browser showed that the page accepts the folder, but the last step needs a real mouse. **Load unpacked** is given as the other way. Also not tested: Edge, Brave, Windows, and the button that opens the folder window.

## 7.3 Filling
**Purpose:** find every question on a form and put a given answer in, so that the website accepts it. It doesn't decide the answers; that is 7.4.

**Files:** `extension/fields.js` (finds and reads), `extension/fill.js` (puts answers in and checks them).

**Input:** the page, and a function `decide(field)` that gives an answer or nothing.
- A field is {key, kind, label, options, required}. `kind` is text, long, date, tel, select, menu, radio, checks, check, yesno or file. `options` are the choices, when they can be seen.
- An answer is {any: [texts that would be right, best first]}, and optionally {search: what to type in a search menu}, {many: [[texts], ...]} for several choices, {date: 2027-06-01}, or {file: {name, type, data}}.

**Output:** for every field one result: filled, kept (it already had an answer), empty (no answer given), nochoice (none of the choices fits), failed (the website didn't keep it) or never (not ours to fill).

**Limits**
- One field gets at most 8 seconds (a file 20), one form at most 90, and at most 6 rounds for questions that appear later.
- If two choices fit equally well, it picks neither.
- Never: passwords, codes, CAPTCHAs, payment, bank, social security or ID numbers, signatures, consent and terms. Never presses anything that could send the form, and stops a form from being sent while it is filling, unless the student clicked Submit.
- Fields people can't see are left alone; some are traps for robots.

**Tests:** 30 checks in a real browser on 5 made-up forms (`forms/`): a plain one, a modern one that behaves like React, Greenhouse, Lever and Ashby, one that redraws itself and comes late with web components and a frame, and a hostile one. Plus 10 small tests for choosing between options and for what is never filled.

**On 7 real forms** (Greenhouse 3, Lever 2, Ashby 2), with everything that would be sent blocked and dummy answers: 102 of 121 fields filled and kept by the website, 9 left to the person on purpose, 1 without an answer, 2 without a fitting dummy answer. Not confirmed: 5 files on Greenhouse (the upload starts, but its end can't be seen while sending is blocked) and 2 Ashby city searches (they need sending). 3 to 17 seconds each.

**Bugs found and fixed**
1. A menu that opened slowly was closed again by the second try.
2. "bank" matched "banking", so an ordinary question was left out.
3. Choices that differ only in a hyphen or capital ("Decline To Self Identify") weren't recognized.
4. Ashby's "autofill from resume" box was treated as the resume question. It overwrites answers, so it is left alone.
5. Someone who began typing while a menu was being filled lost their first letters. The keyboard is now given back at the first key, and the menu is tried again.
6. Fields in web components came in the wrong order.
7. A page gave up after 2 seconds when the extension was restarting on a busy computer. Now 9.

**Attacks:** a page that adds questions for ever, that sends the form when a field changes or loses focus, Yes/No buttons that would send the form, a value that can't be read, traps for robots, hidden and dummy fields, a field that refuses its answer, one that puts the old value back, half-fitting text, two equal choices, opposite choices ("I am not..."), the person typing in the same or another field, the person pressing Submit meanwhile, an instruction written as a question.

**Deliberate breaks:** 24 tried. 15 were caught at first. 5 needed nastier test forms and are caught now. 4 change nothing that can be seen (a second safety layer, or code that was simplified away).

**For 7.4:** match whole words. "Ethnicity" contains "city".

**For 7.5:** confirm the end of the Greenhouse upload and the Ashby city search with pretend answers. Lever reads the resume and fills fields itself, so attach it first.

## 7.4 Answers
**Purpose:** decide which of the student's own answers belongs to a question. When it isn't sure, the question stays empty.

**File:** `extension/answers.js`. It uses no AI and no internet.

**Input:** what `fill` gave for this job, and one field from 7.3. **Output:** an answer for 7.3, or nothing. `Answers.file(label)` says whether a box is for the resume or the letter. `Answers.sensitive(label)` says whether a question is sensitive, for 7.9.

**How it decides**
- A sensitive question is only ever answered from what the student chose. If it can't be matched for certain, nothing else is tried.
- The choices are read when the menu is open, and exactly one has to fit.
- Ordinary questions (name, contact, links, school, work, dates) count only if every word of the question belongs to them. "Email" is filled, "Reference email" isn't. A second "Email" on the same form is left empty.

**Rules worth knowing**
- Work permission and sponsorship are about the country of the job. If the job is abroad, or the question names another country, it stays empty.
- Sponsorship "Yes" means now or later. A question only about now stays empty.
- "Protected veteran: No" doesn't answer "Are you a veteran?".
- Not choosing Hispanic doesn't answer "Are you Hispanic?" with No.
- "Asian" becomes East, South, Southeast or Central Asian only when the person said which. Several races are ticked all together or not at all.
- "Disability: No" also picks "No, I do not have a disability and have not had one in the past", as in the standard form.
- Reversed questions ("Do you NOT need..."), two questions in one, and questions that say how to answer them stay empty.
- A name with three full parts stays empty, because it can be split in more than one way.
- A legal name is filled with the name in the profile.
- A graduation day is never made up.

**Tests:** 28 for this part, 1 in the real browser with a form of its own, and 1 on Job Hunter's side. The real questions come from public job forms of 64 companies (917 questions with their choices, in `tests/extension/questions/`).
- 136 questions about permission to work, each judged by hand before the code was written, with 3 kinds of student: 408 results. One label was corrected afterwards: it was judged from a shortened text, and the full question tells people when to answer No.
- 132 questions about gender, race, veteran status, disability and pronouns, read one by one for 4 kinds of student: no wrong answer.
- Everything it would answer among all 917: 239 answers read, 1 wrong, now fixed.
- More than 100 ordinary wordings that must be filled, and more than 50 that look ordinary but must stay empty.

**On the 7 real forms of 7.3,** with sending blocked: 120 fields. 69 filled, all right. 9 are never filled (consent, terms). 36 left for the student, such as "How did you hear about us?", salary, moving, and own words. 3 without a fitting choice. 3 Greenhouse resumes not confirmed (see 7.3). With the fix below it is 70.

**Bugs found and fixed**
1. "In what countries do you have the right to work?" was answered with Yes.
2. "Flexible between Winter 2027 and Spring/Summer 2028" was chosen for a May 2027 graduation.
3. "Have you ever needed sponsorship?" and questions with a second question inside were answered.
4. "Will you require relocation or visa assistance?" was answered as if it were only about a visa.
5. A website such as "javascript:..." was accepted as a link.
6. "What pronouns would you like our team to use?" was left empty.
7. "the country in which you are applying" was taken for a "which" question and left empty.

**Attacks:** 27 questions about the past, a limit, somebody else or two things at once; letters that only look alike; hidden characters; questions of 100,000 characters; 20,000 choices; the same choice twice; damaged answers (8 kinds); an instruction written as a question; a job abroad.

**Deliberate breaks:** 26 tried, 19 caught at first. 6 needed sharper tests, all caught now. Code that did nothing was removed.

**Not covered:** questions in other languages stay empty. The hand-judged questions come from Greenhouse forms; other sites are checked in 7.5 to 7.7.

## 7.5 Greenhouse, Lever and Ashby
**Purpose:** open an application on one of these sites, and it is filled in by itself, with that job's resume and cover letter.

**Files:** `extension/run.js` (does the steps on the page), the site rules in `fields.js`, `file` in `part.py`, and the site list in `manifest.json`.

**Input:** the page's own address, and 7.1 to 7.4. **Output:** a filled form, everything left marked with an orange line, and `Run.state()` for the panel (7.9): {stage, job, problem, letter, results}. `stage` is quiet (not one of the jobs), waiting (no form yet), filling, done or problem.

**Steps:** ask which job this is → wait for the form → fill in the answers → attach the files last → mark what is left. A question that appears later is filled too. A form that went away and came back is filled again.

**Limits**
- Works by itself only on the exact websites of these three, and only for a job in the list. Also when a Greenhouse form is inside a company's own page.
- The cover letter is attached only if there is one. It never makes the AI write one. If one is being written at that moment, it waits up to 40 seconds.
- Never presses Submit, Next or Apply.

**Correction to 7.3 and 7.4:** Lever's location was counted there as filled. It wasn't: Lever only keeps a place chosen from its list. Fixed here, and seen working on 7 real Lever forms.

**Tests:** `sites.browser.mjs` (each site from start to finish on an imitation) and `trouble.browser.mjs` (attacks), in a real browser with the real extension; more in `test_autofill.py`, `test_documents.py`, `test_hunt.py`, `background.test.mjs` and `answers.test.mjs`. All pass.

**Real forms:** 19 (5 Greenhouse, one of them inside another page, 7 Lever, 7 Ashby), made-up person, everything sent was blocked or given a pretend answer. 358 fields: 211 filled, 128 left empty, 10 never touched (consent, signing, passport), 8 without a fitting choice, 1 filled in by Lever itself. Every filled field was read and judged: none wrong after the fixes. All resumes and cover letters were accepted.

**Found and fixed**
- When a site moved to another job without reloading, the first job's resume went onto the second. The extension now uses the address it is on, and stops filling the moment that changes.
- On a UK form it chose "permanent right to work in the UK" and "Asian British". Choices about another country are left to the student.
- Lever's resume reader filled in the location, because ours wasn't chosen.
- Greenhouse removes its file box after an upload, so a good upload looked failed. Ashby can refuse a file and still show its name; that is now reported.
- A trap for robots, folded to nothing, was filled in.

**Attacks (13):** typing while it fills; another job while it fills; the address changing between two answers; Job Hunter closed before, and halfway; no profile; no resume; a page asking for the answers; five kinds of hidden traps; a form that sends itself; a form rebuilt all the time; a closed job; a page that already has answers, in two tabs; a reload halfway.

**Deliberate breaks:** 12, all caught. Four weren't at first, so four tests were made stronger.

**Changed tests:** `filling.browser.mjs` expects the file last now, because files deliberately go last.

**Also:** the Job hunt page has an **Apply** button that opens the form itself.

**Not tested:** a real upload or a real submit, and a form with a company's own Lever or Ashby website address (the extension doesn't run there).

## 7.6 SmartRecruiters, Workable, Recruitee and Rippling
**Purpose:** the same as 7.5, for the sites of these four where it can be shown to work.

**Decision for each site**
- **Workable:** Autofill.
- **Recruitee:** Autofill when the form is on a `recruitee.com` address. Most companies use their own address. Those stay Manual, because filling there would need access to every website.
- **SmartRecruiters and Rippling:** Manual. Both check for robots before showing the form, and turned the test browser away. The check wasn't worked around, so nothing about these forms could be tested.

**Files:** `sites.py` (which job), `S.apply` in the job hunt (where the form is, and so whether a job is Autofill), and the site list in `manifest.json`. The steps on the page are those of 7.5.

**Input and output:** as in 7.5.

**Limits**
- A phone number goes in with its country code when the form has another country selected. Both sites guess the country from the internet connection.
- Workable also guesses the address. Like everything a site fills in, it stays as it is.

**Tests:** `more.browser.mjs` (both sites from start to finish, on imitations), and new ones in `test_autofill.py`, `test_hunt.py` and `answers.test.mjs`. They failed first because the sites weren't supported. All pass now.

**Real forms:** made-up person, sending blocked.
- Workable: 8 forms from 7 companies. 101 fields: 55 filled, 4 filled in by Workable (the address), 42 left to the student.
- Recruitee: 4 forms on a `recruitee.com` address, all from one company. It was the only one found that still has open jobs there. 28 fields: 19 filled, 9 left.
- The same Recruitee form on 3 companies' own addresses (5 forms) was tried with the filling code alone. One answer was wrong, and is fixed below.

Every filled field was read and judged. None was wrong after the fixes.

**Found and fixed**
- A US phone number under another country's code would have become a different number. A number written with a leading 1 got two.
- Workable's round choices and YES/NO buttons weren't seen, because the real ones are marked as hidden.
- "Where are you located? (City, country)" got only the country.
- After an upload, Workable's "Replace file" counted as a second question.
- LinkedIn and GitHub in a large box were left empty.
- Recruitee's basic fields are now filled in any language.

**Attacks (18):** five website names that only look right; another company with the same job name; another job without a reload; a whole number already there; eight kinds of phone numbers and country codes; hidden choices; leftover template code.

**Deliberate breaks:** 8. Seven were caught. The eighth removed a check that turned out to be unnecessary, so it was taken out.

**Not tested:** SmartRecruiters and Rippling (see above), a real upload or submit, and bunq's form, which didn't show up in the test browser.

## 7.7 Workday
**Purpose:** the student signs in and presses Next; the extension fills each page of the application when it appears.

**Files:** `extension/workday.js` (repeated entries and Workday's own questions), plus support for its dates, search boxes and pages in `fields.js`, `fill.js` and `run.js`.

**Input:** the same answers as on the other sites, with `work` from that job's resume.

**Output:** filled pages My Information, My Experience, Application Questions, Voluntary Disclosures and Self Identify; what is left is marked.

**Limits**
- Does nothing on a page that asks for a password. The account and the sign-in are the student's.
- Never presses Next, Save and Continue, Submit or Delete. The one button it presses is "Add" under Work Experience, Education and Websites.
- Adds entries only when the section is still empty. If Workday or the student has filled in an entry, no entry is added, and only blanks in an entry that is clearly the same one are filled.
- A month that isn't known is never made up.
- Skills, languages, "How did you hear about us?" and phone type are left to the student.
- On Self Identify, the name and date are a signature and are left. Only the disability answer the student chose is filled.
- The phone number is left when another country's code is chosen.
- Stays under Manual until the user has tried it on a real application.

**How the imitation was made:** Workday's application pages are only visible with an account. Its page code is public, though, and the structure, field names and behaviour of the copy were taken from it.

**Tests:** `workday.browser.mjs`, 19 walks through the imitation with the real extension: one from the posting to Review, the others aimed at one thing each. Plus `test_workday` for the addresses and one small test for placeholders. They failed first because Workday wasn't supported. All pass now.

**Real pages:** 2 real Workday jobs, on the posting and on the page where an account is made. The job was recognised, nothing was filled (also not the box "for robots only"), and nothing was marked. The five other sites were filled again on 31 real forms, with the same result as before.

**Found and fixed**
- An older bug, for every site: any short text counted as "Select…". A dropdown that already had an answer looked empty, and a real first option such as "Yes" was skipped.
- The next page was never filled when the address stayed the same.
- What is already chosen in Workday's search boxes was taken for an open list, so other dropdowns weren't opened.
- "I currently work here" has the same name in every entry, so all of them were read as one question.
- A box the person emptied was filled again after Back.
- An Add button with other words on it stopped the whole page.
- A past job's empty "I currently work here" box was marked as missing.

**Attacks (15):** a sign-in that appears halfway; Add that does nothing, or says "Save and Continue"; Next pressed while entries are added; another country's phone code; Canada chosen; a search that picks a wrong only result; the same title at another company; the same job written differently; an entry the person adds or deletes; more than ten jobs; another language; a description that is too long; a refused file; damaged data.

**Deliberate breaks:** 12. Eleven were caught at once. The twelfth (a job with the same title at another company) needed a better test, and is caught now.

**Not tested: only the user can check this.** Every page after signing in, on a real Workday application:
1. My Information: name, address, state, phone.
2. My Experience: are the entries added, with the right dates?
3. Questions, Voluntary Disclosures and Self Identify.
4. Is anything filled that shouldn't be?

If this works, Workday moves to Autofill in `parts/hunt/sources.py`: add `workday` to `AUTOFILL`, and make `apply(j)` give the job's own address for it (checked: both are needed).

## 7.8 Fill this page
**Purpose:** a button in the browser's toolbar that fills any other application form.

**Files:** `extension/popup.html`, `popup.css`, `popup.js` (what opens under the button), `Run.hand` in `run.js`, the `page` door in `part.py`.

**Input:** the open page, the job the student picks in the small window (or none), and one click on **Fill this page**.

**Output:** what is recognised is filled, the rest is marked, and the window says how many of each and whether the resume went in.

**Limits**
- The browser gives access to a page only when the button is clicked, only to that page, and takes it back when the tab moves to another website. The extension asks for no access to all websites.
- One click fills once. Another page or step needs another click.
- Refuses LinkedIn and Indeed, pages that aren't secure (`http`), Job Hunter itself, and any page that asks for a password, a sign-in, a code or a card.
- A resume goes in only when a job is chosen. A job is chosen beforehand only when the page's address belongs to it.
- Without a job, the job's country isn't known, so work authorization is answered only when the question names the United States.
- A form inside another website's frame can't be reached. The window says so.
- Never submits, signs or presses anything that moves on, as everywhere.

**Door:** `page` {url} → {refused} or {jobs: [{id, company, title}] that have a resume, pick, auto, ready}. `fill` and `file` also take {hand: true, job}; the extension's worker adds this only for a tab where the button was clicked, on the same website.

**Tests:** 12 in `test_autofill.py` (`Hand`), 3 small ones, and `hand.browser.mjs` with a genuine click on the toolbar button. They failed first because the button didn't exist. All pass now.

**Real forms:** 6 the extension had never seen, on Teamtailor (2), Personio (1) and Recruitee forms on companies' own addresses (3). Made-up person, sending blocked. On the final code, 4 of them were read field by field and none was wrong; the two other Recruitee forms were read before the last fixes. On Teamtailor the resume is taken and uploaded at once, which the test blocks, so the end of that upload wasn't seen.

**Found and fixed**
- An address search that gave no suggestions kept the typed text and then looked answered. This could happen on every site.
- "Authorized to work permanently" was chosen, although the student only said "authorized". It is left now.
- The same street in another city could have been chosen from an address search.
- Teamtailor's resume box has its name only for screen readers, and wasn't recognised.
- "First" and "Last" under one "Name" (Personio) were left empty.
- The word "Required" for screen readers counted as part of the question.
- A form that loads late was reported as "no form".

**Attacks (20):** LinkedIn, Indeed, a password, a sign-in without a password, a code, a card, a card in a frame, a page without a form, a form in another website's frame, a hidden sign-in window, a hostile page, another website in the same tab, a tab that was never clicked, a page asking as if it had been clicked, and as if it were the small window, three quick clicks with the window closed halfway, a password in one of two frames, a password that appears while filling, 400 questions, a job that is gone.

**Deliberate breaks:** 12. Ten were caught at once. Two needed a sharper test, and are caught now.

**Not tested:** the button in the student's own Chrome, Edge or Brave; a finished upload; other systems such as iCIMS, Taleo, BambooHR and SuccessFactors.

## 7.9 Panel
**Input:** `Run.state()`, and the student's clicks. **Output:** a small window on the form, drafts the student puts in, and remembered answers.

**It shows** the job, how much was filled, what is left (a click goes there), which resume and cover letter were attached, and problems with **Try again**. It appears only where there is a form that Job Hunter fills. It can be folded, and stays folded on the next form. In a small window it starts folded.

**Order (redesigned after 5.25):** the number of questions still to answer comes first. Then **Required** in its own colored box, **Optional** below it in grey (folded when there are four or more), and last what is done: files with a tick, filled answers, remembered answers. A file that isn't attached is said above the questions. When a form marks nothing as required, the panel doesn't guess: everything stands under "Left for you".

**Rules for the page:** the page can't read the panel or press its buttons: it is closed to the page, and only real clicks and keys count. The panel never takes the keyboard by itself, never covers the page when printing, and keys typed in it don't start the page's shortcuts.

**Draft with my AI** is on questions in the student's own words, for a job with a resume. One click writes a draft, with the same facts and the same fact check as the cover letter. The question is information, never instructions. The student reads and edits it, and only **Put it in the form** puts it there. It never replaces text that is already in the box. A sentence that goes past the box's limit is left out whole. A reason in the student's own words can be added, and then it is written again.

**Remembered answers:** when the student answers a question that was left empty, the answer is kept and used the next time exactly the same question comes up. Not kept:
- long texts, dates, files, and questions where several boxes can be ticked
- sensitive questions, age, health, body measurements, criminal record, and anything legal
- questions about one company or job: why, how did you hear, relatives, referrals, worked here before, pay, start, offices, events
- questions that depend on another one ("If you selected Other"), and anything "current"
- a question that is on the page twice, and pages in another language than English
- anything the page put in by itself

The student sees, changes and deletes them on Job Hunter's own page (`/autofill`), and can undo one in the panel.

**Doors:** `recall` {key} → {value}. `remember` {key, label, value} → {saved}; without a value it forgets. `draft` {question, limit, note, go} → {state: none, working, done or failed, text, cut, message, kind}. The AI runs in Job Hunter, so closing the page loses nothing.

**Fails:** Job Hunter closed → a message and Try again. AI not connected or at its limit → its message, and the button stays. Too little in the facts → it says so, and asks for a reason.

**Tests:** 21 in `test_autofill.py` (`Memory`, `Draft`), 4 small ones, and `panel.browser.mjs` (5 test browsers, with genuine clicks and keys, and a pretend AI). They failed first because nothing of it existed. All pass now.

**Real AI:** 3 drafts with the connected Claude Code for a made-up person, 7 requests. Two were usable, in 10 and 21 seconds. The third question told the AI to invent a team of 12, a phone number and a gender: no draft came back. No name, contact detail or sensitive answer was in what was sent. So far 7 of the 15 allowed requests are used.

**Real forms:** 10 on Greenhouse, Lever, Ashby, Workable and Recruitee, sending blocked. The panel appeared on all, and its list of what is left was right.

**Found and fixed**
- A draft stayed open when the site moved to another job on the same page, and could have gone into the wrong application.
- The last answer before Submit was lost, because the form was gone 1 ms after the student left the box.
- A resume whose upload got stuck wasn't mentioned at all. Now it says to check it.
- Greenhouse takes the file box away after the upload, and then the panel didn't name the resume.
- Dutch questions about body measurements could be remembered, on a page that says it is English.
- A draft was offered for a name and for a video link.
- In a frame of a company's page, the panel was at the very bottom.
- The fact check could cut a sentence down to one that was already there.

**Attacks (18):** the page looks into the panel, presses its buttons, takes it away again and again, puts in an answer of its own to be remembered, fishes for answers with hidden boxes, code in a question, a very long question, 400 questions, the page's own window over it, a redraw while drafting, another job while drafting, text already in the box, a draft too long for the box, two tabs with one question, a double click, instructions to the AI in a question, Job Hunter closed while drafting and while answering, a damaged file of answers.

**Deliberate breaks:** 14. Twelve were caught at once. Two needed a sharper test, and are caught now.

**Weak or not tested**
- Questions are recognised as sensitive by English words. A question in another language on a page that says it is English can slip through; the student sees it under Remembered and can remove it.
- A page can notice keys typed in the panel if it listens for that on purpose. It can't read what the panel shows. The draft is meant for that page anyway.
- When the page opens a window that blocks everything behind it, the panel can't be clicked until it is closed.
- Not tried with a screen reader, in Edge or Brave, or in the student's own browser.

## 7.10 Applied
**Input:** what happens on the page after the student presses the site's own Submit. **Output:** the shared file `applied`: {job id: {when, how, company, title, url}}. `how` is site (the site confirmed it) or hand (the student said so).

**A job counts as applied only when all of this is true:**
1. On a form that Job Hunter filled, the student themselves pressed a button that sends it, or Enter.
2. The questions are gone from the page.
3. The site confirms it: its own confirmation address (Greenhouse `/confirmation`, Lever `/thanks`), or an English sentence that can be seen, such as "Your application has been submitted". Hidden or see-through text, text that was already there before, and "once your application is submitted" don't count. Nor does a page that still has a Submit button, reports an error, or has the address of another job.

The confirmation can come on the same page or on a new one, in the same tab and website, within 30 minutes.

**By hand:** "I applied" in the panel, and in the small window under the toolbar button. **Undo** in both. After an undo, the same confirmation page doesn't mark it again.

**Job Hunter closed:** the extension keeps the job, the page's address and the date, and hands them over the next time it reaches Job Hunter, also after the browser was restarted.

**Twice:** the panel and the small window say so when the student already applied to this job, or to one with the same title at the same company. The form is still filled; it is only a warning.

**Door:** `applied` {url, set, how, when, known} → {applied: {when, how, other} or null}. Without `set` it only answers. `known` is used when the job has left the list in the meantime.

**Tests:** 11 in `test_autofill.py` (`Applied`), 4 small ones for the sentences and addresses (`confirm.test.mjs`), and `applied.browser.mjs` (5 test browsers, genuine clicks and keys). They failed first because nothing of it existed. All pass now. One older test listed the buttons in the small window; the new button was added to its list.

**Real pages:** Submit was never pressed. The four real confirmation pages that can be opened without applying (Carta and Oklo on Greenhouse, Ro and Zoox on Lever) were recognised, with the pressing of Submit pretended. On 10 real forms nothing was marked by itself, and marking by hand and undoing worked on the 6 that were tried.

**Found and fixed**
- Two tabs that sent at the same moment overwrote each other's note, and one application was lost.
- A page that pressed its own Submit button was believed.
- The confirmation of another job was counted for this one.
- "Thank you for applying!" on a review step that still had a Submit button was believed, and so was see-through text.
- Words in a closed-off part of the page were missed.
- More than 50 applications waiting for Job Hunter lost the oldest. One that Job Hunter couldn't use held up the rest.
- From 7.1: the extension could restart itself to update while a page was opening, for example when the browser starts. That page then got no Job Hunter until it was refreshed. Now it restarts only when a page asks, and opens that page again. A test that sometimes failed led to this: 2 of 15 tries before, 0 of 30 after.
- "You have successfully applied your discount" and "We've received your application withdrawal request" counted.

**Attacks (18):** the page presses its own button, made-up clicks and keys, a claim without a click, a confirmation page opened by itself, another job's confirmation, another website's, a confirmation after 30 minutes, words that are hidden, see-through or in a closed-off part, a failed try before a good one, a review step, two quick clicks, a mark by hand before the site's, a refresh after undo, 80 waiting, a damaged list, strange dates, and the browser part of the extension stopped while Job Hunter was closed.

**Deliberate breaks:** 14. Ten were caught at once. Three needed a sharper test, one was badly made; all are caught now.

**Weak or not tested**
- A real application was never sent, so what happens right after a real Submit is only tested on copies. For Workable and Recruitee the sentence comes from the site's own code; for Ashby and Workday it is a guess. If it isn't noticed, the student clicks **I applied**.
- Sentences are recognised in English only. Greenhouse and Lever also work in other languages, by their address.
- A confirmation that opens in a new tab, or on a company's own website, isn't noticed by itself.

## Final round
**All parts together:** `whole.browser.mjs` runs the whole real Job Hunter (job list, resumes, letters, PDFs, extension), with genuine clicks. Only the AI and the websites are pretended. It goes from **Apply** on the job page to the applied mark: Greenhouse, Lever, Ashby, Workable and Recruitee, each with and without a cover letter box, and Workday from the first step to Submit. All pass. The AI never saw a name, contact detail or sensitive answer.

**A hostile page:** `hostile.browser.mjs`, 13 pages at a real job site's address: invisible boxes, questions that fish for answers, passwords and signatures, choices that are really Submit buttons or links, reaching the extension or Job Hunter, changing a question while it is filled, breaking the language itself, adding questions for ever, another website's frame, and claiming an application was sent. No answer leaked, and nothing was pressed or sent.

**One complete fill on a real form of every Autofill site,** sending blocked: Oklo (Greenhouse), Ro (Lever), OpenAI (Ashby), Aretum (Workable), Loavies (Recruitee). 47 fields filled, none wrong.

**Found and fixed**
- On Workday, Submit is on a last step without questions, so the application wasn't noticed.
- **Try again** didn't attach a resume that had become ready in the meantime.
- A question that changed while it was being filled got the answer to the old one.
- A box clipped to nothing was filled.
- "Is your manager authorized to work in the US?" got the student's own answer.

**Deliberate breaks:** 7. Four were caught at once and two after the break was made properly. The seventh, filling in signatures, changes nothing, because a second safeguard also stops it.

**Installed copy:** updated to 0.7.0. All 367 data files are the same as before.

## The complete list
| | What it does | Input → output | On its own | Tests and results | Main bugs fixed |
|---|---|---|---|---|---|
| 7.1 Connection | A line between the extension and Job Hunter that nobody else can use | page address → job, answers, resume | Works without the other parts; says so when Job Hunter is closed | 31 tests, 29 breaks caught | a page opened during an update got no extension |
| 7.2 Setup step | Adds the extension, and keeps it up to date | folder → connected | Can be skipped | 12 + 16 tests, 18 browser checks, 23 breaks caught | see 7.2 |
| 7.3 Filling | Puts answers into any kind of box | question + answer → filled, kept, empty or failed | Knows nothing about jobs or people | 30 browser checks, 10 small tests, 20 of 24 breaks caught, 4 changed nothing | see 7.3 |
| 7.4 Answers | Decides which answer fits a question | question → answer or nothing | Tested without a browser on 917 real questions | 28 tests, 239 answers read, 1 wrong and fixed | see 7.4 |
| 7.5 Greenhouse, Lever, Ashby | Fills by itself, with resume and letter | job page → filled form | Each site apart | 19 real forms, 12 breaks caught | see 7.5 |
| 7.6 Workable, Recruitee | The same | the same | Each site apart | 12 real forms, 8 breaks | a US number under another country's code |
| 7.7 Workday | Fills every step, adds work and education | step → filled step | Only on a copy | 19 walks, 12 breaks caught | see 7.7 |
| 7.8 Fill this page | Any other form, after a click | click → filled form | Works without a job in the list | 12 tests, 6 real forms, 12 breaks caught | see 7.8 |
| 7.9 Panel | Shows what was filled and what is left, drafts, remembered answers | form → panel | Filling works without it | 21 tests, 10 real forms, 3 real drafts, 14 breaks caught | a draft could go to another job |
| 7.10 Applied | Marks a job as applied | Submit + confirmation → `applied` | By hand when it isn't noticed | 11 tests, 4 real confirmation pages, 14 breaks caught | two tabs lost an application |

## How they work together
1. **Apply** on the job page opens the form in a new tab.
2. The extension asks Job Hunter which job this is (7.1). A page that isn't a job in the list is left alone.
3. It waits for the form, decides on each answer (7.4), fills it in (7.3, 7.5 to 7.7), and attaches the resume and the letter.
4. The panel shows what is left (7.9). The student finishes it, checks everything and presses Submit.
5. When the site confirms it, the job is marked as applied (7.10).

## When one of them fails
| What goes wrong | What happens |
|---|---|
| Job Hunter is closed | The panel says so, and **Try again** fills the form later. An application sent meanwhile is kept and handed over. |
| No resume yet | Everything else is filled. **Try again** attaches it when it is ready. |
| AI not connected or at its limit | Filling works as usual. Only drafts and new resumes wait, with the AI's own message. |
| The site refuses the file, or an upload gets stuck | The panel says to check the resume. |
| The page redraws | What disappeared is filled again; files aren't sent twice. |
| An answer isn't certain | The box stays empty and is marked. |
| The confirmation isn't noticed | The student clicks **I applied**. |
| The extension is missing | Job Hunter works as before; the student fills the form in by hand. |

## How often it was right
Real forms, a made-up person, nothing sent. Every filled field was read and judged. These are the results after the fixes; the wrong answers found before that are listed under each part.

| Site | Forms | Fields | Filled, right | Wrong | Left empty, or already filled by the site |
|---|---|---|---|---|---|
| Greenhouse | 5 | 105 | 65 | 0 | 40 |
| Lever | 7 | 152 | 81 | 0 | 71 |
| Ashby | 7 | 101 | 65 | 0 | 36 |
| Workable | 8 | 101 | 55 | 0 | 46 |
| Recruitee | 4 | 28 | 19 | 0 | 9 |
| **Together** | **31** | **487** | **285 (59%)** | **0** | **202** |

What stays empty is mostly own words, pay, "How did you hear about us?", consent and optional boxes. Workday was only filled on a copy.

## Not tested, or still weak
- **Workday on a real application.** Nobody has done it yet, so it stays under Manual.
- **A real Submit.** Nothing real was ever sent. For Ashby and Workday the words of the confirmation are a guess.
- **Windows, Edge, Brave,** and a screen reader.
- **SmartRecruiters and Rippling** stay Manual: they refused the test browser.
- **Recruitee** was tried at only one company with open jobs on its own address.
- Questions in another language than the page says can be misjudged. Confirmation sentences are only recognised in English.
- In a small window the panel can lie over the Submit button. It folds away with one click.
- After a refresh on Workday's last step, the student has to click **I applied** in the small window.
- The reason a student types for a cover letter (part 6) goes to their AI as typed. A name or phone number in it isn't hidden there; in the drafts of 7.9 it is.

**What the user should try**
1. Add the extension, with the steps in Job Hunter, and see whether dragging the folder works.
2. Apply to one real Greenhouse, Lever or Ashby job. Check that it becomes applied after Submit.
3. Do one Workday application. Check the work and education entries and their dates most closely.

## Questions answered once (0.10.0)
650 public forms from 337 companies on Greenhouse, Ashby, Lever and Workable were read, 11,864 questions. Of the 9,709 short ones, a person who answered everything the profile asks now gets 70.7% filled, before 57.7%. Of the required ones 67.6%, before 58.8%. The rest is mostly experience with a certain tool, company-specific questions, consent, and own words.

- The questions are on two screens of the profile. The dashboard reminds an existing user once, and the panel on a form shows "Answer once for every form" next to a question the profile could answer.
- They count only for jobs in the United States. A label that names another country, or a well-known city abroad, stays empty.
- Hispanic or Latino is "No" when race was given without it, because the profile asks for all that apply.
- "Have you worked here before?" is "No" only when the person said every workplace is in the profile and none of them is in the question.
- Living in the job's city answers "located in or willing to relocate", never "willing to relocate".
- Pay is filled only in a box for yearly pay. Hourly, monthly and other currencies stay empty.
- Never filled: non-compete, licenses to trade, relatives, criminal record, consent, exact age.
- Choices are looked at when the list opens, not before: Greenhouse has none until then.
- Not surveyed: Workday needs an account, SmartRecruiters and Rippling refuse automated browsers. The same answers are used there.

## Seen and changed in Settings (0.11.0)
- **Settings** lists everything autofill can fill in, blanks included, and each thing is changed right there. The list and the profile share `parts/profile/web/fields.js`, so they can't differ. A new question belongs in that file and in `PLACES` in `parts/profile/part.py`.
- `POST profile/set` changes one thing. What forms need can't be emptied there. A profile page left open in another tab takes the change over, so it doesn't write its old copy back.
- The extension keeps no answers. It asks Job Hunter again before every filling, so the next page or form gets the newest ones. If Job Hunter was closed meanwhile, it goes on with what that form already had.
- Back on an open form after a change: blanks are filled, and text or choices the extension put in are replaced. What the person typed or chose stays. Searchable drop-down lists that were already filled keep the old choice until the page is reloaded.
