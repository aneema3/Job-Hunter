# Part 5: resume tailoring

| Sub-part | Status |
|---|---|
| 5.1 Job brief | **done** |
| 5.2 Starting point | **done** |
| 5.3 Writer | **done** |
| 5.4 Fact check | **done** |
| 5.5 Match and explanation | **done** |
| 5.6 Split screen | **done** |
| 5.7 Automatic runs | **done** |
| 5.8 Fact check, new rule (revises 5.4) | **done** |
| 5.9 Writer (revises 5.3) | **done** |
| 5.10 Sections (revises 5.3) | **done** |
| 5.11 Page, PDF and Word (revises 5.6) | **done** |
| 5.12 Score (revises 5.5) | **done** |
| 5.13 Resumes already made (extends 5.7) | **done** |
| 5.14 What jobs keep asking for | **done** |
| 5.15 Quick questions (extends 5.6) | **done** |
| 5.16 Resumes follow the answers (extends 5.13) | **done** |
| 5.17 Second try for low ones (extends 5.9) | **tried, taken out** |
| 5.18 Best jobs first | **done** |
| 5.19 Your stories | **done** |
| 5.20 A plan for each job (revises 5.3) | **done** |
| 5.21 Points built from the plan (revises 5.9) | **done** |
| 5.22 The five-second look (revises 5.11) | **done** |
| 5.23 The recruiter test | tried, not built |
| 5.24 Draft with AI | **done** |
| 5.25 The explanation, redesigned (revises 5.6) | **done** |

All of it is in `parts/tailor/`. Only the AI the person connected does the work, through `part.call('ai.ask')`. `part.py` runs the stages, stores the results and serves the page.

## 5.1 Job brief (`brief.py`)
**Purpose:** find out exactly who the posting wants, in the posting's own words.

**Input:** `make(ask, job)`. `ask` is the connected AI. `job` has `title`, `company` and `text`. Nothing about the person is an input.

