# Johnstone Park Combined Clubrooms — shared Quarto calendar (stage 1.6)

Website: y

This version replaces the duplicated event JavaScript in `index.qmd` and
`events.qmd` with **one shared script**, `assets/js/jpcc-events.js`.
It keeps public events and room hire data separate so a two-room booking
calendar can be added without rewriting the event engine. Stage 1.3 added a room-hire enquiry form; Stage 1.4 improves submission handling and adds hall photo galleries. Stage 1.6 makes the `_gotcha` honeypot less vulnerable to browser autofill and prevents false success messages if a browser fills it.

## Files and responsibilities

| File | What to edit |
| --- | --- |
| `clubs/<your-club>.qmd` | This club's details and recurring event rules (under `jpcc:` in YAML front matter) |
| `events.json` | One-off, public events that should appear on the website calendar |
| `data/rooms.json` | Names and IDs of the two hire halls and three club rooms |
| `bookings.json` | Manually confirmed room-hire records (currently empty; **not** automatically populated by form submissions) |
| `room-hire.qmd` | Public hall descriptions, photo galleries and the Formspree enquiry form |
| `room-hire-thank-you.qmd` | Success page after an accepted enquiry |
| `hall-photos-source/large`, `hall-photos-source/small` | Put hall photos here, including HEIC originals on a Mac |
| `scripts/build-hall-photos.py` | Builds thumbnails/links manifest and converts HEIC to JPEG on macOS |
| `scripts/build-club-data.py` | Build helper: reads the individual club `.qmd` pages |
| `data/clubs.json` | Generated output; **do not edit manually** |
| `assets/js/jpcc-events.js` | Shared recurrence, event listing, calendar and room-conflict engine |

Only change a recurring meeting rule **in the relevant club `.qmd` file**.
The `pre-render` step of `_quarto.yml` uses Python 3 to read *all* `.qmd` files in `clubs/`
(including subfolders) and generates `data/clubs.json` for the browser.
This build step is required because the published browser cannot directly
read Quarto YAML front matter from a `.qmd` source file.

## Add a recurring event to any club

The Clubs page automatically lists `.qmd` pages in `clubs/` (including subfolders)
as plain bullet links after `quarto render`. No edit to `clubs.qmd` is needed.
Link text uses `jpcc.name`, falling back to the page's `title`. Optional top-level
`listing-title` overrides the link text; `listing-order` places a club before
unranked clubs. These preserve the existing names and order, with new clubs
appended alphabetically.

Put this in the club page's YAML front matter (between its `---` markers):

```yaml
jpcc:
  id: example-club
  name: Example Club
  clubroom: room-1  # Large Hall; room-2 = Small Hall; null = unassigned
  events:
    - id: regular-meeting
      title: Example Club meeting
      frequency: weekly
      weekdays: [mon, thu]
      startDate: '2026-11-01'
      startTime: '18:30'
      endTime: '20:30'
      location: Johnstone Park Combined Clubrooms
      skipDates: ['2026-12-24']
```

For a **monthly** meeting, replace `frequency` / `weekdays` with:

```yaml
frequency: monthly
weekday: wed
weeks: [2, 4]  # second and fourth Wednesday each month
```

`weeks: [-1]` means the last occurrence of the weekday in the month.
You can specify several recurring event entries in one club's `events:` list.
You can add an `until: '2027-12-31'` ending date. Without `until`, recurrence
continues for as long as the calendar asks for it. `interval: 2` gives every
second week or every second month. All dates are YYYY-MM-DD and times are
**quoted** 24-hour HH:MM, on the same day, in **Australia/Adelaide** local time.
`startTime` is required; `endTime` may be omitted for public events whose
finishing time is unknown. **For room bookings, both `roomId` and `endTime`
are required**; otherwise the site must not assume that a room is occupied.
Supported recurrence types in stage 1: **weekly** and **monthly by weekday**.
For irregular meetings, use one-off events in `events.json` instead.

Set `jpcc.clubroom` to `room-1` (Large Hall), `room-2` (Small Hall), or
`club-1`, `club-2`, `club-3`, or `null` (no assigned room). All meetings inherit this default during the
data build. A meeting can override it with `roomId: room-2`, for example,
or `roomId: null` to avoid reserving either hall. Assigned meetings require
an `endTime`; invalid room values fail the build.

