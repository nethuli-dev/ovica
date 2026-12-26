# Ovica mobile app

The Flutter application for Ovica, an AI-powered PCOS wellness companion.
Ovica is a wellness tracker, not a diagnostic or treatment tool.

## Current status

Milestone M0: the app opens on a welcome screen. Its buttons do not do
anything yet, and no data is collected or stored.

## Requirements

- macOS with Xcode and an iOS simulator
- Flutter stable with Dart 3.13.2 or later

## Run the app

From the repository root:

```sh
cd mobile
flutter pub get
open -a Simulator
flutter run
```

If several devices are listed, choose one with `flutter run -d <device-id>`.
While the app is running, press `r` for hot reload or `q` to quit.

## Check the code

```sh
dart format lib test
flutter analyze
flutter test
```

## Structure

```
lib/
  main.dart                  App entry point and root widget
  core/theme/                Colours and app-wide styling
  features/onboarding/       Welcome screen
test/                        Widget tests
ios/                         Native iOS project
```

Folders are added as features are built. See `../OVICA_PROJECT.md` for the
full specification and planned architecture.

## iOS configuration

- Display name: Ovica
- Bundle identifier: `com.ovica.wellness` (do not change)
- Orientation: portrait only on iPhone
