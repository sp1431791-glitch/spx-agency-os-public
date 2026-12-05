# caldo-untangle-codebase
Use when reviewing or refactoring code (code refactor review debug test build).
Source: github.com/caldoai/skills (MIT), full text at skills/github/caldoai__skills/skills/untangle-codebase/SKILL.md. Our summary:
1. Ask which extras to do (remove comments that only restate code; remove tests that guard no behavior), then do only those.
2. List every problem before changing anything, asking one question: should these pieces change together? Three ways to get it wrong: hidden links (copied logic or values, globals set elsewhere, features split across folders, unwritten call order), needless links (callers using internals, stable code importing volatile code, parameters only one caller understands, shallow modules), surplus (pass-through wrappers, unused extension points, dead code).
3. Write down every special case (an if for one value, a parameter for one caller, a swallowed exception); each one is a missing requirement.
4. Fix, then verify behaviour is unchanged. Use our own record-replay-refactor rule first.
Not installed as a tool: it is a Claude Code slash skill; here it is reference text for our roles.
