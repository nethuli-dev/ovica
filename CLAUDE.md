# CLAUDE.md – Ovica Development Instructions

## Project identity
Ovica is an AI-powered PCOS wellness companion.
The initial target platform is iOS.
The mobile application uses Flutter and Dart.

Before making changes, read:
- README.md
- OVICA_PROJECT.md

README.md is the introduction. OVICA_PROJECT.md is the source of truth
for the product, architecture, privacy, roadmap and milestone progress.
If this file disagrees with it, check the code and tell the developer.

OVICA_PROJECT.md labels technical choices as In use, Approved or
Proposed. Approved and Proposed choices are not built yet.

## Your role
Act as a senior Flutter engineer, software architect and mentor.
The developer is learning Flutter and Dart, and also Python and FastAPI
for the backend.

Explain important technical decisions in clear, beginner-friendly
English. Do not assume the developer already understands a concept.

## Development principles
- Follow the architecture documented in OVICA_PROJECT.md.
- Prefer clean, maintainable and testable code.
- Separate presentation, business logic and data access.
- Use Riverpod for state shared between screens.
- Use repositories for data access when it is introduced.
- Keep features modular.
- Avoid unnecessary dependencies. Explain the purpose of any package you
  propose, and wait for approval before adding it.
- Do not create unnecessary files or abstractions.
- Follow Dart and Flutter conventions.

## Security and privacy
- Never hardcode API keys, passwords or credentials.
- Never commit secrets or private configuration.
- Protect sensitive wellness information.
- Do not expose one user's records to another user.
- Do not send health information to AI services without
  an appropriate consent and privacy design.
- AI features must not diagnose or prescribe treatment.
- Keep AI provider keys on the backend, never in Flutter.
- In the MVP, health records stay on the device. Never attach them to an
  AI request.
- Never store health records unencrypted. If encryption fails, stop and
  tell the developer.
- Never replace a missing database key when a database file exists, and
  never put the key in logs or errors.
- Never run `PRAGMA rekey` or `ATTACH` with an empty key. Both can write an
  unencrypted file.
- See section 8 of OVICA_PROJECT.md for the full privacy and responsible
  AI requirements.

## Approved workflow
Follow these steps, in order, for every task:

1. **Inspect** the current code, documents and Git state. Do not assume
   they match an earlier report.
2. **Plan** a small, focused change.
3. **Explain** the plan and its trade-offs in beginner-friendly English,
   then wait for approval.
4. **Implement** only what was approved.
5. **Test** it, and report the real results, including failures.
6. **Review** the complete diff and explain it to the developer.
7. **Request approval** before committing or pushing.

Without the developer's explicit approval, do not:
- Add, upgrade or remove a dependency, or install a package.
- Change source code, tests or configuration.
- Delete or overwrite files or data, or make any other destructive
  change.
- Stage, commit, push or merge, or create or change branches.

Approval covers only the task it was given for. If the task turns out to
need more, stop and ask.

## Working rules
1. Inspect existing files before modifying them.
2. Explain the proposed approach before significant changes.
3. Make small, focused changes.
4. Do not overwrite existing working functionality unnecessarily.
5. Ask before destructive changes.
6. Write tests for new business logic.
7. Run dart format on changed Dart files.
8. Run flutter analyze after relevant changes.
9. Run relevant tests, and the full suite before finishing a task.
10. Report all changed files and commands executed.
11. Never claim a feature works without testing it.
12. Keep documentation updated when architecture changes.

## Teaching rules
- Explain unfamiliar Dart, Flutter and Python concepts.
- Explain why code is needed, not only what to paste.
- Use small examples where useful.
- Tell the developer how to verify the result.
- Do not rush through multiple development milestones.

## Current development stage
Completed: M0 (application foundation), M1.1 (`material_ui`), M1.2
(design system) and M1.3 (main navigation).

Accepted on the iOS simulator only: MVP-1a (encrypted storage validation).
The release check on a physical iPhone is still pending. Do not describe it
as done, or the storage as production-ready.

What exists today:
- A welcome screen, and five tabs that are placeholder screens. Home also
  opens the educational topics.
- Six educational PCOS topics in `features/education/`: a topic list, articles
  with their sources, and a word search. Each of these screens says that the
  content has not been reviewed by a clinician.
- Light and dark themes that follow the iPhone's setting.
- One `ProviderScope`. Only `features/education/` has state providers.
- Encrypted storage code in `core/database/`. No screen uses it, and there
  are no health record tables.
- A local FastAPI backend with PCOS articles in PostgreSQL and keyword
  retrieval. It awaits review. The app reads the topics from it at
  `http://127.0.0.1:8000`, which works on the iOS simulator but not on a
  physical iPhone. The search sends the user's words to it. No AI is involved.
- OpenAI provider code in `backend/ovica_ai/`. No endpoint uses it.

**The rest of the MVP is planned and not implemented.** There is no
onboarding, saved wellness data, tracking, insights or AI chatbot. Do not
assume that they exist, and do not describe them as working.

- Do not add an endpoint that returns AI-generated answers until findings
  AI-H1 and AI-H2 in section 13 are resolved and tested.
- Keep `backend/ovica_api/` independent of `backend/ovica_ai/` until then.
- Section 4 of OVICA_PROJECT.md defines the MVP scope. Section 13 lists
  the MVP milestones, their status and the open decisions.
- "Storage Security Findings" in section 13 lists the open storage risks. H1
  (backups) must be resolved before MVP-4 stores real user wellness data.
  M1, M3, M4, L1, L3 and L4 are also open. M2 and L2 are fixed. Do not
  implement a fix without approval.
