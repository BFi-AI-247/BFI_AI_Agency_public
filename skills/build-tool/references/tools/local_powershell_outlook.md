formerly capsule outlook 0.4.0 (legacy-rules-repo tech-stack/kapseln/outlook.md at 6c432f5)

# tool local_powershell_outlook 0.4.0

Mail drafts in classic Outlook for Windows, without automatic sending. Optional.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs how a local PowerShell program creates drafts in Outlook and finds them again in the folder of
              the sent items.
APPLIES TO:   toolset local_powershell, if the program prepares mails.
NEEDS:        the core (SKILL.md) · tool local_commands · tool local_log · tool local_powershell_runtime
```

### RULES
- 1 Prerequisites: classic Outlook for Windows, a set-up profile, a logged-in user session. The new Outlook does not know the object model. It is checked only on an explicit order, because even the COM object can start Outlook. Missing profile, missing COM binding and blocked access are reported separately.
- 2 All calls stand in `App/Modules/Outlook.psm1`. They run in a helper process of their own (`powershell.exe -NoProfile -STA`) that works off the jobs one after the other; COM objects stay there and never go into runspaces of the server.
- 3 Handover to the helper process through a channel for the user only (e.g. a named pipe with a checked access rule), with job ID and a fixed JSON schema; files only as a documented alternative with narrow rights. Mail contents never as code, command line or script parameter.
- 4 A draft job carries `request_id`, recipients, CC, subject, plain text or cleaned HTML parts, the account and optionally explicitly chosen attachments. BCC, another sender account or a shared mailbox only from the order. Recipients, files and limits are checked beforehand; the program does not resolve unknown recipients itself.
- 5 Draft: create a `MailItem`, set the chosen account, open the window, take over the signature of Outlook and insert the content into the existing HTML text; images of the signature are kept. If the expected signature is missing, the program reports that instead of inventing one.
- 6 `Save()` is called explicitly if a saved draft is promised. States kept apart: `angefordert` (requested), `geöffnet` (opened), `gespeichert` (saved), `unklar` (unclear), `gesendet gefunden` (sent found). An open window is not a saved draft; the ID of an item can change when it is moved.
- 7 The `request_id` is noted locally before the step to the outside and, where possible, on the item. Before a new draft, an existing one is searched for. After a crash there is no "exactly once"; an unclear job is cleared up before a second one arises.
- 8 No automatic `Send()`. The human checks and sends in the Outlook window. Sending by the program is a tool of its own with an order of its own. A find under "Sent Items" is no proof of delivery or reading.
- 9 Reconciliation: only in the chosen account, with limits for period, number of items and run time; a truncated search is reported. The identifying feature is an ID together with account, recipients, time and domain reference; subject and text alone are not enough. Result: `Treffer` (hit), `mehrdeutig` (ambiguous), `kein Treffer im Suchbereich` (no hit in the search area), `Suche unvollständig` (search incomplete) or `Fehler` (error). Marks set by hand stay recognizable as such.
- 10 Attachments, reading the inbox, saving attachments, replying and forwarding are each an extension of its own with fixed selection, rights, file names and repetition; "Outlook" alone does not allow processing of the whole mailbox.
- 11 Errors: "Outlook busy", dialogs, lost connection and time-out are handled explicitly; a time-out does not end the effect. As long as an action is unclear, no second one starts. The Outlook process of the user is never ended; own COM references are released in reverse order, never a blind `Quit()`.
- 12 Contents and recipients do not go into the log (tool local_log). Outlook needs no access key. A scheduled run without a logged-in user is no way for Outlook.
- Reason: Between the effect in Outlook and the own confirmation there is no common transaction; therefore the human decides on sending, and unclear cases are cleared up instead of repeated.
- Test: in the build environment an adapter with fixed answers (tool local_tests). On the target computer: draft, saving, signature with image, umlauts and Cyrillic, optionally attachment, changed subject, several accounts, no hit, repetition after a lost confirmation. A real test sending only on an order of its own to named recipients; otherwise it stays open.
- State: Recommendation (unevidenced) – there is no precedent in the own stock; draft, signature and limited search exist in a program outside this stock, saving, helper process, several accounts and attachments nowhere.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Das Werkzeug legt Mails als Entwurf in deinem Outlook an, mit deiner Signatur. Senden tust du selbst; danach kann das
Werkzeug nachsehen, ob die Mail unter „Gesendete Elemente“ liegt.
