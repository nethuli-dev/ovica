# OVICA – MASTER PROJECT SPECIFICATION

This is the source of truth for Ovica's vision, architecture and
progress. Sections 1 to 5 and 7 to 12 mostly describe the goal. Section
6 and "Current Design System" in section 7 describe what exists today,
and section 13 tracks progress.

## 1. Product Overview

Product Name: Ovica
Product Type: AI-powered wellness companion
Initial Platform: iOS
Mobile Framework: Flutter
Primary Language: Dart

Ovica aims to help people manage their daily wellness routines
and understand personal patterns associated with menstrual
cycles, symptoms, medication, lifestyle and other tracked data.

The application must provide useful tracking tools, meaningful
analytics and responsible AI-generated wellness summaries.

Ovica is not a medical diagnostic or treatment application.

## 2. Target Users

Adults who want to track menstrual cycles, symptoms, medication
and lifestyle habits while gaining a better understanding of
their personal wellness patterns.

The initial release will focus on adult users.

## 3. Core Features

This section describes the planned product, not what is built today.
See section 13 for the current status.

### Authentication
- Email and password registration
- Login and logout
- Password recovery
- Google authentication
- Optional biometric app access

### Onboarding
- Welcome experience
- User profile setup
- Wellness goals
- Cycle information
- Medication preferences
- Notification permissions
- Privacy and consent information

### Dashboard
- Current cycle day
- Estimated next period
- Daily wellness overview
- Medication reminders
- Water intake
- Sleep summary
- Mood
- Activity
- Personalized insights

### Menstrual Cycle Tracking
- Period calendar
- Period start and end dates
- Flow tracking
- Cycle history
- Cycle length
- Period predictions
- Irregular cycle support
- Symptom association

Ovulation estimates must be clearly presented as estimates,
not medically confirmed information.

### Symptom Tracking
- Symptom selection
- Symptom severity
- Date and time
- Notes
- Historical symptom patterns

### Medication Management
- Medication records
- Dosage and schedule entered by the user
- Reminder notifications
- Adherence tracking
- Medication history

Ovica must not independently recommend medication or change
prescribed dosages.

### Lifestyle Tracking
- Water intake
- Sleep duration and quality
- Mood journal
- Weight
- Body measurements
- Physical activity
- Nutrition and meal records

### Analytics
- Cycle trends
- Symptom trends
- Lifestyle trends
- Medication adherence
- Historical comparisons
- Visual charts

### AI Wellness Assistant
- Weekly wellness summaries
- Pattern observations based on available user data
- Personalized habit suggestions
- Natural language explanations
- Clear uncertainty and limitations

AI must not diagnose conditions, prescribe treatment,
invent missing data or present correlations as causation.

AI requests must be handled through a secure backend.
API keys must never be embedded in the Flutter application.

### Reports
- PDF wellness reports
- Selected date ranges
- Cycle summaries
- Symptom summaries
- Lifestyle summaries
- User-controlled export

### Notifications
- Period reminders
- Medication reminders
- Habit reminders
- User-configurable notification preferences

### Settings
- Profile management
- Notification preferences
- Privacy controls
- Data export
- Account deletion
- Theme selection
- Help and information

## 4. MVP Scope

The first release should prioritize:

1. Authentication
2. Onboarding
3. Dashboard
4. Period tracking
5. Symptom tracking
6. Medication tracking
7. Water tracking
8. Sleep tracking
9. Mood tracking
10. Weight tracking
11. Analytics
12. AI wellness summaries
13. PDF reports
14. Notifications
15. Settings and privacy controls

Advanced features such as wearable integrations, community
features and doctor dashboards are future enhancements.

## 5. Technical Architecture Direction

### Mobile
- Flutter and Dart
- Feature-based organization
- Clean Architecture principles
- MVVM / repository pattern
- Riverpod for state management

### Local Database
- SQLite
- Drift ORM
- Offline-first data access

### Cloud Services
- Firebase Authentication
- Cloud Firestore
- Firebase Cloud Messaging
- Firebase Storage when required

### AI Backend
- Python
- FastAPI
- Secure server-side AI provider integration

### Architecture Principles
- UI must not directly access database implementations.
- Features should communicate through defined abstractions.
- Business logic must be separated from presentation.
- Data access must use repositories.
- Network and database operations must handle failures.
- Sensitive information must be protected.
- Synchronization must account for offline changes.

These are architectural decisions to validate during implementation,
not permission to add unnecessary dependencies immediately.

Of these, only Flutter, feature-based organization and Riverpod setup
are in place. The database, cloud services and AI backend are planned.

## 6. Flutter Structure

### Current Structure

These files exist today:

