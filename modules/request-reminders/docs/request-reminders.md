# Request reminders

A request reminder is one short line that the agent gets again after each request of the architect. It fits what the agent should weigh every time, before it decides what to do. Content that only has to be known is an always-on rule or an instruction, and content for one kind of work is a skill.

## The document

A module has its reminders in JSON documents, `content/request-reminders/<name>.json`:

```json
{
  "reminders": [
    { "name": "label-first", "text": "Check the label of a packet before you count it." }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `name` | Yes | Lowercase letters and digits joined by single hyphens, used once in the document. A reminder of a later module replaces the one of the same name of an earlier module |
| `text` | Yes | The reminder, on one line, in the architect's own words |
| `wiring` | No | The routing lists, as the engine's `docs/content.md`, section *Routing*, gives them |
| `metadata` | No | What is recorded about the reminder, as the section *Metadata* of the same document gives it. The agent never receives it |

A reminder with a problem in `name`, `text`, or `wiring` is left out, with a wiring issue, and the others stay.

## What the agent gets

- **Once per session,** a piece of the always-on text says that the note is the architect's, that the agent weighs it before it reasons and does not mention it, and that the request wins where the two conflict. Its wording is `GUIDANCE_TEXT` of `features/reminders/wiring/shared/reminder_texts.py`. Because the agent knows the note beforehand, it does not take it for text from an unknown source.
- **After each request,** the note: one label line, then one line per reminder, in load order and then in the order of the document.

Without a reminder for the main session, neither is written.

## When the note comes

The note follows a request, which is a prompt that the architect typed or set up to run later. These turns get none:

- a report of a worker or of a background task, and a message from another agent.
- a command with nothing after it, since its steps are fixed.
- a turn of a worker. A reminder that is routed to workers only is never shown.

How a brand tells these turns apart is in the `README.md` of `features/reminders/wiring/<brand>/`.

## Limits

Two soft caps, the limits `request-reminders.text` and `request-reminders.reminders` of the profile, keep the note short: one for the characters of a reminder, and one for the reminders of a session, those of every loaded module together. A cap only warns, with a wiring issue, and every reminder still reaches the agent.