Each club needs a unique `jpcc.id`, and each schedule needs an `id` unique
within its club. Clubs with no agreed recurrence can set `events: []`.

## Club pages in this archive

Both original club pages have now been provided and incorporated **without
removing their original text or page metadata**:

- `clubs/VK5ALM-radio-club.qmd` — second/fourth Wednesday meeting starts
  at **7 pm**, as stated on the original page. No ending time or room is
  assumed. Its AHARS affiliation, address and welcome text are preserved.
- `clubs/Murray-Bridge-Christadelphians.qmd` — its original page title, empty
  subtitle and TOC setting are preserved. No recurring schedule is claimed;
  its existing 22 November 2026 event remains in `events.json`.

Each page also has a `jpcc:` front-matter section, a club-only upcoming
list, and a reference to the shared script.

## Public one-off event

Edit `events.json` (a JSON array). Example:

```json
{
  "id": "field-day-2027",
  "clubId": "vk5alm",
  "title": "Radio field day",
  "start": "2027-03-07T09:00:00",
  "end": "2027-03-07T15:00:00",
  "roomId": "room-1",
  "extendedProps": {
    "place": "Johnstone Park Combined Clubrooms",
    "url": "https://example.org/event-info"
  }
}
```

This object belongs inside the `events.json` array, separated from other
objects by commas. `roomId` is optional. For *all-day* events use date-only
`start` / `end`: the `end` is exclusive (for 22–23 September use
`"end": "2027-09-24"`). The example URL is a placeholder.

The original Christadelphians event was supplied with a 10:29 a.m. end before
its 10:30 a.m. start, and an `extendedProps.when` text that disagreed with the
date. This release removes the invalid end and conflicting text without
inventing a meeting duration. Please confirm its details.

## Room hire enquiry form (stage 1.3)

The new **Room Hire** navbar/sidebar link opens `room-hire.qmd`. The form submits
with a native HTML POST to **https://formspree.io/f/meagqraw**. Formspree must be
activated and configured under the organisation's Formspree account. **Do not
put credentials in the website files.**

It accepts contact name, email, optional telephone and organisation, hall,
start/finish dates and times (including overnight), expected attendance, one-off or
recurring hire request, event purpose and additional information. For recurring
hire, the visitor is prompted to give the pattern and end date. JavaScript
in the existing shared `assets/js/jpcc-events.js` adjusts the capacity limit
according to the hall, checks that finish is later than start (including overnight hire),
and asks for a recurring description. Native HTML fields still work without
JavaScript. The Formspree service handles the actual submission and response.

Room mapping in `data/rooms.json`:

- `room-1` = **Large Hall**, up to **80 seated**
- `room-2` = **Small Hall**, up to **25 seated**
- `club-1` = **Club Room 1**, allocated to Social Garden Group (`socgar`)
- `club-2` = **Club Room 2**, allocated to Lower Murray Radio Club (`vk5alm`)
- `club-3` = **Club Room 3**, available for long-term lease (also advertised on the Clubs page)

Included facilities: kitchen, wheelchair-accessible entrances, accessible
toilets and accessible parking. Standard hire rates apply and an additional
cleaning fee may be charged if needed; **no prices are assumed**.

**Important:** a Formspree submission is an enquiry only. It does not check
live availability, write to `bookings.json`, approve a booking, charge a fee or
lock either hall. Confirm availability manually before accepting hire. Do not
copy submitted contact data into any public site JSON. The visitor's details
are transmitted to Formspree, so make sure your organisation is comfortable
with its privacy/data-handling practices and configure the Formspree inbox.

After deployment, send **one genuine test enquiry** from the live website and
confirm it appears in your Formspree dashboard / notification inbox. The
working files and tests do **not** submit anything to Formspree.

## Two-room booking preparation (stage 2)

The rooms use IDs `room-1` (Large Hall) and `room-2` (Small Hall), as assigned
in stage 1.3. These IDs stay stable for calendar data. A club event
**only occupies a room** when that event has `roomId` set. Meetings held
elsewhere, or with an unassigned room, do not block either room.