```
mobile/lib/
  main.dart
  core/
    router/
      app_router.dart
      app_routes.dart
    theme/
      app_colors.dart
      app_spacing.dart
      app_theme.dart
  features/
    onboarding/presentation/welcome_screen.dart
    navigation/presentation/main_navigation_screen.dart
    home/presentation/home_screen.dart
    cycle/presentation/cycle_screen.dart
    track/presentation/track_screen.dart
    insights/presentation/insights_screen.dart
    profile/presentation/profile_screen.dart

mobile/test/
  widget_test.dart
  core/theme/app_theme_test.dart
  features/navigation/main_navigation_test.dart
```

### Main Feature Areas

The app has five main areas, each a tab in the bottom navigation
bar. The table describes what each area is for. Today, each one is a
placeholder screen with only a title and a short description.

| Area | Folder | Purpose |
|---|---|---|
| Home | `features/home/` | Daily wellness overview (the Dashboard in section 3) |
| Cycle | `features/cycle/` | Period calendar and cycle history |
| Track | `features/track/` | Starting point for logging symptoms, sleep, mood and other habits |
| Insights | `features/insights/` | Trends from the user's own entries (Analytics in section 3) |
| Profile | `features/profile/` | Settings and privacy controls (Settings in section 3) |

### Routes

`core/router/app_routes.dart` defines the path of every main screen in
the `AppRoutes` class. Use these constants instead of typing paths by
hand. `core/router/app_router.dart` connects each path to its screen.

| Constant | Path |
|---|---|
| `AppRoutes.welcome` | `/welcome` |
| `AppRoutes.home` | `/home` |
| `AppRoutes.cycle` | `/cycle` |
| `AppRoutes.track` | `/track` |
| `AppRoutes.insights` | `/insights` |
| `AppRoutes.profile` | `/profile` |

### Navigation

- `createAppRouter()` in `app_router.dart` builds the GoRouter. The root
  widget, `OvicaApp`, creates it once and keeps it, so rebuilding the
  app does not lose the user's place.
- The app always opens on `/welcome`, which has no navigation bar.
- The five tabs are branches of one `StatefulShellRoute.indexedStack`.
  `MainNavigationScreen` shows the current tab with a `NavigationBar`
  below it.
- Each tab has its own history and stays in memory, so switching tabs
  keeps the user's place. This is not saved when the app closes.
- Tapping the current tab returns to its first screen.
- The branches in `app_router.dart` and the destinations in
  `main_navigation_screen.dart` are matched by position. Keep them in
  the same order.

### Welcome Screen

- "Get Started" opens Home and replaces the welcome screen, so the user
  cannot go back to it. It does not collect any information.
- "I already have an account" shows the SnackBar message "Sign-in is
  coming soon!". There is no sign-in yet.
- The message floats above the buttons for 8 seconds, or until the user
  opens Home. It is labelled so that VoiceOver can announce it.
- The welcome screen appears on every launch until onboarding is built.

### State Management

Riverpod is initialized: `main.dart` wraps the app in a single
`ProviderScope`. No application-level state providers exist yet.

### Main Dependencies

| Package | Version | Purpose |
|---|---|---|
| `material_ui` | `^1.14.0` | Material widgets and theming |
| `go_router` | `18.2.1` | Navigation |
| `flutter_riverpod` | `3.5.0` | State management (initialized, no providers yet) |

Import Material widgets from `package:material_ui/material_ui.dart`,
not `package:flutter/material.dart`.

### iOS Configuration

- Minimum deployment target: iOS 15.0
- iPhone only, portrait only
- Bundle identifier: `com.ovica.wellness` (do not change)

### Planned Folders

Add these when they are needed:

```
mobile/lib/
  core/
    constants/
    errors/
    utils/
  shared/
    widgets/
    services/
  features/
    authentication/
    symptoms/
    medication/
    water/
    sleep/
    mood/
    weight/
    nutrition/
    activity/
    ai_assistant/
    reports/
    notifications/
```

Each feature can contain:
- data/
- domain/
- presentation/

Create these folders progressively as features are implemented.
Do not create unnecessary empty files.

## 7. Design Direction

The visual identity should feel:
- Premium
- Calm
- Feminine without being childish
- Modern
- Supportive
- Trustworthy

Initial palette direction:
- Soft lavender
- Lilac
- Sage green
- Warm white
- Soft blush
- Neutral dark text

The application should support:
- Light mode
- Dark mode
- Responsive layouts
- Accessible typography
- Consistent spacing
- Reusable components
- Smooth and restrained animations

The current colours, spacing and text styles are defined in code, as
described below.

### Current Design System

The files in `core/theme/` define the app's visual style:

