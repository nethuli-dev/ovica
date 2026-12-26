# Ovica mobile app

The Flutter application for Ovica, an AI-powered PCOS wellness companion.
Ovica is a wellness companion, not a diagnostic or treatment tool.

This file is a quick guide to the app's code. See `../README.md` for an
introduction to the project, and `../OVICA_PROJECT.md` for the full
specification, architecture and roadmap.

## Current status

Milestones M0 to M1.3 are complete.

### Implemented

- Welcome screen. "Get Started" opens Home, and "I already have an
  account" shows a message that sign-in is coming soon
- Five tabs (Home, Cycle, Track, Insights and Profile) that keep their
  place when the user switches. Each is a placeholder with only a title
  and a short description
- Light and dark themes that follow the iPhone's setting

### Planned, not built yet

- Authentication and onboarding
- Cycle, symptom, medication and lifestyle tracking
- Local database, backend and cloud services
- Analytics, AI summaries, reports and notifications

The app does not collect, store or send any wellness data.

## Requirements

- A Mac with Xcode and an iPhone simulator
- Flutter 3.47 or later, with Dart 3.13.2 or later

## Run the app

From the repository root:

```sh
cd mobile
flutter pub get
open -a Simulator
flutter run
```

These install the dependencies, open the iOS simulator, then build and
start the app.

If several devices are listed, choose one with `flutter run -d <device-id>`.
While the app is running, press `r` for hot reload or `q` to quit.

## Check the code

From `mobile/`:

```sh
dart format .
flutter analyze
flutter test
```

These format the code, look for mistakes without running the app, and
run the automated tests.

One test, for tab label widths, uses Apple's system font and is skipped
on computers other than a Mac.

## Structure

```text
lib/
  main.dart                ProviderScope and OvicaApp, the root widget
  core/
    router/                Route paths and navigation setup
    theme/                 Colours, spacing and text styles
  features/
    onboarding/            Welcome screen
    navigation/            Bottom navigation bar around the five tabs
    home/                  Placeholder screen
    cycle/                 Placeholder screen
    track/                 Placeholder screen
    insights/              Placeholder screen
    profile/               Placeholder screen
test/                      Widget and theme tests
ios/                       Native iOS project
```

- Code is organized by feature, and shared foundations live in `core/`.
- Features contain only a `presentation/` folder today. `domain/` and
  `data/` are added when a feature needs them.
- GoRouter manages navigation. The welcome screen is outside the tabs,
  and each tab has its own history.
- Riverpod is set up through one `ProviderScope`, but there are no state
  providers yet.

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `material_ui` | `^1.14.0` | Material widgets and theming |
| `go_router` | `18.2.1` | Navigation |
| `flutter_riverpod` | `3.5.0` | State management |
| `cupertino_icons` | `^1.0.8` | iOS-style icons (from the Flutter template, not used yet) |

For development, `flutter_test` runs the tests and `flutter_lints`
(`^6.0.0`) provides the code style rules.

Import Material widgets from `package:material_ui/material_ui.dart`,
not `package:flutter/material.dart`.

## iOS configuration

- Display name: Ovica
- Bundle identifier: `com.ovica.wellness` (do not change)
- iPhone only, portrait only, iOS 15 or later