`bookings.json` remains an empty array in this stage. It is intentionally
separate from `events.json`. An eventual manual booking record could be:

```json
{
  "id": "hire-2027-03-07-room-2",
  "roomId": "room-2",
  "title": "Private hire",
  "start": "2027-03-07T09:00:00",
  "end": "2027-03-07T12:00:00",
  "status": "confirmed"
}
```

The shared JavaScript already provides `roomOccupancyForRange()` and
`findRoomConflicts()` for room-availability calculations. Bookings with
`status: "cancelled"` are ignored. Rooms may be occupied at the same time,
but a single room cannot safely have overlapping confirmed reservations.
The Room Hire page links to separate Large Hall and Small Hall calendars beside
the photos. Each shows meetings assigned to that hall and confirmed hires;
private hires display as "Private hire". Set `jpcc.clubroom` for each club and a quoted `endTime` on its meetings,
then render and publish. Use an event-level `roomId` to override the club default
for meetings that use a different hall. Unassigned meetings are not shown on either room calendar.

**The public enquiry form exists**, but an approval workflow and live double-booking
prevention are not implemented yet. A GitHub Pages website alone
cannot safely accept or lock live reservation requests. Avoid publishing
names, phone numbers, or other private booking details in public JSON.

## Setup and build

The original `_quarto.yml` is included in this release.
**Your existing navbar, Murray Bridge News link, docked sidebar, footer,
red background, page search, website description, output location (`docs`),
Cosmo theme, table of contents, favicon, and other HTML settings have been
preserved.** Only `project.pre-render` and additional `project.resources` entries
were introduced to support the shared calendar. The pre-render script is a
Python 3 file, so Quarto invokes Python to run it; PyYAML must be installed.

The original `_quarto.yml` and both original club `.qmd` files are integrated.
The new Room Hire menu link is included in the navbar and Shortcuts sidebar. The build step invokes `python3` explicitly, rather than relying
on executable permission of the `.py` file.

Install Python/PyYAML, and use Quarto as usual:

```bash
python3 -m pip install PyYAML
python3 scripts/build-club-data.py     # optional: Quarto also runs this automatically
quarto preview
# or
quarto render
```

For GitHub Pages, commit the original source files, then publish the rendered
`docs/` site using your existing deployment process. Quarto copies
`events.json`, `bookings.json`, `data/*.json` and the shared script into it.

**Important:** opening `index.html` directly via `file://` typically blocks
fetching local JSON. Use `quarto preview` or a local HTTP server instead.

## Tests

With Node.js 18+ installed:

```bash
node --test tests/jpcc-events.test.js
```

Tests cover both clubs, monthly/weekly recurrence, exclusions and intervals,
recurrence beyond 2035, one-off events, seasonal-neutral Adelaide time labels,
room occupancy, same-room collision detection and form validation wiring.

## Stage 1.4 — Formspree submission handling and hall photographs

### Form submission (the reported “render” box)

Stage 1.3 sent the browser directly to Formspree after POST. The literal
"render" box could not be reproduced from the supplied code; it is not an
error message produced by the shared JavaScript. Formspree may display an
external validation, spam, rate-limit or other response page. **Check whether
Formspree has recorded the enquiry before trying again.**

Stage 1.4 now uses the existing `assets/js/jpcc-events.js` to POST with
`Accept: application/json`. It waits for an actual success response before
navigating to `room-hire-thank-you.html`. Invalid fields, HTTP errors,
rate-limiting and unexpected responses are displayed on the room-hire page,
without discarding the form values. The submit button is temporarily disabled
to avoid accidental duplicate requests. Without JavaScript, the ordinary HTML
form POST remains available.

The endpoint remains `https://formspree.io/f/meagqraw`.

