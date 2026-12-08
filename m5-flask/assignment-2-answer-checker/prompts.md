# Prompts Used (Module 5)

AI tool used: Claude (Anthropic), Claude.ai.

## Prompt 1

> Build Your Minimal Flask Application. Move the same product slice you tested in Module 4 into Flask. [Full Module 5 assignment text, including: a working Flask application that runs in Codespaces; at least one route/request-response path; business logic separate from route code; a deliberate data/state boundary; one complete user path; evidence that at least one acceptance criterion was tested against the working Flask implementation; meaningful Git commits; and the artifact `docs/decisions/m5-implementation-finding.md`.]
>
> Tell me what you need, and ask me if you have questions. Also search previous chats for the Module 4 work.

## Prompt 2 (answers to Claude's questions)

> My CTS-285 is in my GitHub already, use the GitHub integration. I forgot which folder it is in. Push it straight to main. It's still the same slice. I'm fine with in-memory.

## Prompt 3

> [I used screenshots of the Canvas rubric to help me make it] then said Use this rubric and do everything that gets it to mastery.

## What the AI did

- Found two M4 prototypes in the repo, carried `m4-prototype/m4-prototype/` forward and checked why `st01-prototype/` would not work under Flask (`evidence/st01-global-store-check.txt`).
- Copied the M4 logic, store and tests unchanged, then wrote the Flask routes, template and tests.
- Committed two tests as strict `xfail` when they failed on the direct port, then fixed the cause and recorded the before/after output.
- Wrote the README and `docs/decisions/m5-implementation-finding.md`.

## What I need to do myself

- Run the app once in my own Codespace and play a game.
- Read the finding and make sure I can explain each point and each test in my own words.

---

# Assignment 2 prompts (grow the app with one connected story)

## Prompt 4

> Your minimal Flask application proved that one product slice could survive the move into a web framework. Now grow that application by implementing one connected DataMan story or feature and evaluating what the added behavior changes. [Full assignment text: choose one connected story; identify its evidence before coding; build one vertical slice (user action → Flask → logic → state/data → response); test the feature and rerun behavior that already worked; classify mismatches; record an implementation decision note; leave a reviewable Git history.] If you have questions, let me know.

## Prompt 5

> Did it affect the previous work we did?

## Prompt 6

> Move the 2nd assignment into another folder within m5, because the way you had it confuses me and it's very unorganized.

## What the AI did (Assignment 2)

- Picked US-02 (retry, built on US-01 answer checking) from my backlog and committed the before-coding evidence first.
- Wrote `dataman/answer_checker.py`, its routes and page, feature tests for each acceptance criterion, and change-impact tests.
- The change-impact tests found that using Answer Checker crashed Number Guesser (shared cookie key). It committed them as `xfail`, fixed the cause, and recorded it in `docs/decisions/m5-feature-answer-checker.md`.
- Split Module 5 into one folder per assignment.

## What I need to do myself (Assignment 2)

- Run this folder's app in my Codespace and try both pages.
- Make sure I can explain the crash, its two causes, and the fix in my own words.