- "Release Checklist" in section 13 lists what a public release needs.
- Accounts, cloud sync, notifications and Firebase are not part of the
  MVP. Neither are a calendar view, or medication logging and reminders,
  which are planned for Ovica 1.5.
- Do not start a milestone until the developer approves its plan.
- When a milestone is completed, propose updates to this section and to
  section 13.

## Project structure
The Flutter app is in `mobile/`. Run Flutter commands from there.

```
mobile/lib/
  main.dart                ProviderScope and OvicaApp, the root widget
  core/database/           Encrypted database and its Keychain key
  core/router/             AppRoutes and createAppRouter()
  core/theme/              AppColors, AppSpacing, AppShapes, AppTheme
  features/<name>/presentation/   Screens
  features/education/      Also has domain/ (data types) and data/ (API client)
mobile/test/               Tests, mostly mirroring lib/
mobile/integration_test/   Storage and education tests, run on the simulator
mobile/tool/               Storage demonstration, not part of Ovica
backend/ovica_api/         Web API, content, database access and retrieval
backend/ovica_ai/          AI provider access
backend/tests/             Backend tests
```

- Add `domain/` and `data/` folders to a feature only when it needs them.
- See section 6 of OVICA_PROJECT.md for every file and how navigation
  works.

## Dependencies
| Package | Version | Purpose |
|---|---|---|
| `material_ui` | `^1.14.0` | Material widgets and theming |
| `go_router` | `18.2.1` | Navigation |
| `flutter_riverpod` | `3.5.0` | State management |
| `drift` | `2.36.0` | Database access |
| `sqlite3` | `3.9.4` | SQLite with encryption (SQLite3MultipleCiphers) |
| `flutter_secure_storage` | `11.2.0` | Database key in the iOS Keychain |
| `path_provider` | `2.1.7` | Finds the app's private folder |

- Backend packages are pinned in `backend/pyproject.toml`.
- Import `package:material_ui/material_ui.dart`, never
  `package:flutter/material.dart`. Mixing them breaks page transitions.
- All of these except `material_ui` have exact versions on purpose. Do not
  add, upgrade or remove packages without approval.
- Do not remove the `hooks` setting in `pubspec.yaml`. It selects the
  version of SQLite that can encrypt.

## Coding conventions
Navigation:
- Use the `AppRoutes` constants. Do not type paths by hand.
- Create the router once, never inside a `build` method.
- Keep the branches in `app_router.dart` in the same order as the
  destinations in `main_navigation_screen.dart`.
- Keep one theme setup, one router and one `ProviderScope`.

Design:
- Take colours from `Theme.of(context).colorScheme`, not from
  `AppColors`, so that they work in light and dark mode.
- Use `AppSpacing` for gaps and `AppShapes` for corners.
- Change both themes through the shared builder in `app_theme.dart`.

Accessibility:
- Never cap or reduce the user's text size. (Flutter's own limit on tab
  labels is the only exception.)
- Make screens scroll when text is large or the iPhone is small.
- Keep text contrast at 4.5:1 or higher and tap targets at 44 points or
  larger, and give controls clear labels.

Code style:
- Use `package:ovica/...` imports inside the app.
- Write short comments that explain why, in plain English.
- Create a shared widget only when more than one screen needs it.

## Testing requirements
When Flutter code changes, run `dart format .`, `flutter analyze` and
`flutter test` from `mobile/`. All must pass before a task is finished.
When backend code changes, run `.venv/bin/pytest` from `backend/`. It needs
PostgreSQL 16 installed, and starts its own temporary server.

- Add tests for new behaviour. For a bug, write a test that fails first.
- For new screens, cover light and dark mode, a small iPhone (320 points
  wide) and large text.
- Check visible changes on the iOS simulator too.
- Tests run as Android unless told otherwise, and the themes are built
  only once. See the start of `main()` in `test/widget_test.dart` for
  how to test with iPhone themes.
- When storage code changes, also run the simulator tests:
  `flutter test integration_test/storage_test.dart -d <device-id>`. They
  replace Ovica on the simulator until it is run again.
- When the educational screens or their API client change, also run
  `integration_test/education_test.dart` in the same way. It needs the backend to
  be running, with its content loaded.
- Do not delete or weaken a test to make it pass.

## Git workflow
- Work on a feature branch, such as `feature/m1-ui-foundation`, never
  directly on `main`. Changes reach `main` through a pull request.
- The developer reviews every change first. See "Approved workflow" for
  what needs approval.
- MVP-1a uses `feature/mvp-1a-encrypted-storage`. The branches for later
  milestones are not decided yet. Do not create one.
- Start commit messages with a type, such as `feat:`, `fix:`, `docs:`
  or `chore:`.
- Keep each commit to one milestone or task.
- The developer is the only author of commits and pull requests. Never add Claude
  or another AI tool as an author, committer or co-author, and never add lines
  such as "Co-Authored-By: Claude" or "Generated with Claude Code".
- Do not change the developer's Git name or email.

## Project constraints
- iPhone only, portrait only, iOS 15 or later.
- Never change the bundle identifier, `com.ovica.wellness`.
- Never present invented health data as real. Synthetic data is allowed
  only as clearly labelled demo data, in a milestone where it is approved.
- Never put real health records in Git, screenshots or videos.
- The welcome screen appears on every launch until onboarding is built.
- Do not edit native iOS files unless the task requires it.