- `app_colors.dart`: the palette, and the light and dark colour schemes.
- `app_spacing.dart`: standard spacing and corner shapes.
- `app_theme.dart`: text styles, and button, card and input styles. One
  function builds both themes, so they differ only in colour.

The app follows the iPhone's light or dark setting, and the status bar
icons adapt to match. There is no theme setting inside the app yet, and
no shared widgets have been created.

## 8. Security and Privacy

- Protect sensitive wellness information.
- Apply appropriate authentication and authorization.
- Never commit credentials or API keys.
- Use secure storage for sensitive local credentials.
- Apply appropriate encryption in transit and at rest.
- Obtain clear consent for data collection and AI processing.
- Provide data export and account deletion capabilities.
- Avoid unnecessary collection of personal information.
- Restrict access to user-specific records.
- Clearly explain AI limitations.

## 9. Testing Requirements

- Unit tests for business logic
- Widget tests for UI
- Integration tests for important user flows
- Repository and database tests
- Authentication and authorization tests
- Offline functionality tests
- Error-handling tests

Do not consider a feature complete until it has been tested.

## 10. Development Rules for AI Coding Agents

1. Inspect existing code before modifying it.
2. Explain the proposed implementation before major changes.
3. Follow the established architecture.
4. Avoid unnecessary dependencies.
5. Do not overwrite working features without approval.
6. Never hardcode secrets or credentials.
7. Write tests for new business logic.
8. Run relevant tests after implementation.
9. Report changed files and explain important decisions.
10. Do not claim a feature works without verification.
11. Ask before making destructive changes.
12. Keep documentation updated.
13. Prefer small, reviewable changes.
14. Explain unfamiliar Flutter and Dart concepts to the developer.

## 11. Development Workflow

For every feature:

1. Understand the requirements.
2. Plan the implementation.
3. Explain relevant concepts.
4. Implement a small, focused change.
5. Review the generated code.
6. Run formatting and static analysis.
7. Run relevant tests.
8. Test on the iOS simulator.
9. Fix issues before proceeding.
10. Commit the verified work to Git.

## 12. Long-Term Vision

After a reliable MVP:
- HealthKit and wearable integration
- Advanced analytics
- Expanded AI capabilities
- Multilingual support
- Community features
- Healthcare professional collaboration

All future features must preserve the product's privacy,
security and responsible wellness principles.

## 13. Development Status

| Milestone | Status |
|---|---|
| M0 – Application Foundation | Completed |
| M1.1 – Migration to `material_ui` | Completed |
| M1.2 – Design System | Completed |
| M1.3 – Main Navigation | Completed |

Implemented in M1.3 (details in section 6):
- GoRouter navigation between the welcome screen and the main tabs
- A bottom navigation bar with five tabs that keep their state
- Placeholder screens for Home, Cycle, Track, Insights and Profile
- Welcome screen actions: "Get Started" and the sign-in message
- Riverpod initialization through `ProviderScope`
- Widget tests for the welcome screen and navigation

Planned, not implemented yet:
- Authentication and user accounts
- Onboarding data collection and consent
- Local database (SQLite and Drift) and any saved data
- Backend and cloud services (Firebase and FastAPI)
- Cycle tracking and period predictions
- Symptom, medication and lifestyle tracking
- Real dashboard content, analytics and charts
- AI wellness features
- PDF reports and data export
- Notifications and reminders
- Settings, privacy controls, account deletion and theme selection

The app does not collect, store or send any wellness data yet.

### Known Limitations

- The iOS launch screen is white, so it flashes briefly in dark mode.
- On a 320-point-wide iPhone with the largest text, "Get Started" wraps
  and its rounded corners clip some letters.
- Flutter limits tab labels to 1.3 times their normal size so that they
  fit in the bar. All other text grows fully.
- VoiceOver labels are tested automatically, but have not been checked
  on a real iPhone.

### Roadmap

This is the proposed order, not a commitment. The developer approves a
plan before each milestone starts. Local features come before accounts,
so this differs from the order of the list in section 4.

| Milestone | Planned scope |
|---|---|
| M1.4 | To be agreed |
| M1.5 | System, Light and Dark theme choice, using Riverpod |
| M1.6 | Accessibility check, dark launch screen and documentation |
| M2 | Encrypted local database and water tracking |
| M3 | Cycle tracking and predictions |
| M4 | Symptom, sleep, mood and weight tracking |
| M5 | Onboarding, consent and dashboard |
| M6 | Medication and reminders |
| M7 | Analytics |
| M8 | PDF reports, data export and deletion |
| M9 | Authentication and account deletion |
| M10 | Cloud sync |
| M11 | Backend and AI wellness summaries |
| M12 | Remaining settings and release checks |
