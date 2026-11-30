"""The person's own words when they arrive through a Claude Projects thread or Remote Control (ADR-0048).

In those sessions the prompt the hook receives is not the text the person typed but an envelope around it:

- a wake, `<wake ...>... <message trigger="true" from="human" trust="principal" ...>sim</message> ...</wake>`;
- a relay from the project's coordinator, with the person's messages copied by the server as
  `<cited author="user" id="..." at="...">sim</cited>` before the coordinator's own `<note>`. It comes in three
  openings: `<coordinator-relay>` (cloud), `<project_claude_message ...>` (Remote Control on the person's PC)
  or a bare `<relay from="coordinator" ...>`; in all of them a `<relay>` tag from the coordinator must come
  before the `<note>`, so a message from another thread or agent is no relay (ADR-0051).

A tap on a decision card of the project arrives in a wake as `Chose "<label>" on the decision card asking
"<question>"`; the label is read as the person's answer (ADR-0049).

Only those two shapes carry the person's words. Everything else that starts with a tag (reports from
subagents, messages from other agents, hooks, background tasks) is still automatic and approves nothing,
and so is anything a tool result or an agent's note quotes: the envelope must hold exactly one such message.
"""

from datetime import timezone
from html import unescape
import re

from .common import AifwError, timestamp

WAKE = re.compile(r"\s*<wake\s[^>]*>")
MESSAGE_OPEN = re.compile(r"<message(?=[\s>])([^>]*)>", re.IGNORECASE)
RELAY = re.compile(r"\s*<(?:coordinator-relay>|project_claude_message[\s>]|relay\s)")
RELAY_TAG = re.compile(r"<relay(?=[\s>])([^>]*)>")
CITED = re.compile(r"<cited(?=[\s>])([^>]*)>(.*?)</cited>", re.DOTALL)
SESSION_CONTEXT = re.compile(r"<session-context\b.*?</session-context[^>]*>", re.DOTALL)
# A tap on a decision card of the project reaches the thread as a human message in this wording; only the
# option's label is the answer, never the question the card asked (ADR-0049).
CARD_CHOICE = re.compile(r'^Chose\s+"(.*?)"\s+on the decision card asking\s+"', re.DOTALL)
ATTRIBUTE = re.compile(r'([\w-]+)="([^"]*)"')


def attributes(text):
    return {name: unescape(value) for name, value in ATTRIBUTE.findall(text)}


def wake_message(prompt):
    """The text of the one human message a wake carries, or None."""
    if not WAKE.match(prompt):
        return None
    opened = list(MESSAGE_OPEN.finditer(prompt))
    if len(opened) != 1:  # a second message tag is quoted text, not an envelope
        return None
    tag = attributes(opened[0].group(1))
    if tag.get("from") != "human" or tag.get("trust") != "principal" or tag.get("trigger") != "true":
        return None
    start = opened[0].end()
    end = prompt.find("</message>", start)
    if end == -1:
        return None
    text = unescape(prompt[start:end]).strip()
    card = CARD_CHOICE.match(text)
    return card.group(1).strip() if card else text


def instant(value):
    try:
        moment = timestamp(value)
    except AifwError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def relayed_message(prompt, after=None):
    """The person's latest message a coordinator relay copied, sent after `after`; None without one.

    Older messages ride along in a relay, so the time keeps a "sim" the person gave earlier from
    approving a plan asked for later. Without a time to compare, nothing counts.
    """
    if not RELAY.match(prompt):
        return None
    floor = instant(after) if after else None
    if floor is None:
        return None
    # The coordinator's own words (the project context and its note) are never the person's.
    copied = SESSION_CONTEXT.sub("", prompt)
    copied = copied.split("<note>", 1)[0]
    tag = RELAY_TAG.search(copied)
    if not tag or attributes(tag.group(1)).get("from") != "coordinator":
        return None
    found = []
    for opening, body in CITED.findall(copied):
        tag = attributes(opening)
        sent = instant(tag.get("at"))
        if tag.get("author") == "user" and tag.get("id", "").startswith("cmsg_") and sent and sent > floor:
            found.append((sent, unescape(body).strip()))
    return max(found, key=lambda item: item[0])[1] if found else None


def wake_sent_at(prompt):
    """When the wake's human message was sent (`sent-at` on the message, else on the wake), or None."""
    if wake_message(prompt) is None:
        return None
    sent = attributes(MESSAGE_OPEN.search(prompt).group(1)).get("sent-at")
    sent = sent or attributes(WAKE.match(prompt).group(0)).get("sent-at")
    return instant(sent) if sent else None


def task_text(prompt):
    """The task an envelope carries, to assess it (ADR-0053); it never approves anything.

    A wake gives its human message; a coordinator relay gives the person's cited messages (whatever their
    time) and the coordinator's note, without the session context. Any other prompt gives None.
    """
    if WAKE.match(prompt):
        return wake_message(prompt)
    if not RELAY.match(prompt):
        return None
    copied = SESSION_CONTEXT.sub("", prompt)
    head, _, rest = copied.partition("<note>")
    tag = RELAY_TAG.search(head)
    if not tag or attributes(tag.group(1)).get("from") != "coordinator":
        return None
    cited = CITED.findall(head)
    parts = [unescape(body).strip() for opening, body in cited if attributes(opening).get("author") == "user"]
    note, closed, _ = rest.partition("</note>")
    if closed:
        parts.append(unescape(note).strip())
    return "\n\n".join(part for part in parts if part) or None


def person_message(prompt, after=None):
    """What the person said, when the prompt is an envelope for it; None for any other prompt."""
    return wake_message(prompt) if WAKE.match(prompt) else relayed_message(prompt, after)
