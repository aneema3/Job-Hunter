# The dashboard and the look

## What students need, and what the page does about it
| Found in the research | On the page |
|---|---|
| Students apply to dozens of jobs, and many can't keep track of what they sent | Applications are marked by the extension, by one question after a manual one, or by hand. **Progress** lists them all |
| Being ghosted is common and discouraging | After 3 weeks a job is marked as quiet, with a note that most employers never reply. Closed is gray, never red |
| Setting goals is one of the parts linked to stronger job search programs | A weekly goal the student chooses. It counts what they control, applications, not answers. No streaks to lose |
| People call other trackers too complex | One next job at a time, four pages, one main button on each |
| Short setups are finished more often | One thing per screen. Choices with good defaults are under **More choices** |

The first two rows rest on surveys and articles by career sites and campus papers. The third is from a review of 47 studies (Liu, Huang and Wang, 2014). The rest is from reviews of other trackers and Apple's design guidelines. Nobody has tested this page with students yet.

## Colors
Blue: buttons and applications. Orange: interviews. Green: offers. Pink to violet: how well a job fits. Gray: closed. The three stage colors were checked by calculation for three kinds of color blindness, and each also has a label. Text is at least 4.5 to 1 against its background (3 to 1 for large text), in light and dark.

## Rules for new pages
- Everything is drawn in `base/web/look.js`. Nothing is loaded from the internet, company logos included, because asking for a logo would tell that server where the student applies.
- One title, one main button, and as few words as possible.
- Every movement stops when the computer is set to reduce motion.

## Tests
`python3 tests/test_dashboard.py` checks the data and runs `tests/pages.mjs`, which clicks through setup and the dashboard in a real browser.
