formerly capsule web-zeitplan 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-zeitplan.md at 6c432f5)

# tool web_schedule 0.4.0

Static pages with a schedule.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs pages that regularly get new editions, built by an agent from a template.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_feeds
```

### RULES
- 1 A page that regularly produces new editions lies as static HTML on GitHub Pages; a workflow with a schedule (`cron`) publishes or announces new editions, e.g. as a post in a social network with an app password from secrets.
- 2 For every edition there is a feed; editions stay under a fixed address (archive).
- 3 Per edition one run of an agent from a fixed template; the previous edition is never the template.
- 4 Before every publication a final check by a list with checkable points (numbers, proper names, mix of sources, own wording, second source, completeness); the result stands in the report of the run.
- 5 Published editions are unchangeable; a later change stands as a one-liner with a time stamp at the top and in detail at the bottom.
- 6 Central pages (start page, feed) the run never builds anew: it fetches the content fresh at the state of the commit and only inserts. Every file it writes it reads back in the same run and checks the structure (expected number of entries, file footer present). It never carries on a shortened state.
- 7 Announcing happens only when the page is delivered; after the waiting time has run out, no post but catching up by hand. A file with the state of the announcements prevents double posts.
- 8 Schedule in local time: the run for the announcement starts at the earliest one hour after the edition and is adjusted at every change of daylight saving time.
- 9 What an agent researches on the internet stands in the edition completely in own wording, with link and date of the data of the source; the edition does not depend on the source staying reachable. No program stores full texts of foreign sources.
- 10 The agent opens a source in full before it uses it (snippets of a hit list are not enough). A short or empty answer on retrieval is an error, not a content; then fetch again or take another source.
- 11 For formats that report facts, the agent looks for a second, independent source for every report (copies of an agency report do not count); the final check (rule 4) checks that.
- State: proven (rules 1–11).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- Lesson: A start page that was built anew from templates instead of minimally supplemented lost a link (rule 6).
- Lesson: Text from web retrievals arrived encoded twice; build text in memory, check byte by byte before the commit, never write through a redirect of the shell.
- Lesson: Retrievals from the internet sometimes fail silently with a short error answer; without a check of size and content it is used further as content (rule 10).
- Lesson: A feed was cut off at the commit and an edition was missing; afterwards build anew completely in memory and check the structure after every commit (rule 6).

## BLOCK B – für Menschen

Eine Seite mit festen Ausgaben, etwa täglich, die ein Agent nach Vorlage baut und erst nach der Endkontrolle ankündigt.
