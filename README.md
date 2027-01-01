# Job Hunter

Finds jobs that fit you, writes a resume for each one, and fills in the application. You check it and press Submit.

Free, for Mac and Windows. It runs on your own computer with the Claude Code or Codex you already have: no account, no API key.

![The dashboard with the best job to apply to next](docs/pictures/today.png)

## Install

1. Download [**Job-Hunter.zip**](https://github.com/aneema3/Job-Hunter/releases/latest/download/Job-Hunter.zip) and unzip it.
2. Open **START HERE** and run the one command it shows.

The page that opens takes you through the rest. More in [SETUP.md](SETUP.md).

You need Claude Code with a paid Claude plan, or Codex with a ChatGPT account, and Chrome, Edge or Brave.

## What it does

**Finds jobs.** It looks through public job boards every few hours and keeps the ones that fit your roles, places and visa situation. Your AI scores them against your profile.

**Writes a resume for each job.** One page, rebuilt around what the employer asks for, with your strongest proof right under your name: your points rewritten boldly, new points drawn from your real work, sections added, renamed or moved. It is told never to invent an employer, a title, a degree, a tool or a number. It goes further than your own words, so read it before you apply. You can change any line. When jobs keep asking for something you never mentioned, it asks you once, Yes or No, and a yes goes into every resume it helps. You get PDF and Word, and a cover letter. A short interview about your work brings out what you never wrote down: what was hard, what you decided, who used it.

![A resume next to the reasons for each choice](docs/pictures/resume.png)

**Fills in the form.** A browser extension fills in your details and attaches the right resume. It never submits, and leaves consent boxes and what it doesn't know to you.

![An application form that was filled in, with a panel that lists what is left](docs/pictures/form.png)

**Keeps track.** What you applied to, how far each one got, and a weekly goal.

The person in these pictures is made up.

## Your data

Everything stays in one folder on your computer. Your profile goes to one place, the AI you connect. [PRIVACY.md](PRIVACY.md) lists exactly what is sent and what never is.

## Where jobs come from

Public job boards of companies on Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee, Rippling and Workday, and any company you add. Remote jobs come from [Himalayas](https://himalayas.app), [Remotive](https://remotive.com), [Jobicy](https://jobicy.com) and [Remote OK](https://remoteok.com), each with a link back. LinkedIn is never read.

Job Hunter is not affiliated with these sites, or with Anthropic or OpenAI.

## License

[AGPL-3.0](LICENSE). You can use, change and share it. If you pass on a changed version, or let people use one over a network, you must give them its source code under the same license.

PDFs are read with Mozilla's pdf.js (Apache 2.0, license in `parts/profile/web/pdf`).

[Contributing](CONTRIBUTING.md)
