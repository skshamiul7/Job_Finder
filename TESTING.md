# Testing checklist, Job Finder 2.6

"Auto" = covered by `tests/test_backend.py` (B) or `tests/test_mobile.py` (M). "Manual" = please try it on your own phone.

| # | Scenario | Auto | Manual check |
|---|----------|------|--------------|
| 1 | New user, no CV | B, M | Sign up, log in: title, skills and location boxes are empty, no recommendations, you can still search any title |
| 2 | CSE graduate uploads CV | B | Recommendations include Software Engineer, Web Developer, Python Developer; none from other fields |
| 3 | BBA graduate uploads CV | B | Marketing Executive, Management Trainee, Business Development Executive |
| 4 | Garments / textile professional | B, M | Merchandiser, Textile Engineer, Quality Control Officer, Compliance Officer |
| 5 | Accounting graduate | B | Accountant, Accounts Officer, Junior Accountant, Tax Consultant |
| 6 | Completely custom title ("Florist") | B | Type any odd title, tap Search Jobs, the log shows it was searched |
| 7 | Several skills (and skills only) | B | Add 3 skills, no title: search runs on the top skills |
| 8 | Title + skills + location together | B, M | All three reach every site; location shown in "Why" |
| 9 | Search on a phone | M (Android 412px, iPhone SE 375px) | Search Jobs visible on first screen; type a title, tap the button |
| 10 | Search on a tablet | M (iPad 768px, landscape 1024px) | Same, in portrait and landscape |
| 11 | Upload a different CV | B, M | Recommendations change; old removed suggestions come back; skills replaced |
| 12 | Two accounts | B | Log in as two users: different recommendations, skills, CVs |
| 13 | Saved / applied jobs after upgrade | B | Copy an old jobs.db in: saved, applied (with date), ignored jobs still there |

Also checked automatically: empty search message, no duplicate search from repeated taps, a comma typed as text adds a chip,
text left in a box is included, page does not reload, long titles do not overflow, no horizontal scrolling on 12 screen
widths from 320px to 1920px (216 checks across Jobs with 10 titles and a very long one, the Skills and Sites panels, suggestions, progress states, Profile, Login, Sign up, Forgot password, menus),
dark and light mode.

Results when this version was built: backend 53/53, mobile and tablet 108/108 (emulated devices), overflow sweep 216 checks across 14 widths (320px to 1920px) with 0 failures.
Real job sites were not reachable from the build machine, so live scraping is not covered; run one real search after installing.

## Added in 2.6 (layout)
- First job row is on the first screen on desktop, laptop and tablet, and within 1.5 screens on the smallest phone (tests/test_mobile.py).
- Tapping Search Jobs while suggestions are open works on the first tap (the list collapses only after the tap finishes).
- Manual: open the Jobs page on your phone with a CV and several titles. You should see the search bar, then the strip, then jobs, without long scrolling.
