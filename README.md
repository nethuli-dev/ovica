# Ovica

**Ovica – AI-Powered PCOS Wellness Companion**

Ovica is an iPhone app that aims to help people organise their menstrual
cycle, symptoms and daily wellness records, understand patterns in what
they record, and find clear PCOS education with its sources.

Ovica is a wellness and educational companion, not a diagnostic or
treatment platform.

> **Early development.** Today, Ovica has a welcome screen, main
> navigation, a design system and educational PCOS articles from a local
> backend. The wellness and AI features are planned but not built yet, and
> the app does not ask for or store any wellness data. Encrypted storage has
> been validated on the iOS simulator, but the app does not use it yet.

## The Problem

People managing PCOS-related wellness may need to organise different
symptoms, menstrual experiences and daily habits while finding
understandable and trustworthy information.

Their records can become fragmented. That makes it harder to look back on
personal experiences, notice patterns and prepare useful questions for
healthcare professionals.

Ovica aims to help with organised personal records, clear insights
calculated from those records, and a responsible educational AI
assistant. It is intended for adults. It does not claim to treat PCOS or
improve clinical outcomes.

## Project Status

Milestones M0 (application foundation) and M1.1 to M1.3 (UI foundation:
Material package, design system and main navigation) are complete.

MVP-1a (encrypted storage validation) is accepted on the iOS simulator. A
release build has not been checked on a physical iPhone yet.

### Implemented

- Welcome screen. "Get Started" opens the app, and "I already have an
  account" shows a message that sign-in is coming soon
- Five tabs: Home, Cycle, Track, Insights and Profile. Each keeps its
  place when the user switches tabs
- Six educational PCOS topics, opened from Home, with their sources and a word
  search. They need the local backend, and **have not been reviewed by a
  clinician**. The search sends the typed words to that backend. It does not
  answer questions, and uses no AI
- Light and dark themes that follow the iPhone's setting
- Support for large accessibility text and VoiceOver labels
- Automated widget, theme, API client and storage tests

The five tabs are placeholders: each shows only a title and a short
description of what will appear there. Home also opens the topics.

### Validated, Not Used by the App Yet

- An encrypted SQLite database, opened through Drift
- A random 256-bit key in the iOS Keychain that stays on the device and is
  not synchronised through iCloud
- If encryption or the key fails, storage refuses to open. It never saves
  plain text or silently replaces a missing key

When MVP-1a was accepted, all storage tests passed, including 4 on the simulator
with its real Keychain.

**This storage is not production-ready.** The database is not yet excluded
from backups, which must be solved before real wellness data is stored.
Warning about a missing database and recovering from a lost key are not
built either. "Storage Security Findings" in section 13 of
[OVICA_PROJECT.md](OVICA_PROJECT.md) lists every finding: H1, M1, M3, M4,
L1, L3 and L4 are open, and M2 and L2 are fixed.

### Planned MVP

**None of these exist yet:**

- Onboarding and profile setup
- Home dashboard
- Period and cycle tracking
- Symptom tracking with severity
- Daily logging of mood, sleep, water and notes
- Personal wellness history, and insights calculated from it
- Ask Ovica, an educational AI chatbot that shows its sources
- Saved questions for healthcare appointments
- Privacy information, and deletion of all personal data

A calendar view, and medication logging and reminders, are planned for
Ovica 1.5, not the MVP. Later releases are described in the roadmap in
[OVICA_PROJECT.md](OVICA_PROJECT.md), which is the complete product and
technical specification.

## Technology

### In use

| Technology | Purpose |
|---|---|
| Flutter and Dart | iPhone app |
| `material_ui` | Flutter's Material widgets and theming |
| `go_router` | Navigation |
| `flutter_riverpod` | State management |
| Drift with SQLite3MultipleCiphers | Encrypted database (tested on the simulator, no screen uses it yet) |
| iOS Keychain | Storage for the encryption key (tested on the simulator, no screen uses it yet) |
| Python and FastAPI | Local backend for the educational articles |
| PostgreSQL | Educational articles and their sources |
| OpenAI, model `gpt-6-luna` | AI provider (access check only, no endpoint uses it) |

### Planned for the MVP

Chatbot answers from the AI provider, through the backend only. They wait
until two open AI safety findings are resolved and tested.

## Architecture

### Current

The code is organized by feature. Shared foundations, such as the theme,
the router and encrypted storage, live in `core/`.

```
mobile/lib/
  main.dart        App entry point and root widget
  core/
    database/      Encrypted database and its key
    router/        Routes and navigation setup
    theme/         Colours, spacing and text styles
  features/        One folder for each part of the app
```

`features/education/` has separate folders for its data types, its access to
the backend and its screens. The other features contain only screens today.

### Proposed for the MVP

The app already reads articles from the backend. It does not use the encrypted
database yet, and there are no AI answers:

```text
iPhone app (Flutter)
  -> Encrypted database on the device: personal health records
  -> Backend (FastAPI): chat messages and educational topics only
       -> PostgreSQL: educational articles and sources
       -> External AI provider
```

- Health records are designed to stay on the device. The app will not
  attach them to chat messages.
- Tracking and insights are designed to work without the backend.
- AI provider keys will stay on the backend, never in the app.
- The assistant will not diagnose, prescribe or interpret test results.

## Repository Structure

- `mobile/` – Flutter application
- `backend/` – FastAPI backend, educational content and its tests
- `README.md` – this introduction
- [`OVICA_PROJECT.md`](OVICA_PROJECT.md) – complete specification,
  architecture, roadmap and progress
- [`CLAUDE.md`](CLAUDE.md) – instructions for AI-assisted development

Folders for documentation and design files will be added when they have
content.

## Run the App

These steps run the current Flutter app. The educational topics also need the
backend, running on the same Mac at `http://127.0.0.1:8000`. To set that up, see
"Current Backend" in section 5 of [`OVICA_PROJECT.md`](OVICA_PROJECT.md).
Without it, those screens say "Cannot connect".

You need:

- A Mac with Xcode and an iPhone simulator
- Flutter 3.47 or later, with Dart 3.13.2 or later

Run `flutter doctor` to check your setup. Then, from the repository root:

```sh
cd mobile
flutter pub get
open -a Simulator
flutter run
```

If several devices are listed, choose one with `flutter run -d <device-id>`.
While the app is running, press `r` for hot reload or `q` to quit.

The app supports iPhones with iOS 15 or later, in portrait.

## Check the Code

From `mobile/`:

```sh
dart format .
flutter analyze
flutter test
```

From `backend/`, with PostgreSQL 16 installed, and after creating `.venv` as
described under "Current Backend" in [`OVICA_PROJECT.md`](OVICA_PROJECT.md):

```sh
.venv/bin/pytest
```

## Development Principles

- Privacy and security by design
- Clean and maintainable architecture
- Personal records kept on the device
- Accessible and responsive interfaces
- Automated testing
- Responsible AI
- Clear documentation

## Disclaimer

Ovica is intended for general wellness tracking and education.
It does not diagnose PCOS or other medical conditions,
prescribe medication, or replace professional medical advice.