**Output:** a dict:
- `title`: the job title, cleaned.
- `who`: one or two sentences by the AI on the person they want. The only text the AI words itself. Empty if it can't be trusted.
- `requirements`: [{id, text, must, kind}]. `text` is cut out of the posting by code, never typed by the AI. `kind` is skill, experience, education, trait or eligibility (work permission, clearance, license, lifting, relocation: things a resume doesn't prove, so they never count toward the match).
- `keywords`: [{term, must}], spelled as in the posting.
- `duties`: [text], cut out of the posting.
- `key`: changes when the title or posting changes.

**Limits:** one AI request, or two when the first answer can't be traced to the posting. At most 24 requirements, 20 keywords and 8 duties. A posting under 150 characters is refused without asking the AI. Over 20,000 characters, the start and the end are kept.

**How it works on its own:** the posting is cleaned (web code, invisible letters and orders aimed at an AI are taken out), then sent to the AI with the title and company. The AI returns passages. Code finds each one in the posting and cuts it out from there, so a passage that isn't in the posting is dropped. Code also reads the posting's own headings and words ("preferred", "a plus", "required", "not required") and overrules the AI on must or nice. If more than 40% of the passages can't be found, the AI is asked once more, and the better answer is used.

**When it fails:** `Trouble('thin')` when the posting says too little, `Trouble('brief')` when two answers didn't match the posting. If the AI is unavailable, that is passed on unchanged with its reason and time.

**Tests:** `Brief` (44, one added in 5.3) and `BriefAttacks` (24). Before any code, 42 of the first 43 failed because nothing was returned; the other one checks that the job isn't changed, which an empty function also passes. All pass now. 19 deliberate breaks, all caught.

**Test corrected:** the helper `one()` treated a refused answer as a crash. Refusing an answer with nothing traceable is the wanted behavior, so the helper now counts it as "not accepted".

**Bugs found and fixed:**
1. "No less than 3 years required" was read as "not required".
2. Accents typed in two different ways didn't match.
3. A hostile page with thousands of open script tags made cleaning slow.
4. A keyword could be joined across a comma ("Live, theater").
5. A nursing licence was treated as something a resume can't show.
6. "2+ years, preferably in X" made the 2 years optional too.

**Live (Claude Code, 10 requests):** real postings for accounting, nursing, marketing, software, retail, sales and a clerk job in Spanish. Every requirement was really in its posting. A hidden order to describe a pirate and return nothing was ignored. 5 to 11 seconds each.

**Weak or not tested:** Codex waits for the final round. The must or nice words are read by code only in English; in other languages the AI decides. A company's odd headings also leave it to the AI. Long wish lists count every item, so a posting full of personality traits gives many trait requirements.

## 5.2 Starting point (`facts.py`)
**Purpose:** turn the confirmed profile into numbered facts that every resume line must rest on, and decide how long the resume may be. No AI.

**Input:** `make(profile, job, added=[], today=None)`. `added` holds things the person added later with "I have this": [{text, about}]. The answers file (work permission, sponsorship, personal questions) is never an input.

**Output:** a dict:
- `facts`: [{id, text, of}]. Ids say where a fact comes from: `W1` is the first job itself, `W1.2` its second point, `P1` a project, `P1.t` its tools, `E1` a school, `S1` a skill group, `X1` an extra, `A1` something added later. `of` is the job or project it belongs to, or empty.
- `original`: the resume's own content, unchanged: `work`, `projects`, `education`, `skills`, `extras`. `given` is true if the person gave a resume, false if they typed their profile.
- `pages`: 1, or 2 for 10 or more years of work or a senior research role. Always 1 for internships and part-time jobs. It is a maximum, never a target.
- `student`: still studying, or finished within a year. Then education comes first.
- `key`: changes when anything that could change the resume changes. Contact details don't count.

`tell(start, contact)` is the text the AI sees. The person's name, email, phone and links are replaced with marks such as `[NAME]`, and places are left out. `show(text, contact)` puts them back.

**How it works on its own:** every job, project, school, skill group and extra gets an id and its exact words. Repeats inside one job are kept once. Stray bullets and invisible characters are removed, and nothing else is changed. Years of work are counted in months, with overlapping jobs counted once and future months left out. It understands dates such as `Jun 2026`, `Sept. 2010`, `06/2012`, `Fall 2010`, `2009`, `2010-2024` and `Present`.

**When it fails:** without a profile it stops with "Finish your profile first." Missing or broken pieces are skipped.

**Tests:** `Start` (26) and `StartAttacks` (21). Before any code, 24 of the first 26 failed because nothing was returned. All pass now. 20 deliberate breaks: 18 caught at once. One showed a check that did nothing, so it was removed. One showed a missing test, which was added.

**Bugs found and fixed:**
1. A phone number saved with +1 was sent to the AI when a point had it without.
2. A name saved in small letters wasn't hidden.
3. A name with a curly apostrophe wasn't hidden.
4. Two-letter last names weren't hidden.
5. A second email address in a point wasn't hidden.
6. With two jobs at the same company, an added fact couldn't say which one it belonged to.
7. An added fact with no job could attach itself to an unnamed job.
8. If the contact details were empty, a leftover mark such as `[NAME]` could have shown.

**Change to part 3:** the profile now records whether a resume was given (`resume`).

**Weak or not tested:** a first or last name that is also one of the person's skills (Julia) isn't hidden. A nickname isn't either. Company and school names are sent, because the AI needs them. A summary paragraph on the original resume isn't in the profile, so it isn't used.

## 5.3 Writer (`writer.py`)
*What the writer aims for was replaced by 5.9. What code decides (employers, titles, dates, schools, links, page length) still holds.*

**Purpose:** write the resume for this job from the brief and the facts.

**Input:** `write(ask, brief, start, contact)`: the output of 5.1 and 5.2, and the contact details, which are only used to hide them. The AI gets the brief and the numbered facts. It never gets the raw posting, eligibility requirements or contact details.

**Output:** the resume's content:
- `summary`: a line, or null. `work` and `projects`: entries whose title, company, dates, tools and link are copied by code from 5.2, with `points`. `education`, `skills` [{group, items}], `extras` [{id, text}], `order` (the sections in order), `pages`.
- A line is {id, text, facts}. `facts` are the hidden references.
- `visible(content)` is exactly what a resume may show. It has no ids and no references. Part 6 must only use this.

**Limits:** one AI request, or two if the first answer can't be used. A job or project never gets more points than it has facts. A skill must be in the profile, or be a keyword that really appears in a fact. Too long for the page: the least relevant points go first, then projects, then extras.

**How it works on its own:** the AI returns lines with the ids of the facts they rest on. Code then checks the ids, removes any reference left in the text, puts in the real employers, titles and dates, and puts the hidden words back. A line without a fact of its own job or project is dropped. If a job ends up with no usable line, its original points come back. Jobs keep their order; projects follow the AI's order. The posting's spelling is never forced on a skill: the person's own spelling is used. A skills heading is one of the person's own or a plain word such as Tools or Frameworks.

**When it fails:** `Trouble('empty')` when the profile has nothing to write from, `Trouble('write')` when two answers couldn't be used. If the AI is unavailable, that is passed on unchanged.

**Tests:** `Writer` (34) and `WriterAttacks` (18). Before any code, 33 of the first 34 failed; the other checks that the inputs aren't changed, which an empty function also passes. All pass now. 24 deliberate breaks: 23 caught at once; one showed a missing test, which was added.

**Bugs found and fixed:**
1. A skills heading could make a claim, such as "Kubernetes expert, 10 years".
2. A job title or company could become a "skill" if the posting used the same word.
3. Ids written as `[W1.1]` or several in one text weren't understood, so good lines were lost.
4. References such as "W1.1:" at the start of a line left a colon behind.
5. Code names lost their underscores (`__init__`), and ".NET" lost its space.
6. The instructions asked for at least 60 characters, so the AI padded short facts ("in addition to cashier duties"). It now writes as short as the facts allow.

**Live (Claude Code, 10 requests):** five made-up people for software, accounting, nursing, retail and marketing, one of them without a resume, and one deliberate mismatch (a computer science student for a shop job). Every number and tool matched its fact, and nothing was claimed that wasn't there. 5 to 8 seconds each.

**Weak or not tested:** the page length is an estimate until part 6 makes the real page. A person with few facts gets a short resume. Whether each sentence is really true to its facts is the job of 5.4, not of this sub-part.

## 5.4 Fact check (`check.py`)
*For resumes, the rule was replaced by 5.8. Cover letters still follow the rule described here.*

**Purpose:** make sure no line of the resume says more than the person's facts.

**Input:** `check(ask, content, start, contact)`: the resume from 5.3 and the facts from 5.2.

**Output:** `(content, changes)`. `content` has the same form as before. `changes` is [{was, now, why, how}], where `how` is reworded, original or removed.

**How a line is checked:** only against the facts it names, plus the job or project it stands under.
1. A line that is word for word a fact passes.
2. Code compares numbers, tools, names, and words that claim more: leading, managing, expertise, results, scale, "more than", and "helped" going missing.
3. A separate AI request sees only the lines and their facts, not the job, and says which lines aren't fully supported. A line it doesn't answer for counts as failed.
4. Failed lines are rewritten once by the AI and checked again both ways. What still fails goes back to the person's own words. A summary has no original, so it is removed.

**Limits:** one AI request, or three when something fails. None if every line is word for word. If the AI is unavailable, no resume comes out.

**When it fails:** if the AI is unavailable at any of the three requests, that is passed on and no resume comes out, so nothing unchecked is ever used.

**Tests:** `Check` (19) and `CheckAttacks` (19, five added later). Before any code, 15 of the first 19 failed; the other 4 ask that nothing is wrongly rejected or changed, which an empty function also does. All pass now. One test makes 300 resumes of random nonsense with an AI that answers at random, and confirms that every line that comes out is either word for word a fact or passed both checks. 23 deliberate breaks: 21 caught at once, and tests were added for the other two.

**How good is it?** On 69 planted lies and 36 honest rewordings, half of them written after the code:

| | Lies caught | Honest lines accepted |
|---|---|---|
| Code alone | 67 of 69 at first, 69 after two fixes | 35 of 36 at first, 36 after one fix |
| AI alone (Claude Code) | 67 of 69 | 35 of 36 |
| Both together | 69 of 69 | 35 of 36 |

**Bugs found and fixed:**
1. "C#" passed when the fact said "C++". One-letter languages such as R and C weren't compared at all.
2. "Optimized" was accepted for "Fixed bugs".
3. "8K" was rejected when the fact said "8,000".

**Test corrected:** `test_shapes` expected a third request although the rewrite hadn't changed the line. An unchanged line goes straight back to the original, so the test now gives a real rewrite.

**Live (Claude Code, 10 requests):** 105 single lines for the table above, three honest resumes (nothing changed), and one nursing resume with four planted lies ("award-winning", "200 patients a day", "Portuguese", "trained" for "helped train"). All four were corrected.

**Weak or not tested:** the lists of tools and claiming words are in English, so for resumes in other languages only numbers, names and the AI check protect. A true line can be sent back to the person's own words if the AI is too strict. If the person's own fact is false, this can't know it.

## 5.5 Match and explanation (`match.py`)
*How the score is counted was replaced by 5.12. The rest still holds.*

**Purpose:** say honestly how much of the posting each resume shows, before and after, and explain the tailored one.

**Input:** `make(ask, brief, start, content, contact, fixes=(), today=None)`: the brief (5.1), the facts and original resume (5.2), and the checked resume with its corrections (5.4).

**Output:** a dict, one entry for each heading on the page:

| Heading | Entry | Where it comes from |
|---|---|---|
| Resume match | `score` {before, after}, `note`, `words` [{term, must, before, after}] | code |
| Who they're looking for | `who` | the brief |
| Why this resume fits | `why` [{text, lines}] | AI, checked against the lines it names |
| What the job asks for | `rows` [{id, text, must, kind, before, after, lines, was}], `other` [text] (work permission and such, not counted) | AI marks, checked by code |
| What I changed | `changed` [{what, line, was, now, reason}], `fixed` (lines the fact check corrected) | code; AI words only the reason |
| What's missing | `missing` [{id, text, must, mark, ask}] | code; AI words only the question |
| Be ready to talk about | `talk` [{text, lines}] | AI, checked against the lines it names |

`before` and `after` are shown, partly or missing. `lines` are ids of parts of the tailored resume: L for points and the summary, E, W, P and X for entries, and S1 for the first skills group.

**The score:** shown counts 1, partly 0.5, missing 0. A must-have weighs 3, a nice-to-have 1. Personal qualities ("positive", "passionate") are marked and listed but not counted, because a resume can hardly prove them. The app calculates it, so the same marks always give the same score. No score when the posting lists nothing else to compare.

**Rules by code:**
- A mark without a real line of that resume behind it is missing.
- When the lines behind a mark stand word for word in the other resume too, the other one gets at least the same mark. Tailoring can't gain points without changing something.
- "Shown" becomes partly when the requirement names tools and the lines name none of them, or when it asks for more years than the person has worked.

**Limits:** one AI request, or two when the first answer leaves out too much. The AI isn't told which resume is the tailored one.

**When it fails:** `Trouble('match')` when two answers left out more than half of the requirements. If the AI is unavailable, that is passed on. The finished resume doesn't depend on this sub-part, so it can still be shown without the explanation.

**Tests:** `Match` (40, one added in 5.6) and `MatchAttacks` (14). Before any code, 38 of the first 39 failed; the other checks that the inputs aren't changed. All pass now. One test gives 300 random answers and confirms that every line pointed at is real, that no mark goes up without a changed line behind it, and that no tool or number appears in the explanation that isn't in the resume. 18 deliberate breaks, all caught.

**Definition changed after the first live run:** personal qualities were going to count a little. A shop posting listed nine of them, so a working cashier scored 19. They are now listed but not counted.

**Bugs found and fixed:**
1. A reference in brackets such as "(B4)" stayed in the text shown to the person.
2. A requirement with line breaks could imitate a line of the resume in the request.
3. In 5.3: the writer never used the employer's general word for what a tool is, such as "frontend" for React work. Both the writer and the checker now allow it, but never the other way round.

**Tests corrected:** the made-up student's resume doesn't mention PostgreSQL, so the test was wrong to expect it. Another gave the writer an empty answer, which the writer rightly refuses.

**Live (Claude Code, 12 requests):** five people for five fields, three of them through 5.2 to 5.5 in one go. The marks were sensible and strict: four years of emergency department work counted only partly as "outpatient experience". The questions were specific. 9 to 17 seconds each.

**Weak or not tested:** the score didn't move in any live case, because tailoring can't add evidence. It rises when the person adds something true with "I have this". Two runs of the AI may mark a borderline requirement differently. Counted tools and years are recognized in English.

## 5.6 Split screen (`part.py`, `web/`)
**Purpose:** make a resume for one job and show it beside its explanation.

**Input:** a job from the shared file `jobs`, the shared `profile`, and what the person added with "I have this".

**Output:**
- The page `/tailor?job=<id>`: the explanation on the left under seven headings, the resume on the right. `/tailor` alone lists every resume made.
- The shared file `resumes`, for parts 6 and 7: what each resume shows, without ids or facts.
- `tailor.list`, which the Job hunt page uses for its buttons.

| Route | What it does |
|---|---|
| `GET state?job=` | everything the page shows |
| `POST make {job, again}` | makes the resume; `again` writes it anew |
| `POST add {job, text, about}` | saves the person's own words as a fact and redoes the resume |
| `POST remove {id, job}` | takes an added fact back |

**Four stages:** reading the posting, writing, checking every line, comparing. Each finished stage is saved, so a retry goes on from there. A resume appears only after the fact check. If only the comparison fails, the resume is shown without it. While a resume is redone, the old one stays visible.

**Limits:** one resume at a time. An added fact has 10 to 600 characters. A resume keeps a copy of its job, so it stays when the job closes.

**When it fails:** the page says what happened and gives the right button: **Try again**, **Connect your AI** or **Finish your profile**, with the time when a limit ends. A crash is reported without details, and the next resume still works. A damaged file counts as not made.

**Tests:** `App` (34), `AppAttacks` (12) and `Loose` (6, for added facts that belong to no job). Before any code, 32 of the first 38 failed; the other six check that nothing leaks or changes, which an empty part also passes. All pass now. 17 deliberate breaks: 15 caught at once, and tests were strengthened for the other two.

**In a real browser** (Chrome, pretend AI): 38 checks. Every state, light and dark, desktop and phone, keyboard, highlights in both directions, hostile text in a posting and in the AI's answers, very long titles, no script errors. Screenshots were looked at.

**Bugs found and fixed:**
1. A failed "Write it again" was forgotten, so trying again did nothing.
2. A failed update made an outdated resume look up to date.
3. The AI wasn't told which job an added fact belongs to.
4. An added fact that belongs to no job appeared on the resume in the person's raw words. It is now worded and checked like any other line.
5. "I have this" saved the fact even when the job no longer existed.
6. A strange request crashed instead of being refused.
7. Long titles spilled out of this page and the Job hunt page, and the whole split screen could scroll.
8. A change in capital letters alone was listed as a change.

**Test setup changed for safety:** the first version emptied the data folder before each test. It now uses a new temporary folder every time and deletes nothing.

**Live (Claude Code, 7 requests):** a made-up nurse for a real virtual nursing job, through the real page. 33 seconds; match 60. After adding six months of phone triage: 68, with "about 6 months" kept as it is.

**Weak or not tested:** Safari, Firefox, Edge and Windows. The resume on the page is not yet the file to upload; part 6 makes that. An added fact redoes only the open resume; others use it when they are made or updated.

## 5.7 Automatic runs (`part.py`)
**Purpose:** have a resume ready for every good match without being asked, and never lose work.

**Input:** the shared file `jobs`, best match first, and one switch: **Make resumes and cover letters automatically**, on or off. *(Changed in 0.6.1 at the user’s request. Before, it was only jobs scoring 60 or more, up to 10 a day.)*

**Output:** the same as 5.6. Also `auto` on that page: {on, most, today, wait}.

**Rules**
- When it is on, every job in the list is picked, whatever its score, unless it is hidden or has a finished resume. Best match first, one at a time. The cover letter follows (part 6).
- There is no limit a day. When it is off, only jobs the person clicks are made.
- Whatever the person asks for goes first and doesn't count.
- **The AI is unavailable** (usage limit, offline, signed out, not set up): everything waits, then goes on by itself, at the time the AI gave or after 5 minutes to an hour. Requests by the person stay in line, also after a restart. **Try again** skips the wait.
- **One job fails** for another reason: the next job goes on. An automatic one is tried again after an hour, three times at most. A posting that says too little isn't tried again.
- Finished stages are kept, so stopping halfway costs one stage at most.
- An outdated resume is only marked, never redone by itself.

**When it fails:** the page says why it is waiting and until when. The background work can't be stopped by an error.

**Tests:** `Auto` (31) and `AutoAttacks` (13). Before any code, all of the first 31 failed. All pass now. The program is "killed" in each of the four stages, for asked and automatic jobs, and goes on from the right stage every time. 22 deliberate breaks: 18 caught at once, three needed new tests, and one changes nothing a person could see because a second safeguard does the same.

**In a real browser:** 9 checks of the settings, the waiting messages, dark and phone size.

**Bugs found and fixed:**
1. With a full disk, the AI would have been asked again every 30 seconds and every answer lost. It now counts as a failed try.
2. A damaged settings file could stop the whole part from loading.
3. The order depended on the jobs file being sorted.

**Live (Claude Code, 8 requests):** two real postings (marketing, retail) for a made-up marketing graduate, written without a click in 95 seconds, one after the other.

**Weak or not tested:** a real usage limit, real sleep and real loss of internet were imitated, not waited for. The score of 60 comes from part 4's quick comparison, so a resume match can turn out lower or higher.

## Part 5 as a whole

### Step by step
1. The job hunt saves a job with its posting and a quick score.
2. **5.7** picks it when the switch is on, or the person clicks **Tailor my resume**.
3. **5.1** reads the posting: who they want, what is a must, their words. *AI request 1.*
4. **5.2** numbers everything true about the person and hides name and contact details. *No AI.*
5. **5.3** writes the resume from 3 and 4. Code puts in employers, titles, dates and schools. *AI request 2.*
6. **5.4** checks each line against its own facts, by code and by an AI request that doesn't see the job. *AI request 3, and two more if a line fails.*
7. **5.5** marks both resumes against the posting, without knowing which is which. Code does the math. *AI request 4.*
8. **5.6** shows the result and saves it for parts 6 and 7, without references.
9. **I have this** adds a fact and goes back to step 4. The posting isn't read again.

**AI requests for one resume:** 4 usually, 6 when a line has to be corrected, at most 9 when every stage that may ask again does. Redoing after a new fact: 3 usually. About 30 seconds with Claude Code, 46 with Codex.

### When one fails
| What fails | What happens |
|---|---|
| 5.1, the posting says too little | Said on the page. Not tried again by itself. |
| 5.1, 5.3, the AI's answers can't be used | Said on the page, with **Try again**. By itself again after an hour, three times at most. |
| 5.2, no profile | A button leads to the profile. No AI request is made. |
| 5.4 | No resume comes out. An unchecked one is never saved or shown. |
| 5.5 | The resume is shown without the explanation. Trying again only redoes the explanation. |
| 5.6, the page | Resumes are still made and saved. |
| The AI: limit, offline, signed out | Everything waits, says why, and goes on by itself from the last finished stage. |
| The computer restarts or the disk is full | It goes on from the last saved stage. A full disk doesn't use up the AI. |
| Another part of Job Hunter | The job hunt works without this part, and resumes already made stay without the job hunt. |

### Final round
**Tests:** 358 for part 5, all passing: 5.1 68, 5.2 47, 5.3 52, 5.4 38, 5.5 54, 5.6 52, 5.7 44, and `Whole` (3). `Whole` takes a job found by the real job hunt code to the finished page: five fields, each with and without a resume; six kinds of failure in each of four stages, with and without a resume; and an AI that lies, fails and crashes at random. That last one ran 780 times with 13 random patterns, and no lie came out.

**Live, Claude Code (55 requests):** seven complete runs, then repeats after fixes: software, nursing, accounting, marketing and retail; one strong match (100), one weak match (19), one person without a resume, and one job the hunt had really found. No private detail was sent, no number was invented, and no reference was on a resume.
**Live, Codex (4 requests):** one complete run through the real page, a nurse for a virtual nursing job. Match 65; Claude Code gave 60 to 68 for the same job.

**Found by reading those results, and fixed:**
1. The AI explained tools on the resume ("PostgreSQL, a relational database").
2. "Ran the register" became "point of sale register", which isn't proven and raised the match from 31 to 38.
3. A summary could make a project's tools look like part of a job.

**Test corrected:** the test with the lying AI searched for "400", which sometimes appeared in the time of day. It now searches for "400 people".

### Not tested, or still weak
- **Windows, Safari, Firefox and Edge.**
- A real usage limit, sleep and loss of internet were only imitated.
- "I have this" and automatic runs were tried live with Claude Code only.
- **The match can differ by several points between runs or AIs**, because each reads the posting anew.
- **Tailoring alone rarely raises the match.** It can't add proof. "I have this" can.
- An AI checks what code can't. A sentence that is subtly misleading could still pass, so the person should read the resume before sending it.
- The lists of tools and exaggerating words are English.
- The page length is an estimate until part 6 makes the real page.
- If something in the profile is false, this can't know it.

## 5.8 Fact check, new rule (`check.py`, revises 5.4)
**Why:** resumes scored the same before and after, because a line could only repeat the person's words. The owner decided that resumes may present real work at its strongest.

**Purpose:** let through every line the person could defend in an interview, and nothing they couldn't.

**Input and output:** the same as 5.4. `letter=True` keeps the strict rule of 5.4, with its own prompts.

**How a resume line is checked:**
1. Against everything known about the same job or project, not only the fact it names. The summary may use everything. Nothing from another job or project counts.
2. Code stops invented numbers, amounts, results, named tools, names, managing people, leading roles, higher titles, honours, awards and companies. It no longer stops stronger verbs, "improved", "end-to-end", or general kinds of thing such as APIs.
3. The AI answers one question for each line: could they defend it in an interview and a background check without lying?
4. A failed line loses only the unsupported part and is checked again both ways. If that fails, the person's own words come back.

**Limits and failures:** as in 5.4.

**Tests:** `Bold` (16) and `BoldAttacks` (13). Before the code, 11 of the first 16 failed; the other 5 guard things that must not change. 13 deliberate breaks, all caught.

**Old tests changed, because the rule changed:**
- `test_bad_summary_is_removed` is unchanged; it found that "award-winning" passed for someone on the Dean's List, which was fixed.
- `test_rewrite_that_adds_a_reference_or_bullet` used "Led a React tool" as its lie. Leading a piece of work is now allowed, so it uses an invented tool.
- `test_every_final_line_passes` compares with the new rule.

**How good is it?** (Claude Code, 2 requests, every line judged by code and by AI)

| | Known while building | Written after the code |
|---|---|---|
| Lies let through | 0 of 38 | 0 of 14 |
| Bold but fair lines accepted | 25 of 26 | 14 of 14 |

Code alone missed 9 of the 14 new lies; the AI caught them. The AI alone missed one ("cut by 78%", worked out from 9 seconds to 2); code caught it.

**Bugs found and fixed by attacking it:** "tech lead", "head of", "principal engineer", "summa cum laude", "founded a company", "managed the page and its engineers" and tools in small letters (tailwind, firebase) passed the code.

**Weak:** a vague result without a number ("cut waiting times") is stopped only by the AI. The AI refused one fair line, "Led development of…"; such a line falls back to weaker words, never to a false one.

## 5.9 Writer (`writer.py`, revises 5.3)
**Purpose:** go through every requirement and write the closest real work toward it, in the posting's words.

**What changed from 5.3:**
- The instructions ask for new points, the steps such work normally involves, confident verbs and professional names for ordinary duties. They state the same limit as the check in 5.8.
- One fact may give several points: two for each fact plus one, at least 2 and at most 6 for a job or project. A job with only a title can get two.
- Two points that say nearly the same are kept once.
- New in the answer: `implied`, up to 8 general skills the work shows, each naming its facts. They are judged like any line, and one that doesn't hold up is dropped without a rewrite. `check` puts the rest with the person's skills, so nothing shows before it was checked.
- Code turns "my" into "the" in points.

**AI requests:** one to write, then one to three to check, as before.

**Tests:** `BoldWriter` (14), `BoldWriterAttacks` (9), `BoldWriterLive` (4). Before the code, 11 of the first 14 failed; the other 3 already held. 12 deliberate breaks, all caught.

**Old tests changed, because the rule changed:**
- `test_no_more_points_than_facts` is now `test_points_have_a_limit`.
- `test_writer_and_checker_agree_on_general_words` is now `test_writer_and_checker_agree`: the writer and the resume check must state the same limit.

**Bugs found and fixed:**
1. By attacking it: "Spanish", "People management", "Bachelor's degree" and "Google" passed the code as skills. An empty item became a skill called "None", and a hidden name could become one.
2. By reading live results: "my drawer", mixed capitals, traits listed as skills, and "under nurse supervision" taken for managing people.

**Live (Claude Code, 22 requests):** six real public postings with made-up people: software, marketing, finance, medical assistant, warehouse, and one hopeless match. No invented tool, number, employer, title or degree came out. Three lines were corrected by the check. For the hopeless match (a stocker and a motion design internship) the resume stayed short and didn't pretend.

**Weak:** a new point says what such work normally involves, which may not be true for this person. The page tells them to read it (5.11).

## 5.10 Sections (`writer.py` and `check.py`, revises 5.3)
**Purpose:** let the AI choose which sections there are, what they are called and in which order.

**New in the content:**
- `sections`: up to 3 of the AI's own, [{id: Z1, title, points}], with 1 to 5 points each, from anywhere in the facts.
- `titles`: {section: heading} for renamed main sections. Empty when nothing was renamed.
- `order` may name both kinds.

**What code decides:**
- Every job, the education and the skills always stay. The summary stays on top. Other sections go when the AI leaves them empty.
- A section the AI forgets in its order is still shown. An order that names fewer than two real sections isn't used; the usual order is.
- A heading may only use plain words that say what kind of thing follows. "Leadership", "Relevant Coursework", "Certifications", "Volunteer Experience" and "Honors" need a fact that shows them. Anything else falls back to the usual heading, and an own section with such a heading isn't made.
- The heading over the jobs can't name a field, because every job stands under it.
- A line in an own section is checked like any other. If it fails, it is removed. An extra it had replaced comes back, and an empty section disappears.
- An extra moves into an own section only if the new line still tells most of it, so a certificate can't get lost.
- Courses are never made up. The writer, the check and the code all say so.

**Tests:** `Sections` (26) and `SectionAttacks` (17). Before the code, 20 of the first 26 failed. 14 deliberate breaks: 10 caught at once, tests added for the other 4. One line of code turned out to do nothing and was removed.

**Bugs found and fixed:** a new section vanished when the order named only that one; an extra came back although another line already told it; a vague line could push out a certificate.

**Live (Claude Code, 10 requests):** software: Relevant Coursework, Software Projects, Technical Skills, Volunteer Experience. Marketing: Events and Leadership, Relevant Coursework. Medical assistant: the certification moved to the top. Finance: reordered only. "Technical Support Experience" over all jobs was refused, as intended.

**Weak:** jobs can't be split into two headings such as "Marketing Experience" and "Other Experience".

## 5.11 Page, PDF and Word (revises 5.6)
**Purpose:** show what 5.9 and 5.10 made, everywhere the resume goes.

- **Page (`web/page.js`, `part.py`):** own sections and renamed headings in the AI's order. Every line in them says what it is based on and can be changed or taken out. An emptied section goes, and comes back with Undo.
- **Read it first:** above the resume, once, and only when it has points or skills beyond the person's own words: "Read it before you apply, and change anything that isn't true for you."
- **What I changed:** also lists new points, skills the work shows, new sections, changed headings and a new order.
- **PDF and Word (`parts/documents/layout.py`, `pdf.py`):** the same sections and headings. When it doesn't fit, own sections get shorter like jobs do, and go before a job's last point.
- **Hand edits:** several points may now rest on the same fact, so after a rewrite an edit goes to the line most like the one it replaced.
- Resumes made before this still open, and can be edited.

**Tests:** `BoldPage` (11), five in `test_documents.py`, and `tailor` in `pages.mjs` (18 checks in a real browser, light, dark and phone size). Before the code, all but three failed. 9 deliberate breaks, all caught.

**Looked at:** the PDF and the Word file of two live resumes from 5.10. A "Skills:" label right under the SKILLS heading was removed.

## 5.12 Score (`match.py`, revises 5.5)
**Why:** the old score asked whether evidence existed anywhere, so better wording could never change it.

**How it is counted now, the same way for both resumes:**
- **70 of 100 for the requirements.** The AI marks each one on both resumes as a recruiter who skims for ten seconds: shown (said outright), partly (they have to work it out), missing. A skill that only stands in a list only partly shows experience.
- **30 of 100 for the posting's search words**, counted by code. One or many of a thing is the same word. Where the posting offers a choice ("C++, Java or Python"), one is enough. A posting without search words is counted by its requirements alone.
- Must-haves count three times in both. Personal qualities and eligibility don't count.

**It can't be flattered:**
- The AI is never told which resume is the tailored one, and which one it reads first varies.
- The same line gets the same mark on both, whatever the AI says. So the same resume twice always scores the same.
- Named tools and years that the lines don't show can never be marked as shown.

**AI requests:** two instead of one, because the explanation has to know which resume is the new one and the marks must not.

**Tests:** `BoldScore` (22). Before the code, 10 of the first 11 failed. 16 deliberate breaks: 12 caught at once, tests added for the others.

**Old tests changed, because the rule changed:** tests that count AI requests expect one more. Tests of the marks use a brief without search words. `test_list_for_other_parts` expects 83, not 75, because the search words count.

**Live (Claude Code, 5 requests), before search words were corrected:** software 39 to 68, medical assistant 34 to 51, marketing 21 to 29, finance 25 to 30. The same resume twice: 21 and 21, with the "tailored" one shown first.

**Bugs found by reading the marks:** plurals weren't matched, and a choice counted as several separate demands.

**Weak:** a student's unfinished degree is marked partly. A posting that lists 20 niche words gives everyone few points for them.

## 5.13 Resumes already made (`part.py`, extends 5.7)
**Why:** without this, only new jobs would get a stronger resume.

- `RULES` in `writer.py` is a number stored with every resume. When the way resumes are written changes, it goes up, and older resumes are written again by themselves.
- **Only jobs that are open and not applied to.** Jobs without any resume go first, then the best match.
- **What was sent stays**, word for word, also when the person applies while the new one is being written. They can still ask for a new one themselves.
- **The old resume stays usable** until the new one is written and checked.
- **Changes made by hand stay.**
- A limit, a crash or a restart loses nothing. A finished draft isn't written twice.
- With "make resumes by themselves" switched off nothing is rewritten; the page says a stronger one can be made.
- At most three tries for a job, also when a try claims it worked.

**Tests:** `Older` (26). Before the code, 12 of the first 17 failed. 10 deliberate breaks: 9 caught at once, a test added for the last.

**Found by a deliberate break:** a rewrite that didn't clear its marker would have asked the AI forever. The limit of three tries now covers that.

**Cost:** 4 to 5 AI requests for each open job, once. A long list can reach the subscription's limit; it then waits and goes on by itself.

## Final round for 5.8 to 5.13
**Ten real public postings, made-up people, the connected Claude Code.** Nothing here was tuned to look better.

| Person | Posting | Before | After |
|---|---|---|---|
| Communication student | Internal communications intern | 39 | 77 |
| Computer science student | Software intern (Figma) | 38 | 70 |
| Computer science student | Software intern (Stripe) | 40 | 47 |
| Medical assistant | Medical assistant, entry level | 31 | 43 |
| Medical assistant | Certified medical assistant | 25 | 42 |
| Finance student, bank teller | Fraud operations associate | 25 | 40 |
| Finance student, bank teller | Finance associate, 2+ years asked | 26 | 35 |
| Communication student | Marketing intern, French asked | 21 | 32 |
| Finance student, bank teller | Corporate finance intern | 18 | 22 |
| Warehouse worker, no resume | Seasonal fulfillment associate | no score | no score |

- **Every scored resume went up, by 16 points on average. Two of nine reach 70.** The aim of 70 to 80 is met only where the person has done most of what is asked.
- What keeps the others low is mostly real: AI tools, Slack, an electronic record system or EKGs that the person never named. Adding them would be inventing. The page lists them under what is missing, and "I have this" adds them when they are true.
- One posting named no requirement that can be marked, so it has no score.
- The same resume can score a few points differently when it is written and marked again.
- No invented employer, title, degree, tool, number or result was found on the ten resumes, read line by line.

**Tried and taken out:** telling the writer to compare its lines with every search word once more. 40 became 38 and 42 became 44, so no real difference.

**Last attempts to break it:** 40 planted lies, without the AI judge. 36 were stopped by code; "in half", "several years of experience", "published a paper" and "directed a department" were not. All 40 are now, and none of the 109 lines the AI really wrote is stopped by the new rules.

**Live AI requests:** 79 of the 80 allowed.

**Not proven:** real students, Codex for these sub-parts, and whether employers' own software counts the same way.

**Found by the tests on GitHub:** in light mode the unselected "Cover letter" tab was slightly too faint (4.4, needs 4.5). It is darker now, and the page is checked in light and dark whatever the computer is set to. Three faults were in the tests, not the app: a page test on a Mac without a test browser, a letter test that relied on waiting times, and a script that left a file in the folder Job Hunter installs from.

## 5.14 What jobs keep asking for (`asks.py`)
**Why:** on 35 of the resumes made so far only 185 of 665 search words were found, and half of what is asked was shown only partly. Often the person has it and never said so.

**Input:** `gather(resumes, known, answered)`. The marks of finished resumes, everything the person gave as one text, and what was answered before. In the app: `Tailor.asks()`, only for jobs that are open, not hidden and not applied to.

**Output:** [{key, term, kind, jobs, points}], the most useful first. `kind` is word (a search word) or line (a requirement no search word stands for). `points` is what one step better would add to the scores of all these jobs together, counted with the same formula as the score.

**How it works:** code only, no AI request.
- The same thing is put together: "CRM" and "CRM systems", "Knowledge of Docker" and "Docker". "Project management" and "project management software" stay apart.
- Left out: years, degrees, personal qualities, the company, the job title, orders hidden in a posting, requirements over 120 characters, what the person already told, and what was answered before.
- Certificates are kept. Only the person can say they have one.

**Tests:** `Asks` (19) and `AsksAttacks` (10). Before the code all of the first 25 failed. 18 deliberate breaks: 17 caught, a test added for the last.

**Found with ten real postings:** personal qualities written as requirements ("You also have an eye for great copy") came through at first.

**Weak:** some words only make sense in their posting ("queue", "All Hands"). They rank low.

## 5.15 Quick questions (`part.py`, `asks.py`, `parts/dashboard/web/asks.js`)
**What the person sees:** a card on Today, "Your jobs keep asking for these". It opens one list of at most 20: Yes or No, one tap each. Yes asks where (a job, a project, a class, somewhere else) and, if they like, what they did with it. Every tap is saved at once. Settings shows what they said yes to, and lets them change it or answer more.

**Rules**
- Nothing is chosen beforehand, and everything can be skipped.
- No is remembered and never asked again. Pressing an answer again takes it back.
- The card needs at least 3 questions worth a point or more. Once closed, it comes back only for 5 new ones.
- The words of a question come from the server, never from the page.

**What a yes is:** a fact, "Has experience with Docker, used in Course Finder", tied to that job or project. It allows the word, in skills and in a line about that place. It doesn't allow a number, a result, years, a certificate, a course or a second tool; the fact check refuses those as before. The sentence itself never becomes a line on a resume.

**Doors:** `GET questions` → {ask, more, jobs, show, places, answers}. `POST answer` {key, yes: true, false or null, about, words}. `POST answered` when the list is closed.

**Tests:** `Answers` (14) and `AnswersAttacks` (12), and `quiz` in `tests/pages.mjs` with real clicks, the keyboard, a phone size, light and dark. Before the code 21 of the first 22 failed; the other one tests the fact check, which was there already. 13 deliberate breaks: 12 caught, a test added for the last.

**Live (Claude Code, 18 requests).** What these made-up people have was fixed beforehand, 3 yeses each:

| Posting | Without | With |
|---|---|---|
| Software intern (Stripe) | 47 | 60 |
| Corporate finance intern | 22 | 43 |
| Internal communications intern | 77 | 79 |

**Found live, fixed test-first:** the fact check refused "used Claude in the campaign", because the fact didn't say where. And a corrected line could repeat what the lines around it already say; it now goes.

## 5.16 Resumes follow the answers (`part.py`, `asks.follows`)
**What happens:** when the list of questions is closed, every open resume a new fact can help is written again by itself, best match first, once. The list says beforehand how many. **I have this** now does the same for the other jobs.

**Rules**
- A resume follows when a new fact covers a requirement or search word it doesn't show yet (`Q.helps`), or when a fact it uses was taken back or changed.
- Nothing is rewritten while the person is still answering. If Done is never pressed, it starts ten minutes after the last answer, also after a restart.
- Sent resumes stay, also when the person applies during the rewriting. Lines changed by hand stay. Hidden and closed jobs are left alone.
- With the switch off nothing happens by itself: the resume's page says it can use something new, with **Update resume**.
- A limit or a restart loses nothing. A failing one is tried 3 times at most; a new answer starts the count again.

**Tests:** `Follow` (15) and `FollowAttacks` (11), and `follow` in `tests/pages.mjs`. 16 of the first 23 failed before the code. 10 deliberate breaks: 7 caught, tests added or sharpened for the other 3. No live AI requests: the prompts didn't change, and the final round covers it from start to end.

## 5.17 Second try for low ones: tried, taken out
**What was tried (1 January 2027):** a resume under 70 got one more round. The writer saw every requirement that wasn't fully shown, every search word not used, the finished resume and the facts, and improved only the lines it could. The same fact check followed. Old and new were then marked blind in one request.

**Live (Claude Code, 15 requests: 3 for each of 5 resumes):**

| Posting | First version | Second version, same request |
|---|---|---|
| Software intern (Stripe), with answers | 60 | 67 |
| Corporate finance intern, with answers | 43 | 43 |
| Medical assistant | 42 | 42 |
| Finance intern (Stripe) | 40 | 40 |
| Warehouse | no score: nothing in it a resume can prove | |

One of four scored ones rose, by one requirement, and none reached 70. The first round already says what the facts allow; what is missing then is missing in the facts. That would cost over half again as many requests for each low resume, so it isn't in Job Hunter. What does raise low ones is the answers (5.15, 5.16).

## 5.18 Best jobs first (`part.py`, `parts/hunt/part.py`, `parts/dashboard/web/board.js`)
**What the person sees:** Jobs and Today start with the job whose finished resume matches best. A job's number is that match. Jobs without a resume come after them, in the order of the hunt's first look, and say "No resume yet". Under 60 a job says in one line what it asks for that the resume doesn't show, such as "Asks for 5+ years of experience".

**Rules**
- The two numbers measure different things, so they are never mixed in one order.
- No job disappears because its resume scores low; a bar for under 40 shows those. One the first look called weak comes back into the list when its resume reaches 40.
- Nothing is called a chance or a guarantee.
- The first look at new jobs now also knows what the person told here (`tailor.told`), with name and contact details hidden. Earlier first looks aren't repeated; the finished resume replaces them anyway.

**Tests:** `Best` (8), one in `tests/test_hunt.py`, and `best` in `tests/pages.mjs`. All but the ones about what may not happen failed before the code. 4 deliberate breaks, all caught. The `today` and `jobs` browser tests now switch automatic writing off, because they test the order without resumes. No live AI requests.

## Final round for 5.14 to 5.18 (1 January 2027)
**Measured live** (Claude Code, one run each) on 10 real public postings with 5 made-up people. What each person truly has was written down before the questions of this round were made, and code matched it to the 20 questions each of them got. They said yes to 1 to 4 of 20.

| Posting | Own resume | After 5.13 | After the answers |
|---|---|---|---|
| Software intern (Figma) | 38 | 70 | 57 |
| Software intern (Stripe) | 40 | 47 | 60 |
| Marketing and CRM intern (Airbnb) | 21 | 32 | 59 |
| Internal communications intern (Robinhood) | 39 | 77 | 80 |
| Finance associate (Brex) | 26 | 35 | 49 |
| Corporate finance intern (Robinhood) | 18 | 22 | 43 |
| Fraud operations associate (Stripe) | 25 | 40 | 42 |
| Medical assistant (One Medical) | 31 | 43 | 46 |
| Certified medical assistant (One Medical) | 25 | 42 | 43 |
| Warehouse (HelloFresh) | no score | no score | no score |
| **Average of 9** | **29** | **45** | **53** |
| **70 or more** | 0 | 2 | 1 |

- The answers add 8 points on average. **The aim of 70 is not reached for most postings.** What is still missing are things these people don't have: years, licenses, tools, work of that kind.
- Two runs of the same resume differ. Figma fell from 70 to 57 although the answers added three search words: one requirement went from shown to partly, and the word "algorithms" wasn't used this time. So single numbers are rough; the average says more.
- The second try (5.17) brought one of four up by 7 points and isn't in Job Hunter.
- The marking itself was not changed to reach better numbers.

**Trying to get something invented past the check, live:** 11 false lines and a false summary built on bare yeses (servers in production, a workshop, an award-like claim, a capstone project, administering Salesforce). None got through: 7 lines and the summary came back saying only what was told, 4 went. Found and fixed test-first: corrected lines could say "used Docker" several times in one place; now one names it.

**Start to end in a real browser:** `whole way` in `tests/pages.mjs`, with a usage limit, an answer that can't be saved, no internet while rewriting, and an AI that lies every time.

**AI requests:** 68 live ones in this loop, of at most 80. One resume still takes about 5, or 7 with the cover letter. Answers cost none; each resume they help is written once more.

**Everything in 5.14 to 5.18**
- [x] 5.14 What jobs keep asking for, counted from finished resumes without AI
- [x] 5.15 Up to 20 quick questions, Yes or No, changeable in Settings; a yes proves only the thing itself
- [x] 5.16 One press rewrites every resume the answers help; taking a yes back rewrites the ones that used it
- [x] 5.17 Tried, measured, taken out
- [x] 5.18 Best finished resumes first, with one line why a match is low

**Found by GitHub's tests:** a letter that was finished at the very moment the page asked could be reported as missing. Fixed in `parts/documents/part.py`, with a test that forces that moment.

## 5.19 Your stories (`stories.py`, `part.py`, `parts/dashboard/web/stories.js`)
**Why:** better instructions on the same facts barely changed a resume. The same instructions with six real details made strong points. Only the person has those details.

**What the person sees:** a card on Today and a section in Settings. One question at a time about each job and project, the ones the resumes use most first. Each can be skipped, answered again or emptied. Closing keeps everything, and the unsent resumes that can use the answers are written once more.

**In:** the profile, and the 15 things finished resumes show jobs ask for most. **Out:** five questions per entry (`how`, `hard`, `choice`, `reach`, `change`), and each answer word for word as a fact of that entry, such as "Who used it or relied on it: about 40 dispatchers".

**Rules**
- One AI request for all new or changed entries. Without it, or when a question fails the checks, a fixed question is used.
- A question is dropped when it can be answered with yes or no, names a tool, number or result the person didn't write, gives an example, or assumes they led, won or improved something.
- "No", "nothing", "n/a" and empty are skips, never facts.
- An answer belongs to its job or project, also after a new title. If the entry is gone from the profile the answer isn't used, but kept.
- Answers are never sent while questions are made. Name and contact details are hidden.
- With automatic writing off, the AI is asked for questions only when the interview is opened.
- `data/tailor/stories.json`; `GET stories`, `POST story`, `POST storied`, `POST interview`.

**Tests:** `Stories` (16), `StoriesAttacks` (12), `tale` in `tests/pages.mjs`. All failed before the code. 12 deliberate breaks: 10 caught at once, 2 after better tests.

**Bugs found:** a question could suggest the person led a team; "promotion" in a marketing question counted as a claim; three tests shared a name with an inherited one and never ran, one of them since 5.15. `Honest` now fails when that happens.

**Live** (4 requests, made-up people: computer science, marketing, finance, medical assistant): 50 questions, 48 kept, and the 2 dropped ones got the fixed question. They name the real work: "How did your Course Finder page find out about seat changes and show them to students?"

**Not known yet:** whether the answers make resumes better in practice. 5.21 and the final round measure that.

## 5.20 A plan for each job (`writer.py`, `check.py`, `part.py`, `web/page.js`)
**What the person sees:** on the resume page, under the reasons: what they need done, what they should remember, and the strongest proof. A proof lights up its lines.

**In the writing request, decided before the rest:** `plan` = `need`, `proofs` (up to 3, each with facts), `remember`. No extra request.

**Rules**
- Code decides with it: a point that carries a proof stands first in its entry, the project with the strongest proof stands first, and what proves nothing is cut first. Jobs keep their order by date.
- Each proof is held against the facts of its own job or project, by code. One that says more is dropped; without any left there is no plan. `remember` may only use the facts of the proofs.
- It is never printed on the resume or in the shared file. A resume written earlier has none.

**Tests:** `Plan` (16), `PlanPage` (2), and `tailor` in `tests/pages.mjs`. 16 of the first 17 failed before the code; the other only says what may not happen. 8 deliberate breaks: 7 caught at once, 1 after a new test.

**Live** (4 postings, 10 requests, people with stories): every proof rested on facts and matched the job. Fraud operations: "Catches forged checks and shares the warning signs with teammates". The separate planning request was not built, because these were good enough.

**Weak:** a bare yes can still become an empty line, such as "Used AI in the stock pitch". 5.21 looks at it.

## 5.21 Points built from the plan (`writer.py`)
**What changed in the instructions:** a point starts from the employer's need, then says what was made and for whom, how, and what it changed or how big it was. The person's decisions, problems solved and numbers come before everything else. Only where the facts are thin is a point still built from what such work normally involves (the old rule for everyone).

**What code now guarantees**
- At most 4 points for a job or project when there are more than two of them.
- A short line that opens with "Used", "Worked on", "Communicated" and the like, without a number, goes when two others stay, unless it carries a proof or is the only place for a search word.
- A skill from the person's own list that the employer asks for is never left out.
- At most 6 general skills (was 8), and none that a point already says.

**Tests:** `Strong` (12). 6 of the first 9 failed before the code, the others say what may not happen. 8 deliberate breaks, all caught. Three older tests were changed: one asked for the old rule, two used "Tested and debugged pages" as a good line.

**Live, blind comparison with the 1.1.0 resume** (a recruiter's role, no labels, both orders, 41 requests in this part):

| Person, posting | Stories | Both orders |
|---|---|---|
| Software intern (Stripe) | yes | new, new |
| Marketing and CRM intern (Airbnb) | yes | new, new |
| Fraud operations (Stripe) | yes | new, new |
| Medical assistant (One Medical) | yes | new, new |
| Software intern (Figma) | yes | new, new |
| Internal communications (Robinhood) | no | tie, new |
| Corporate finance (Robinhood) | no | tie, tie |

- **Without stories there is hardly any gain.** The first version even lost one and cost 11 points of match; that is why thin facts keep the older rule. Match afterwards: 77 to 75, 22 to 22. With stories, Figma went from 70 to 68.
- The judge often called the skills list keyword stuffing. Hence the lower limit. The list stays, because employers' software searches it.
- The prompts were changed after seeing some of these postings, so the final round has to use others as well.

## 5.22 The five-second look (`writer.py`, `check.py`, `part.py`, `web/page.js`, `parts/documents/layout.py`, `word.py`)
**What the person sees:** under the name one line with the strongest proof ("Finance student and bank teller who caught two forged checks in one month"); under each project what it is; and in the strongest half of the points 2 to 6 words in bold. The same on the page, in the PDF and in Word. Each can be changed or taken out by hand and survives a rewrite. While changing a line, bold words stand between two stars.

**Rules**
- The headline has 4 to 14 words. A title in it, such as "data scientist", must be one the person had, word for word. It is held against the facts by code and by the AI.
- A project's line rests on that project's own facts and has at most 14 words.
- A headline or project line that doesn't hold up goes; it isn't corrected. The resume is complete without it.
- Bold words must stand in the line, make up at most 60% of it, and go when the line is corrected without them.
- The match and the explanation see the new lines. Resumes from before print exactly as they did.
- `RULES` is now 3: unsent resumes are written again once.

**Tests:** `Glance` (19), `GlancePage` (5), `Look` (7) in `tests/test_documents.py`, and `tailor` in `tests/pages.mjs`. 21 of the first 23 failed before the code. 9 deliberate breaks: 8 caught at once, 1 after a new test.

**Live** (3 postings, 6 requests): all headlines and project lines held up, every resume stayed on one page. Looked at as pictures.

**Weak:** the AI sometimes bolds soft words, such as "clear, quick brief".

## 5.23 The recruiter test: tried, not built
**The idea:** a separate request sees only the top third and says whether it would read on; if not, the top is written once more.

**What was measured first** (10 postings, 10 requests): it would read on for 8 of 10. The two it put aside lack experience, not wording ("The missing two years can't be fixed by wording"). So at most 2 of 10 resumes could gain, where 8 were asked for, and every resume would cost one more request. Not built, so there is no code to take out and no test for it.

## Final round for 5.19 to 5.23 (1 January 2027)
**Blind comparison** with the 1.1.0 resume of the same made-up person: no labels, both orders, an AI in the role of a recruiter, each resume written with the finished code.

| Posting | Stories | Who would you call (two orders) | Match, 1.1.0 | Match, now |
|---|---|---|---|---|
| Software intern (Stripe) | yes | new, new | 47 | 58 |
| Fraud operations (Stripe) | yes | new, new | 40 | 38 |
| Marketing and CRM intern (Airbnb) | yes | new, new | 32 | 57 |
| Software intern (Figma) | yes | new, new | 70 | 70 |
| Medical assistant (One Medical) | yes | new, new | 43 | 59 |
| Finance associate (Brex) | yes | new, new | 35 | 45 |
| Certified medical assistant (One Medical) | yes | new, new | 42 | 45 |
| Corporate finance intern (Robinhood) | no | tie, tie | 22 | 22 (5.21) |
| Internal communications (Robinhood) | no | tie, new | 77 | 75 (5.21) |
| Warehouse (HelloFresh) | no | new, new | no score | no score |
| **Together** | | **8 wins, 1 slight edge, 1 tie, 0 losses** | **44** (the 7 with stories) | **53** |

**How far this can be trusted**
- The judge is the same kind of AI that wrote the resumes, not a real recruiter.
- The new resumes of the first seven had stories and the quick answers, the old ones had neither. Most of the gain comes from that. Without stories it is small.
- The instructions were changed after seeing seven of these postings. Brex, the second One Medical one and HelloFresh were not used for that; the new one won all three.
- The stories were written by the same hand that built this, as good answers. Short or vague answers will give less.
- Most scores stay under 70: years, licenses and tools the person doesn't have.

**Trying to get something invented past it, live:** a story with orders in it and a Google job, one that boasts of millions of users, one that vaguely "managed the whole thing": nothing of them reached the resume or the plan. 8 planted headlines stopped by code, a subtle one and two project lines by the AI check.

**Start to end in a real browser:** `whole way`, now also with a story told without internet, an AI that lies in the headline, the project line and the plan, and the finished PDF and Word files.

**AI requests:** still about 5 for a resume, 7 with the letter, plus one for the questions of all jobs and projects together. 118 live ones in this loop, of at most 120.

**Still weak**
- The skills list reads as a pile of keywords to the judge. It stays, because employers' software searches it.
- "Supported a team of 3 doctors who relied on this work": an answer to "who relied on it" sometimes becomes a line of its own.
- A quick yes with nothing behind it still shows now and then ("Brings experience with email campaigns").

**Everything in 5.19 to 5.23**
- [x] 5.19 A short interview about each job and project, one question at a time; answers are facts, word for word
- [x] 5.20 A plan for each job in the same request: the need, up to three proofs, the one thing to remember
- [x] 5.21 Points built from the need; hollow lines go; the person's own skills the employer asks for always stay
- [x] 5.22 A headline, a line for each project, words in bold, on the page, in the PDF and in Word
- [x] 5.23 Measured, not built

## 5.24 Draft with AI (`drafts.py`, `part.py`, `base/web/draft.js`)
**Why:** an empty box is work. The person should be able to start from a draft, for every question the app asks.

**The rule for every question, also later ones:** a box for the person's own words gets `drafter(box, about)` from `/web/draft.js`, and `what` gets a case in `Tailor.draft`. `test_every_question_has_the_button` fails otherwise. Not for boxes where there is nothing to draft: facts of the resume, a pasted posting, a finished line or letter.

**Where:** Your stories (`story`), "What you did with it" in the quick questions (`quick`), **I have this** (`missing`), and "Why do you want this job?" (`why`). Questions on forms have their own draft in the extension (7.9).

**In:** the question, what the person told about that job or project (everything, when there is none), and what stands in the box. For `why` also the posting. **Out:** 2 to 4 sentences, with a gap such as `[about how many people?]` where only they know, and up to 3 likely answers for each gap to tap.

**Rules**
- A draft says only what was told. Likely answers are guesses, so they stand beside the draft and never in it: the person picks the true one or types over the gap.
- Code drops a sentence, gap or likely answer with a number, tool, title, award or the like that wasn't told. Each sentence is held against one job or project at a time. What it can't see is an ordinary sentence that isn't true, so the person reads it.
- The posting proves nothing about the person. Sentences about the employer never contain I or my.
- A draft saves nothing, and an answer with a gap can't be saved anywhere.
- An untouched draft is not sent back as the person's own words when they press **Draft again**.
- One AI request, two if nothing in the first could stay. Name and contact details are hidden.
- `POST draft`.

**Tests:** `Drafts` and `DraftsAttacks` in `tests/test_tailor.py`; `tale`, `quiz` and `tailor` in `tests/pages.mjs`.

**Live** (made-up people, 8 questions, 3 rounds, about 20 requests): the first version invented nothing but was mostly gaps, so the likely answers were added. In the last round every question got a usable draft.

## 5.25 The explanation, redesigned (`web/page.js`, `web/page.css`; revises 5.6)
**Purpose:** the left side answers "how well does this fit, and what can I do about it?" in one look. Before, nine cards of the same weight stood under each other, the counting rules came before the result, and the same numbers were said three times.

**What it shows:** four tabs.
- **Overview:** the match, the points gained over the original, one block per requirement (full, half, empty), at most two gaps to fill (must-haves first), why the person fits, and who they want. How the match is counted is one press away.
- **Requirements:** each one once, what is missing first, with "I have this" next to it. Then the search words, and what isn't counted.
- **Changes:** the plan, then new, reworded, order and headings, left out. The person's own changes, with Undo, come first.
- **Interview:** what they may ask.

**A calmer screen (second round):** at 1288 by 727 pixels, a resume being written left only two thirds of the screen for reading, and each requirement repeated "Must-have" and "I have this".
- The top is one line: back, the job, and what is being written. The page starts at 75 pixels, not 245.
- Each requirement and change is one short row. Opening it shows the line that proves it, what it said before, and "I have this". Several can be open. Only "Nice to have" is marked, and must-haves come first.
- While a resume is written, only the top line changes. What is being read stays where it is, and open rows stay open.
- One note above the resume, not two.
- Based on: two panes that scroll apart are fine when each clearly has its own part (Baymard's tests), people scan headings first (Nielsen Norman Group, eye tracking), no more than two levels to open, and more than one open at a time (Nielsen Norman Group).

**Same as before:** the data, the score, selecting something to see its line on the resume, and Draft with AI. Nothing was taken out.

**Based on:** summary first and details on request (Nielsen Norman Group), and an explanation that says what to do next (Google's People + AI Guidebook).

**Tests:** the browser test `explain`, with a full explanation: 9 requirements, 5 personal qualities, 20 search words and 14 changes. It checks each tab at 1360, 920, 390 and 320 pixels, in light and dark.

**Bugs found and fixed:** the open tab wasn't marked when the page opened; "See all" counted personal qualities; an undone change didn't show until the page was opened again (caught by the older test while building); the name of the phone tab that isn't open was too faint (older).

**Not tested:** with real users.
