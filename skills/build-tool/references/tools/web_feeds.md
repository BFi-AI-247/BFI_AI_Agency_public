formerly capsule web-feeds 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-feeds.md at 6c432f5)

# tool web_feeds 0.4.0

Foreign sources and own feeds.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs how a web program fetches foreign feeds and offers own contents as a feed.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_php
```

### RULES
- 1 A program has no free search on the internet. Foreign feeds are fetched only by the server, and only from a fixed list of allowed sources. It buffers the answer (e.g. 10 minutes), repairs wrongly encoded characters and delivers a uniform JSON.
- 2 The program offers own contents as an Atom feed (`feed.xml`), with `<link rel="alternate">` in every page.
- Reason: No open forwarding; the interface always sees the same form.
- Test: a source outside the list gives an error; a feed with wrong characters arrives repaired.
- State: proven.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- Lesson: Foreign feeds come with wrongly encoded characters; without repair on the server every interface shows garbled characters (rule 1).

## BLOCK B – für Menschen

Fremde Feeds holt nur der Server aus einer festen Liste; eigene Inhalte gibt es als Atom-Feed.
