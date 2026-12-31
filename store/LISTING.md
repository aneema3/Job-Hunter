# Chrome Web Store listing

Upload `dist/Job-Hunter-Autofill.zip` (made by `python3 tools/package.py`) at <https://chrome.google.com/webstore/devconsole>.

## Store listing
- **Title:** Job Hunter Autofill
- **Summary:** Fills in job applications from your own Job Hunter on this computer. You check and submit.
- **Category:** Workflow & Planning
- **Language:** English
- **Icon:** `parts/autofill/extension/icons/128.png`
- **Screenshots:** `1-form.png`, `2-today.png`, `3-jobs.png` in this folder. **Small promo tile:** `tile.png`

**Description:**

Job Hunter Autofill fills in job application forms with your own details, and attaches the resume written for that job. You check it and press Submit yourself. It never submits anything.

It needs Job Hunter, a free, open source program that runs on your computer (Mac or Windows). Without Job Hunter, the extension does nothing. Get it at https://github.com/aneema3/Job-Hunter

What it does
• Fills in your contact details, education, experience and saved answers
• Attaches the resume and cover letter made for that job
• Shows what it filled in and what is left for you
• Leaves consent boxes, signatures and questions about you alone when you haven't given an answer
• Marks a job as applied once the site confirms it

Where it works
It fills in by itself on application pages of Greenhouse, Lever, Ashby, Workable, Recruitee and Workday, for jobs in your Job Hunter list. On any other form, click its button and choose Fill this page.

Your data
Your details come from Job Hunter on your own computer, and go into the application page you opened. Some sites save answers or upload the resume before you press Submit. The extension sends nothing to its maker or to anyone else. It has no accounts, ads or tracking.

Job Hunter is not affiliated with any of the websites named here.

## Privacy
- **Single purpose:** Fill in job application forms with the person's own details from the Job Hunter program on their computer.
- **activeTab:** Fills in the form on the current page after the person clicks the button and chooses Fill this page.
- **scripting:** Puts the form filler into that page after that click.
- **storage:** Remembers the address at which Job Hunter answers on this computer, which job was picked for a tab, and applications not passed on to Job Hunter yet because it was closed.
- **Host permission `http://127.0.0.1/*`:** Talks to the Job Hunter program on the same computer, the only place the person's details come from. No other server is contacted.
- **Content scripts on the six application sites:** Fill in and show the panel on application forms for jobs in the person's own list.
- **Remote code:** No.
- **Data types to tick:** Personally identifiable information; Authentication information: no; Health information: yes (some forms ask about disability, and an answer the person saved is filled in); Location: yes (the address on the form); Website content: yes (the questions on the form); Web history: no; Financial, personal communications, user activity: no.
- **Certify all three:** not sold or passed on for other purposes; not used for anything unrelated to the single purpose; not used for credit or lending.
- **Privacy policy:** https://github.com/aneema3/Job-Hunter/blob/main/PRIVACY.md (works once the repository is public)

## Test instructions for the reviewer
The extension needs the free companion program, which runs only on the reviewer's own computer. No account or password is needed.
1. Download https://github.com/aneema3/Job-Hunter/releases/latest/download/Job-Hunter.zip, unzip it, open START HERE.html and run the one command it shows. A page opens at http://localhost:4747.
2. Open http://localhost:4747/profile, choose I don’t have a resume, type any details and confirm them.
3. Open any job application form, click the extension's button and choose Fill this page.
The details appear in the form and a panel lists what was filled in. Nothing is submitted.

## Order of the steps
Job Hunter answers only extensions it knows, so the store's copy needs its id in the code before the review.
1. Make the repository public and publish a release. The listing links to both.
2. Upload the ZIP and save it as a draft. The item id is the 32 letters in the page's address.
3. Set `STORE` to that id in `parts/autofill/part.py`, raise the version and make a release.
4. Fill in this listing and submit it for review.
5. Once it is accepted, set `LISTED = True` there and make another release. Setup then offers **Add to Chrome**.