**Formspree dashboard redirect (recommended for native fallback):** On a plan
with custom redirects, open the form in Formspree → Settings → Thank You
redirect, and paste the complete published URL for your site's
`room-hire-thank-you.html` page. If the website remains at the URL shown
at the top of this README, that would be
`https://jpcrooms.github.io/jpcc/room-hire-thank-you.html`. This is an **account setting**, not a hidden
`_next` field. With JavaScript active, the website performs its own redirect
after a successful JSON response; the Formspree dashboard redirect is still a
useful fallback for visitors without JavaScript. On plans without custom
redirects, the JavaScript success page still works.

Important: changing the redirect does **not** resolve a Formspree-side form
validation or anti-spam rejection. If a subsequent test produces an inline
error, check the Formspree submissions and spam settings, and capture the
exact error message. No live submission has been made during development.

### Hall photographs (HEIC supported on a Mac)

Two optional photo galleries have been added, with **clickable thumbnails**
that open the original converted public image at a larger size. Photos are not
yet supplied, so the page shows explanatory text until you add photos.

1. Put photos of the Large Hall in `hall-photos-source/large/`.
2. Put photos of the Small Hall in `hall-photos-source/small/`.
3. Run `quarto render` (automatically runs `scripts/build-hall-photos.py`) or
   run `python3 scripts/build-hall-photos.py` separately.
4. The site builds `assets/hall-photos/manifest.json` and copies web images to
   `assets/hall-photos/large/` and `assets/hall-photos/small/`.
5. Publish the resulting `docs/` website. Thumbnails and full-size links
   automatically appear on the Room Hire page.

**Mac HEIC support:** `build-hall-photos.py` uses `sips` (installed with macOS)
to convert `.heic`/`.heif` to JPEG. For users without `sips`, use a local image
converter or export the HEIC files as JPEG/WebP first. The conversion has not
been exercised on real hall photos in this package. Keep original HEIC files
in the `hall-photos-source` folders rather than linking them directly.

The hall cards also have **Select Large Hall** / **Select Small Hall** links;
these fill in the hall field in the enquiry form. Original names, contents,
recurring-event settings, room IDs and booking logic are otherwise unchanged.

### Stage 1.4 validation

