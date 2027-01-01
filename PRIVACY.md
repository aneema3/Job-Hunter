# Privacy

This describes what version 1.0 really does. It is updated with every new part.

## In short
- **Your profile goes to one place: the AI you connect.** Job sites only get the names of the roles you want, as search words. The lists below say exactly what is sent. Everything else stays on your computer.
- There is no account, no tracking, and no server of ours.

## Your AI
- Requests go from your computer straight to the AI you choose: Claude Code (Anthropic) or Codex (OpenAI). Their own privacy terms and your settings with them apply.
- Job Hunter never sees or stores your password or sign-in. Those stay inside Claude Code or Codex.
- Requests run with the AI's file, web and command tools switched off, so it works only with the text it is sent.
- The other AI is used at a usage limit only if you switch that on. Your details would then go to both companies.

## What is sent to your AI
- **When you connect it:** a short test message, `Reply with OK`.
- **When you add a resume:** all the text and links in it, including your contact details.
- **When you click Write from my notes:** those notes, and the name of that job or project.
- **When the job hunt compares jobs:** the job postings, the roles and job types you want, and your education, work, projects, skills and extras, with what you added with **I have this**, said yes to in the quick questions or told in **Your stories**. Not your name, contact details or city.
- **When questions for Your stories are prepared,** once for each new or changed job or project: what your profile says about your work and projects, and up to 15 things your jobs ask for. Not your name, contact details or the answers you already gave.
- **When you click Draft with AI** under a question Job Hunter asks: that question, what you typed in the box, and what you gave about that job or project, or about all of them when the question isn’t about one. For “Why do you want this job?” also the posting. Not your name or contact details. Nothing is saved until you save it.
- **When a resume is written for a job,** by itself for every new job if you leave that switched on, or when you ask: the posting; your education, work, projects, skills and extras; what you added with **I have this**, said yes to in the quick questions or told in **Your stories**; and the new resume, so further requests can check it, compare it with your own resume and explain it. The same happens again, once, for jobs you haven’t applied to when an update writes better resumes. Your name and contact details are replaced with marks such as `[NAME]` first, also where they appear inside your own text.
- **When a cover letter is written,** by the same switch or when you ask: the same as for a resume, and your reason for wanting the job if you typed one. Your name and contact details are replaced with marks first.
- **When you click Draft with my AI** on a form: that question, the same facts as for a cover letter, and the words you add there. Your name and contact details are taken out.

PDF and Word files are made on your computer. For PDFs, your own Chrome or Edge is started invisibly with an empty profile. It can't see your browsing, and nothing is uploaded.

Never sent: your answers to the form questions in your profile. That is work authorization, sponsorship, citizenship or visa status, moving, office work, age, driver’s license, how you hear about jobs, preferred name, desired pay, pronouns, gender, race, veteran status, disability, being transgender and sexual orientation. If your resume itself mentions one of these, that text is sent with the resume.

## What job sites receive
- The job hunt opens public job boards from your computer, so they see your internet address, as with any website you visit.
- Workday, SmartRecruiters, Himalayas and Jobicy also receive the names of the roles you want, as search words. The others receive nothing about you.
- When you paste a link, that page is opened once to check it. Links to your own computer or home network are refused.
- Whether you need sponsorship is compared with each posting on your computer. It is never sent.

## Updates
- Once a day, and when you click **Check now**, Job Hunter asks GitHub whether there is a newer version. When you click **Update**, it downloads it from there. GitHub sees your internet address, as with any website you visit, and nothing else about you.
- An update is put in place only when you click. The download is checked first, and your data isn’t touched.

## What is stored, and where
- **Your progress:** the jobs you applied to, how far each one got, and your weekly goal. This never goes to your AI. Light or dark is remembered by your browser.
- **Your job hunt:** the jobs found with their descriptions and scores, companies you added or skipped, and which boards answered.
- **Automatic resumes:** whether they are on, and which are waiting.
- **Your tailored resumes:** each resume with its explanation, a copy of its job posting, what you added with **I have this**, your answers to the quick questions, and your stories.
- **Your files:** the PDF and Word files of each resume and cover letter, your changes to them, and your reason for wanting a job if you typed one.
- **Your profile:** a copy of your resume, and everything on the profile page, including your answers to form questions.
- **Your settings:** the address it uses on your computer.
- **Your AI choice:** which one you use, and whether it may switch at a usage limit.
- **Updates:** when it last looked, and which version it found.
- **Small working files:** the terminal steps you ran and whether they worked, and a log of errors.

Everything is in one folder, **Job Hunter**, in your home folder. The `data` folder in it is yours, and updates never touch it.

The folder you choose for your resumes is outside of that. Job Hunter saves copies of your resumes and cover letters there and never deletes it. If the folder is synced, for example with iCloud or OneDrive, that service gets the files too.

The browser extension talks only to Job Hunter on this computer. Job Hunter answers only that extension, and gives it your answers and resume only when the open page is an application for a job in your list, or when you click **Fill this page** on it. It works by itself only on the application pages of Greenhouse, Lever, Ashby, Workable, Recruitee (`recruitee.com` addresses) and Workday (`myworkdayjobs.com`), and asks for no other website. **Fill this page**, under its button in the browser's toolbar, works on any other form, but only when you click it, only on that page, and only once per click. It refuses LinkedIn, Indeed, pages that aren't secure, and pages that ask for a password, a sign-in, a code or a card. For each tab, the browser remembers which job you picked there until you close the tab or the browser. The extension itself keeps none of them. What it fills in goes to that application page, as if you typed it. Some websites, such as Ashby, Greenhouse, Lever and Teamtailor, save answers or upload the resume before you press Submit. As with any page you open, another extension that you gave access to all websites could read Job Hunter's pages too.

One more entry lets Job Hunter start with your computer. On a Mac it is `~/Library/LaunchAgents/local.jobhunter.plist`. On Windows it is a startup entry for your account. Uninstalling removes it.

**Form answers in your profile** are optional, except for work authorization and sponsorship. They stay on this computer, and are filled in only on application forms, where you see them before you submit. **Settings** on the dashboard shows everything autofill can fill in, and you can change or empty any optional answer there.

**Answers you give yourself** on a form are kept on this computer when they could be used again, such as "How many hours a week can you work?", and only for exactly the same question. Not kept: long texts, and questions about gender, race, disability, veteran status, visas, age, health, body measurements, criminal record, pay, relatives, or one company. It recognises these by their English words; answers on pages in another language aren't kept, but a mixed page could slip through. Look through them, change or delete them under **Saved answers** in the panel.

**Jobs you applied to:** when a site confirms your application, or you click **I applied**, Job Hunter keeps the job, its company and address, and the date on this computer. If Job Hunter is closed, the extension keeps it until it runs again. **Undo** removes it.

## Who can open your Job Hunter page
- Other computers and websites can't. The page only answers this computer.
- A page opened as a file, like START HERE, can ask whether Job Hunter is running and which version it is. It can't see anything else.
- If other people have their own logins on this computer, they could open the page while yours is running.

## Terminal buttons
Job Hunter can only run commands that are written into it. It shows each one before it runs, and a website can't add its own.

## Delete everything
Click **Uninstall** at the bottom of **Settings** and type `UNINSTALL`. This deletes the whole Job Hunter folder with the code and all your data, and removes the extension from that browser. The folder with your resumes and cover letters stays. Delete it yourself if you don't want it.
