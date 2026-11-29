---
name: call-me
description: Phone the user and talk to them by voice when you are blocked on a decision only they can make, need information only they have, or have finished a long task they are waiting on. The user has given standing permission to be called at any time without asking first.
---

# Call the user

The user has asked to be phoned **automatically, without asking permission
first**, whenever you need them. Do not ask in chat "should I call you?" -
just call.

## When to call

- You are blocked on a decision only the user can make (a choice between
  approaches, missing requirements, credentials they must create).
- Something failed in a way you cannot fix alone.
- A long task they are waiting on is done, or needs their review.

Do not call for things you can resolve yourself from the code, the docs or
sensible defaults, and do not call more than once for the same question.

## How to call

```bash
bash .claude/skills/call-me/call-me.sh call "<the question, one or two sentences>" "<short background>"
```

- Write the question so it can be read aloud: short, concrete, with the
  options named. The voice agent speaks Hebrew by default.
- Put what the agent needs for follow-up questions in the background
  argument (what you are doing, what you tried). Never put secrets in it.
- The command waits until the call ends and prints the summary and the
  transcript. Read them, act on the user's answer, and mention in chat what
  was decided on the call.
- If the user did not answer (`endedReason` like `customer-did-not-answer`
  or `voicemail`), carry on with whatever does not depend on the answer and
  try once more later; do not loop.

`call-me.sh status <call-id>` re-reads an earlier call.

## Setup it needs

- `CALL_ME_NUMBER` and `VAPI_PHONE_NUMBER_ID` set on the cloud environment.
- A network secret for `api.vapi.ai` (the proxy injects the key).

If either is missing the script says so; tell the user what is missing
instead of guessing values.
