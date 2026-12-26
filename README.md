# Ovica

**Ovica – AI-Powered PCOS Wellness Companion**

Ovica is a wellness app, built for iPhone first, that aims to help
people manage and understand their daily wellness routines through
cycle tracking, symptom logging, medication reminders, lifestyle
tracking, analytics and responsible AI-powered insights.

Ovica is a wellness companion, not a diagnostic or treatment tool.

> **Early development.** Ovica currently has a welcome screen, main
> navigation and a design system. The wellness features are planned but
> not built yet, and the app does not collect, store or send any
> wellness data.

## Project Vision

Build a reliable, accessible and privacy-conscious wellness
companion that helps users understand their personal patterns
and make informed lifestyle decisions.

## Project Status

Milestones M0 (application foundation) and M1.1 to M1.3 (UI foundation:
Material package, design system and main navigation) are complete.

### Implemented

- Welcome screen. "Get Started" opens the app, and "I already have an
  account" shows a message that sign-in is coming soon
- Five tabs: Home, Cycle, Track, Insights and Profile. Each keeps its
  place when the user switches tabs
- Light and dark themes that follow the iPhone's setting
- Support for large accessibility text and VoiceOver labels
- Automated widget and theme tests

The five tabs are placeholders: each shows only a title and a short
description of what will appear there.

### Planned

None of these exist yet:

- Secure authentication
- Onboarding, including privacy and consent choices
- Personalized wellness dashboard
- Menstrual cycle and symptom tracking
- Medication reminders and adherence
- Water, sleep, mood, weight, nutrition and activity tracking
- Personal analytics and trends
- AI-generated wellness summaries
- PDF wellness reports
- Notifications
- Offline-first data storage

See `OVICA_PROJECT.md` for the full specification and roadmap.

## Technology

### In use

| Technology | Purpose |
|---|---|
| Flutter and Dart | iPhone app |
| `material_ui` | Flutter's Material widgets and theming |
| `go_router` | Navigation |
| `flutter_riverpod` | State management (set up, no state providers yet) |

### Planned

- Drift and SQLite for local storage
- Firebase Authentication, Cloud Firestore and Cloud Messaging
- Python and FastAPI for the backend and AI services

Planned choices will be validated as implementation progresses.

## Architecture

The code is organized by feature. Shared foundations, such as the theme
and the router, live in `core/`.

```
mobile/lib/
  main.dart        App entry point and root widget
  core/
    router/        Routes and navigation setup
    theme/         Colours, spacing and text styles
  features/        One folder for each part of the app
```

Features contain only screens today. Business logic and data access will
be added in separate layers when a feature needs them.

## Repository Structure

- `mobile/` – Flutter application
- `README.md` – this introduction
- `OVICA_PROJECT.md` – detailed specification, architecture and progress
- `CLAUDE.md` – instructions for AI-assisted development

Folders for the backend, documentation and design files will be added
when they have content.

## Run the App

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

## Development Principles

- Privacy and security by design
- Clean and maintainable architecture
- Offline-first functionality
- Accessible and responsive interfaces
- Automated testing
- Responsible AI
- Clear documentation

## Disclaimer

Ovica is intended for general wellness information and tracking.
It does not diagnose PCOS or other medical conditions,
prescribe medication, or replace professional medical advice.