```
node --test tests/jpcc-events.test.js
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The Quarto CLI is not installed in the test environment, so a real rendered
browser deployment and a Formspree submission still require testing on your
published website.

## Stage 1.5 — Formspree free-plan honeypot

The Room Hire form includes an **optional, empty text field** named `_gotcha`,
inside a visually hidden, non-focusable container. Do not change it to a
`type="hidden"` input or disable it: ordinary web-scraping bots sometimes fill
text fields, and Formspree silently discards submissions with `_gotcha` populated.
A normal visitor will not see or complete it.

This feature is supported by Formspree on the **free plan**. The custom AJAX
submission handling and thank-you page are unchanged; you may leave
Formspree's CAPTCHA disabled, though a honeypot offers only basic protection.
Neither a paid redirect setting nor extra JavaScript is needed.

Reference: https://help.formspree.io/articles/building-your-form/honeypot-spam-filtering

## Stage 1.6 — troubleshooting legitimate enquiries classified as spam

Formspree's `_gotcha` honeypot is a free-plan feature. A non-empty `_gotcha` field is *silently ignored* by Formspree even if the AJAX HTTP response looks successful. Earlier versions had an off-screen field labelled “Website”; some browser autofill systems may have tried to populate it. In this version the field uses `display:none` and has no autofill-attracting label. The JavaScript also prevents submission if the hidden field has a non-empty value and shows an error asking the visitor to retry without autofill.

Formspree **also has independent, automatic spam classification** which may flag legitimate test submissions. If a message shows up in Formspree's *Spam* tab, check its details and look for a *Not spam/Move to Inbox* action if one is offered. If this is unavailable, contact Formspree support with the timestamp and sample message. This cannot be fixed in the Quarto website, and a 200/OK Formspree response does **not** guarantee delivery to an inbox. For testing, use a realistic, distinct message, and avoid repeatedly sending the same short text. Check the actual Formspree inbox rather than relying only on the thank-you page.

Leave the built-in CAPTCHA disabled for this JavaScript form unless you explicitly implement Formspree's embedded reCAPTCHA integration. **Never send real personal data in a published debug screenshot.**

The existing recurring 8 Ball and Christadelphian meetings reserve `room-1`.
Social Garden and Radio Club meetings use their allocated club rooms and do not
block either hire hall. No club meetings are currently assigned to `room-2`.
Recurring rules have no ending date unless `until` is supplied, so long-term
bookings continue to appear as visitors navigate future calendar months.

## Daily Murray Bridge news with Copilot

`.github/workflows/daily-mb-news.yml` researches and publishes `mb-news.qmd`
every day at 21:17 UTC (06:47 Adelaide standard time / 07:47 daylight time).
It also supports **Actions → Daily Murray Bridge news → Run workflow**.
Scheduled jobs run from the default branch and GitHub may delay their start.

One-time GitHub setup:

1. Commit and push the workflow, prompt, builder and tests to the default branch.
2. Create a **fine-grained personal access token** owned by your personal
   GitHub account (not the organization), with the **Copilot Requests** account
   permission. Classic PATs are not supported. Store it in repository
   **Settings → Secrets and variables → Actions → New repository secret** as
   `COPILOT_PAT`. The workflow passes it as `COPILOT_GITHUB_TOKEN`; Copilot usage
   draws on that user's entitlement. No repository write permission is needed
   on this PAT. Never paste the token into chat or commit it to source.
3. Set **Settings → Pages → Build and deployment → Source** to **GitHub Actions**.
4. Allow the Actions bot to push generated updates to the default branch. Branch
   protection/rulesets must permit this workflow's commits. Ensure the
   `github-pages` environment permits deployment from the default branch without
   required manual approval if fully automatic publication is desired.
5. Run the workflow manually once and check both jobs and the published news page.

The research job has read-only repository access and uses the personal token for Copilot requests. Copilot may read files and
browse the approved news sources, but cannot write files or execute commands.
Its JSON response is checked by `scripts/build-mb-news.py`: 4–12 articles across at least two source websites and two sections,
publication dates within 30 days, approved HTTPS source URLs, duplicate detection,
summary length and consecutive evidence words found in independently fetched HTML (allowing punctuation differences while preserving numbers and word order).
Each article also needs a verified excerpt containing Murray Bridge to support
its local connection. Copilot must check every configured source and report
access problems; the validation step logs these source reports. Thin digests
and generic regional stories cannot replace the page. The prompt targets 6–12
stories but never permits invented articles to fill a quota.
All checks must pass before a candidate page is uploaded for publication.
Generation writes only to the runner temporary directory, leaving the checked-out
page untouched. Copilot failures (including exhausted allowance) and invalid
output skip publication with a warning in the Actions summary. The next daily
run tries again; the existing page and its last-fetched timestamp stay unchanged. Model output is escaped
and inserted into a fixed Quarto template, retaining the existing page's dated
linked headlines, sections and short summaries. Evidence excerpts are not published.
The page states that the digest is generated with AI assistance.

The publish job renders the site, checks the HTML, commits `mb-news.qmd` and
`docs/`, and deploys the rendered site directly to Pages. Direct deployment is
intentional: commits made with `GITHUB_TOKEN` do not trigger a separate Pages
branch build. The render job uses macOS because the existing hall-photo script
requires `sips` for HEIC originals. Other source edits are not committed by this job.

Invalid JSON, unavailable articles, empty results, expired credentials, failed
validation or a failed render stop publication and preserve the live page. If
commit succeeds but deployment fails, the repository contains the new page but
the live site remains at its previous deployment; rerun after resolving the failure.
Errors are visible in the Actions run logs. Expected data rejections are reported
as skipped updates, without a Python traceback. Publication requires the explicit
`ready=true` validation output, not merely a successful validation step. A source blocking automated access
will fail validation rather than publish unverified text. Checks confirm source
excerpts and date bounds, not the accuracy of every AI paraphrase or that the
model correctly identified the publication date; periodically review the digest.

Adjust source guidance in `.github/prompts/daily-mb-news.txt`. If adding a new
source, also update the URL permissions in the workflow and the builder's `HOSTS`.
The old news page is not treated as evidence and is retained until the first
successful automated update. This workflow does not change the club News page.

Validation: `python3 -m unittest discover -s tests -p 'test_build_mb_news.py' -v`.
