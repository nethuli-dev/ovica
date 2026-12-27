# Ovica mobile app

The Flutter application for Ovica, an AI-powered PCOS wellness companion.
Ovica is a wellness companion, not a diagnostic or treatment tool.

This file is a quick guide to the app's code. See `../README.md` for an
introduction to the project, and `../OVICA_PROJECT.md` for the full
specification, architecture and roadmap.

## Current status

Milestones M0 to M1.3 are complete. MVP-1a (encrypted storage validation)
is accepted on the iOS simulator. Its release check on a physical iPhone
is still pending.

### Implemented

- Welcome screen. "Get Started" opens Home, and "I already have an
  account" shows a message that sign-in is coming soon
- Five tabs (Home, Cycle, Track, Insights and Profile) that keep their
  place when the user switches. Each is a placeholder with only a title
  and a short description
- Light and dark themes that follow the iPhone's setting
- Encrypted storage code, which no screen uses yet

The app does not collect, store or send any wellness data.

None of the features in the next three sections are built yet.
`../OVICA_PROJECT.md` has the full scope of each release.

### Planned for MVP

- Onboarding and profile setup
- Home dashboard
- Period and cycle tracking, with recorded cycle lengths
- Symptom tracking with severity
- Daily logging of mood, sleep, water and notes
- Personal wellness history and insights
- Ask Ovica, an educational AI chatbot that shows its sources
- Saved questions for healthcare appointments
- Health records in the encrypted database, and deletion of all personal
  data
- Backend for the chatbot and educational content, running locally

### Planned for Ovica 1.5

- Calendar view and clearly labelled period estimates
- Medication logging and reminders
- Goals and achievements
- Nutrition and fitness tracking
- More advanced analytics
- Personal wellness summaries and personalised habit suggestions
- Appointment preparation improvements
- Data export, including PDF reports
- Theme choice inside the app

### Planned for Later Releases

- Ovica 2.0: authentication, cloud sync, public backend deployment,
  multi-device access, advanced notifications and expanded privacy
  controls
- Ovica 3.0: evaluated, non-diagnostic machine learning components,
  semantic retrieval, advanced RAG, HealthKit integration and
  clinician-supported workflows, subject to appropriate review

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

### Storage tests on the simulator

These use the simulator's real Keychain:

```sh
flutter test integration_test/storage_test.dart -d <device-id>
```

To see encrypted storage working, run the demonstration app. It saves only
test text, and adds one record each time it starts. Wait until "Records:"
appears before closing it.

```sh
flutter run -t tool/storage_check.dart
```

Both take Ovica's place on the simulator until you run Ovica again.

When MVP-1a was accepted, 75 Flutter tests and 4 simulator integration
tests passed.

## Structure

```text
lib/
  main.dart                ProviderScope and OvicaApp, the root widget
  core/
    database/              Encrypted database and its key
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
test/                      Widget, theme and storage tests
integration_test/          Storage tests that run on the simulator
tool/                      Storage demonstration, not part of Ovica
ios/                       Native iOS project
```

- Code is organized by feature, and shared foundations live in `core/`.
- Features contain only a `presentation/` folder today. `domain/` and
  `data/` are added when a feature needs them.
- GoRouter manages navigation. The welcome screen is outside the tabs,
  and each tab has its own history.
- Riverpod is set up through one `ProviderScope`, but there are no state
  providers yet.

## Encrypted storage

`openEncryptedDatabase()` in `core/database/encrypted_database.dart` opens
a Drift database that is encrypted with SQLite3MultipleCiphers.

- The key is 256 random bits, kept in the iOS Keychain. It can be read only
  while the iPhone is unlocked (`unlocked_this_device`), and is not copied
  to other devices or iCloud.
- If anything is unsafe, it throws a `StorageException`. It never opens an
  unencrypted database, and never replaces a missing key when a database
  file exists.
- Calls that overlap share one preparation, so they cannot create
  competing keys.

**It is not ready for real wellness data.** Still open:

- H1: the database is not excluded from backups. This must be resolved
  before MVP-4 stores real user data.
- M1: a release build has not been checked on a physical iPhone.
- M3: there is no warning when the database is missing.
- M4: there is no recovery or "delete and start again" choice when the key
  is lost.

The low-priority findings L1, L3 and L4 are also open. M2 (opening the
database twice at once) and L2 (missing tests) are fixed. See "Storage
Security Findings" in section 13 of `../OVICA_PROJECT.md` for details.

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `material_ui` | `^1.14.0` | Material widgets and theming |
| `go_router` | `18.2.1` | Navigation |
| `flutter_riverpod` | `3.5.0` | State management |
| `drift` | `2.36.0` | Database access |
| `sqlite3` | `3.9.4` | SQLite with encryption (SQLite3MultipleCiphers) |
| `flutter_secure_storage` | `11.2.0` | Encryption key in the iOS Keychain |
| `path_provider` | `2.1.7` | Finds the app's private folder |
| `cupertino_icons` | `^1.0.8` | iOS-style icons (from the Flutter template, not used yet) |

For development, `flutter_test` and `integration_test` run the tests, and
`flutter_lints` (`^6.0.0`) provides the code style rules.

Do not remove the `hooks` setting in `pubspec.yaml`. It selects the version
of SQLite that can encrypt.

Import Material widgets from `package:material_ui/material_ui.dart`,
not `package:flutter/material.dart`.

## iOS configuration

- Display name: Ovica
- Bundle identifier: `com.ovica.wellness` (do not change)
- iPhone only, portrait only, iOS 15 or later
