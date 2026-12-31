# Contributing

Report problems and ideas under **Issues**. Leave out names, addresses and resumes; `logs/job-hunter.log` can help, but read it first.

- [docs/PARTS.md](docs/PARTS.md) explains how the parts fit together. Everything is plain Python (3.9+) and JavaScript, with nothing to install or build.
- Never send anything new anywhere without saying so in [PRIVACY.md](PRIVACY.md).
- Never fill in consent boxes, submit an application or invent something in a resume.
- Use made-up people in tests.

**Tests:** `python3 tests/test_<part>.py`, `node --test 'tests/extension/*.test.mjs'`, `node tests/pages.mjs` and `node tests/extension/<name>.browser.mjs`. The browser tests need Chrome for Testing: `npx playwright install chromium`, or set `TEST_BROWSER`.

**Release:** raise the version in `base/VERSION`, `START HERE.html` and the extension's `manifest.json`, commit, run `python3 tools/package.py`, then `gh release create v1.2.3 dist/Job-Hunter.zip`. The Update button offers it to everyone within a day.

Contributions are under the [AGPL-3.0](LICENSE), like the rest.
