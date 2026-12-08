# Prompts Used (Module 5)

AI tool used: Claude (Anthropic), Claude.ai.

## Prompt 1

> Build Your Minimal Flask Application. Move the same product slice you tested in Module 4 into Flask. [Full Module 5 assignment text, including: a working Flask application that runs in Codespaces; at least one route/request-response path; business logic separate from route code; a deliberate data/state boundary; one complete user path; evidence that at least one acceptance criterion was tested against the working Flask implementation; meaningful Git commits; and the artifact `docs/decisions/m5-implementation-finding.md`.]
>
> Tell me what you need, and ask me if you have questions. Also search previous chats for the Module 4 work.

## Prompt 2 (answers to Claude's questions)

> My CTS-285 is in my GitHub already, use the GitHub integration. I forgot which folder it is in. Push it straight to main. It's still the same slice. I'm fine with in-memory.

## Prompt 3

> [Screenshots of the Canvas rubric: Flask Structure & Responsibility Boundaries; Migrated Product Behavior & Traceability; Testing & Acceptance-Criteria Evidence; Implementation Evaluation & GitHub Evidence.] Use this rubric and do everything that gets it to mastery.

## What the AI did

- Found two M4 prototypes in the repo, carried `m4-prototype/m4-prototype/` forward and checked why `st01-prototype/` would not work under Flask (`evidence/st01-global-store-check.txt`).
- Copied the M4 logic, store and tests unchanged, then wrote the Flask routes, template and tests.
- Committed two tests as strict `xfail` when they failed on the direct port, then fixed the cause and recorded the before/after output.
- Wrote the README and `docs/decisions/m5-implementation-finding.md`.

## What I need to do myself

- Run the app once in my own Codespace and play a game.
- Read the finding and make sure I can explain each point and each test in my own words.
