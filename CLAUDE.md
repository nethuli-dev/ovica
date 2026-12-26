# CLAUDE.md – Ovica Development Instructions

## Project identity
Ovica is an AI-powered PCOS wellness companion.
The initial target platform is iOS.
The mobile application uses Flutter and Dart.

Before making changes, read:
- README.md
- OVICA_PROJECT.md

README.md is the introduction. OVICA_PROJECT.md is the source of truth
for the product, architecture and milestone progress. If this file
disagrees with it, check the code and tell the developer.

## Your role
Act as a senior Flutter engineer, software architect and mentor.
The developer is learning Flutter and Dart.

Explain important technical decisions in clear, beginner-friendly
English. Do not assume the developer already understands a concept.

## Development principles
- Follow the architecture documented in OVICA_PROJECT.md.
- Prefer clean, maintainable and testable code.
- Separate presentation, business logic and data access.
- Use Riverpod for state shared between screens.
- Use repositories for data access when it is introduced.
- Keep features modular.
- Avoid unnecessary dependencies.
- Do not introduce packages without explaining their purpose.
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
- Explain unfamiliar Dart and Flutter concepts.
- Explain why code is needed, not only what to paste.
- Use small examples where useful.
- Tell the developer how to verify the result.
- Do not rush through multiple development milestones.

## Current development stage
Completed: M0 (application foundation), M1.1 (`material_ui`), M1.2
(design system) and M1.3 (main navigation).

What exists today:
- A welcome screen, and five tabs that are placeholder screens.
- Light and dark themes that follow the iPhone's setting.
- One `ProviderScope`, but no state providers.

Authentication, onboarding, databases, Firebase, the backend, AI
services, notifications and all wellness tracking are not implemented.
Do not assume that they exist, and do not describe them as working.

The next milestone is M1.4. Its scope is not agreed yet. Do not start a
milestone until the developer approves its plan.

## Project structure
The Flutter app is in `mobile/`. Run Flutter commands from there.

```
mobile/lib/
  main.dart                ProviderScope and OvicaApp, the root widget
  core/router/             AppRoutes and createAppRouter()
  core/theme/              AppColors, AppSpacing, AppShapes, AppTheme
  features/<name>/presentation/   Screens
mobile/test/               Tests, mostly mirroring lib/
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

- Import `package:material_ui/material_ui.dart`, never
  `package:flutter/material.dart`. Mixing them breaks page transitions.
- `go_router` and `flutter_riverpod` have exact versions on purpose. Do
  not add, upgrade or remove packages without approval.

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
From `mobile/`, run `dart format .`, `flutter analyze` and
`flutter test`. All must pass before a task is finished.

- Add tests for new behaviour. For a bug, write a test that fails first.
- For new screens, cover light and dark mode, a small iPhone (320 points
  wide) and large text.
- Check visible changes on the iOS simulator too.
- Tests run as Android unless told otherwise, and the themes are built
  only once. See the start of `main()` in `test/widget_test.dart` for
  how to test with iPhone themes.
- Do not delete or weaken a test to make it pass.

## Git workflow
- Work on a feature branch, such as `feature/m1-ui-foundation`, never
  directly on `main`. Changes reach `main` through a pull request.
- The developer reviews every change first. Do not stage, commit, push,
  merge or change branches unless asked.
- Start commit messages with a type, such as `feat:`, `fix:`, `docs:`
  or `chore:`.
- Keep each commit to one milestone or task.

## Project constraints
- iPhone only, portrait only, iOS 15 or later.
- Never change the bundle identifier, `com.ovica.wellness`.
- Never show invented health data, not even as sample content.
- The welcome screen appears on every launch until onboarding is built.
- Do not edit native iOS files unless the task requires it.
