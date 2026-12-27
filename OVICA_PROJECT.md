# OVICA – MASTER PROJECT SPECIFICATION

This is the source of truth for Ovica's product, architecture and
progress.

**The MVP is planned, not built.** Only its first step, encrypted storage,
has been validated, and no screen uses it yet. To see what exists today,
read section 6 (except "Planned Folders"), "Current Design System" in
section 7, and "Completed" and "MVP-1a Result" in section 13. Everything
else describes the goal.

These labels are used for technical choices:

- **In use:** in the code and tested.
- **Approved:** agreed, but not built yet.
- **Proposed:** the current plan, to be confirmed by testing it.

## 1. Product Overview

Product Name: Ovica
Product Type: AI-powered PCOS wellness companion
Initial Platform: iOS
Mobile Framework: Flutter
Primary Languages: Dart (app), Python (planned backend)

Ovica helps users organise their menstrual cycle, symptoms and daily
wellness records, understand patterns in their recorded information, and
access evidence-grounded PCOS educational information.

Ovica is a wellness and educational companion, not a diagnostic or
treatment platform.

### Problem Statement

People managing PCOS-related wellness may need to organise different
symptoms, menstrual experiences and daily habits while finding
understandable and trustworthy educational information.

Their records can become fragmented. This makes it difficult to review
personal experiences, recognise patterns in recorded data and prepare
meaningful questions for healthcare professionals.

Ovica aims to address this through:

- Organised personal wellness records
- Transparent insights calculated from those records
- A responsible educational AI assistant

Ovica does not claim to treat PCOS or to improve clinical outcomes.

## 2. Target Users

Adults who want to organise their PCOS-related wellness information and
access general PCOS education. A PCOS diagnosis is not required, and
Ovica never suggests whether someone has PCOS.

Support for teenagers is outside the MVP.

## 3. Product Experience and Features

### Core User Journey

1. Complete onboarding and set up a profile.
2. Record menstrual periods and cycle history.
3. Record symptoms and their severity.
4. Record daily wellness: mood, sleep, water and notes.
5. Review personal wellness history.
6. Understand simple insights calculated from actual records.
7. Ask the Ovica AI educational assistant questions.
8. Review the sources that support its answers.
9. Prepare questions for healthcare appointments, using personal records.
10. Manage profile, privacy and personal data.

### Feature Catalogue

The complete planned product, with the release each part belongs to.
Section 4 defines the MVP in detail, and section 12 the later releases.

| Area | MVP | Later |
|---|---|---|
| Onboarding | Welcome, adult confirmation, privacy notice, profile setup, cycle information | Wellness goals (1.5), medication and notification preferences (1.5) |
| Dashboard | Current cycle day, today's log, link to Ask Ovica | Estimated next period, medication reminders, activity (1.5) |
| Cycle tracking | Period start and end dates, history, different recorded cycle lengths | Calendar view, flow, period estimates (1.5) |
| Symptoms | Selection, severity, date, history | Time of day, links to cycle phases (1.5) |
| Daily wellness | Mood, sleep duration, water, notes | Sleep quality, weight, body measurements, activity, nutrition (1.5) |
| Medication | None | Records entered by the user, reminders, adherence and history (1.5) |
| Analytics | Cycle lengths, symptom, sleep and mood summaries, simple charts | Trends, historical comparisons, medication adherence (1.5) |
| AI | Ask Ovica educational chatbot with sources | Personal wellness summaries and habit suggestions (1.5), advanced retrieval (3.0) |
| Appointments | Review history, prepare and save questions | Improvements (1.5) |
| Reports | None | Export and PDF reports for chosen dates (1.5) |
| Notifications | None | Medication, period and habit reminders (1.5), advanced notifications (2.0) |
| Accounts | None | Email and Google sign-in, password recovery, account deletion, optional biometric access (2.0) |
| Settings | Profile, privacy information, deletion of all data, help and information | Theme choice, data export (1.5), expanded privacy controls (2.0) |

### Product Rules

These apply to every release:

- Estimates, such as a next period or ovulation date, must be labelled as
  estimates and never presented as medically confirmed.
- Ovica must not recommend medication or change a prescribed dose.
- Insights must come from the user's own entries. Ovica must not invent
  missing data or present a correlation as a cause.

## 4. MVP Scope

The MVP is a 24-hour sprint to build a working, demonstrable product. It
is not a public release. **Nothing in this section is built yet unless
section 13 says so.**

### Flutter Application

- Keep the existing design system, GoRouter, Riverpod and five tabs
- Onboarding and profile setup
- Home dashboard
- Cycle tracking with add, edit and delete
- Symptom tracking with severity
- Daily wellness logging: mood, sleep, water and notes
- Personal wellness history
- Insights
- Ask Ovica chatbot, opened from Home
- Lightweight healthcare appointment preparation
- Profile and settings, including deletion of all personal data

### Screen Access

The five tabs stay as they are. These screens open from within them:

| Screen | Opens from |
|---|---|
| Personal wellness history | Insights |
| Appointment preparation | Home and the history screen |
| Ask Ovica | Home |

### Local Data

- Personal health records stay on the device.
- Use encrypted SQLite with Drift, with the encryption key in the iOS
  Keychain. MVP-1a validated this on the simulator (section 13).
- Do not store real records until finding H1 in section 13 is resolved.
- Never fall back silently to unencrypted storage. If encryption fails,
  stop and agree on another approach.

### Backend

- Python and FastAPI, running locally for the MVP demonstration
- PostgreSQL for educational content and source information only
- Input validation, rate limiting, error handling and API documentation
- No personal health records in PostgreSQL

### AI

- Real LLM calls, made only through the backend
- A curated PCOS educational knowledge base
- Answers grounded in retrieved content, with source references
- Safety boundaries (section 8)
- A privacy notice, and consent before the first chat message is sent
- An AI evaluation dataset, with documented results

### Analytics

- Recorded cycle lengths
- Symptom frequency and severity summaries
- Sleep and mood summaries
- Clear date-based calculations that can be explained to the user
- A clear message when there is not enough data
- No invented health information or unsupported medical predictions

### Different Cycle Lengths

A cycle length is the calendar-day difference between the start date of
one recorded period and the start date of the next recorded period. For
example, periods that started on 1 March and 31 March give a cycle length
of 30 days.

- The MVP accepts cycles of different lengths and displays the lengths
  already recorded.
- Ovica must not diagnose irregular menstruation, or automatically
  classify a user's cycle as regular, irregular, normal or abnormal.
- Period predictions are not part of the MVP.

### Current Cycle Day

The cycle day counts from the first day of the most recent recorded
period. That first day is day 1:

```text
cycle day = today's date - latest period start date + 1
```

For example, a period that started on 1 March makes 5 March day 5.

- Count calendar dates in the phone's time zone, not 24-hour blocks.
- Keep counting until a new period start is recorded. Cycles can be long
  or irregular, so Ovica does not reset the count or guess a new cycle.
- Show it as "since your last recorded period", because a period may not
  have been recorded.
- Recalculate it when a period is added, edited or deleted.

The cycle day is **unavailable** when no period start date up to today is
recorded. A start date in the future is not accepted. When it is
unavailable, Home invites the user to add a period. It never shows a
guess based on a typical cycle length.

### Appointment Preparation

- Review recorded history
- Write and save questions for healthcare professionals
- Records and saved questions are never sent to the chatbot automatically

### Quality

- Flutter unit and widget tests, and backend pytest tests
- AI response evaluation
- Error and loading states
- Accessibility, light mode and dark mode checks
- A professional README and architecture documentation

### Not in the MVP

Accounts, cloud sync, public deployment, a calendar view, medication,
reminders, weight, nutrition, activity, exports, PDF reports, HealthKit
and custom machine learning models. Section 12 says when they are
planned.

The calendar view, and medication logging and reminders, are planned for
Ovica 1.5.

## 5. Technical Architecture

### Overview

```text
iPhone app (Flutter)
  Screens (presentation)
    -> Riverpod providers (state)
      -> Repositories and business logic
        -> Encrypted local database: personal health records
        -> Backend API client: chat text and educational topics only

Backend (FastAPI)
  Routes, validation, rate limiting and error handling
    -> Knowledge retrieval -> PostgreSQL: articles and sources
    -> AI service          -> External AI provider
```

The two data paths are separate by design. The backend has no endpoint
that accepts health records.

### Mobile

- Feature-based organization, with presentation, business logic and data
  access kept separate
- Riverpod for state management and GoRouter for navigation
- Repositories for all data access
- Insights calculated on the device by plain Dart code that can be tested
  without a screen

### Backend

- FastAPI routes that validate every request
- An AI service that is the only code allowed to call the AI provider
- Knowledge retrieval that finds relevant article sections before the AI
  is called
- PostgreSQL for articles, article sections, sources and anonymous usage
  counts. Ovica is designed not to store or log chat text on the
  backend. The AI provider has its own policies (section 8).

### Proposed API

| Endpoint | Purpose |
|---|---|
| `GET /v1/health` | Report server and database availability separately |
| `GET /v1/topics` | List the educational articles |
| `GET /v1/topics/{slug}` | Return one article and its sources |
| `POST /v1/chat` | Answer an educational question, with sources |

The health endpoint has one field for each part, so that a database
problem is not mistaken for a stopped server:

| Situation | Result |
|---|---|
| Server and database available | `{"server": "ok", "database": "ok"}` |
| Server available, database not | `{"server": "ok", "database": "unavailable"}` |
| Server not available | No response, which the app treats as offline |

Both responses use status 200, because the server itself answered. The
endpoint must not reveal connection details or error messages.

### AI Request Flow (Proposed)

1. The user accepts the chat privacy notice.
2. The app sends the typed message and only the minimum chat history
   (section 8). It never attaches health records.
3. The backend checks the length, the rate limit and wording that may be
   urgent. Matching messages get a fixed safety reply without AI. This
   check is imperfect (section 8).
4. The backend finds relevant sections in the knowledge base.
5. The AI provider answers from those sections and the safety rules.
6. The app shows the answer and its sources, or a clear error message.

### Technology Decisions

| Choice | Status | Notes |
|---|---|---|
| Flutter, `material_ui`, GoRouter | In use | Versions are in section 6 |
| Riverpod | In use | Set up, with no state providers yet |
| Health records only on the device | Approved | Replaces cloud storage for the MVP |
| Python and FastAPI | Approved | Backend folder is still empty |
| PostgreSQL for educational content | Approved | No health records |
| Drift with SQLite3MultipleCiphers (encrypted SQLite) | In use | Tested on the simulator only. No screen uses it yet |
| Encryption key in the iOS Keychain | In use | Tested on the simulator only. No screen uses it yet |
| PostgreSQL full-text search for retrieval | Proposed | Semantic search is planned for 3.0 |
| Claude API as the AI provider | Proposed | Access is not set up, and the model is not chosen |
| Firebase | Not in the MVP | Earlier plan. Review it with the other options for 2.0 |

A proposed choice is not permission to add its packages. Explain each new
dependency and get approval first.

### Architecture Principles

- UI must not directly access database implementations.
- Features should communicate through defined abstractions.
- Business logic must be separated from presentation.
- Data access must use repositories.
- Network and database operations must handle failures.
- Tracking and insights must work without the backend.
- Sensitive information must be protected.
- Synchronization, when added, must account for offline changes.

## 6. Flutter Structure

### Current Structure

These files exist today:

```
mobile/lib/
  main.dart
  core/
    database/
      database_key_store.dart
      encrypted_database.dart
      storage_exception.dart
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
  core/database/
    encrypted_database_test.dart
    keychain_key_store_test.dart
    test_records_database.dart
  core/theme/app_theme_test.dart
  features/navigation/main_navigation_test.dart

mobile/integration_test/
  storage_test.dart

mobile/tool/
  storage_check.dart
```

`storage_test.dart` runs on the iOS simulator with the real Keychain.
`storage_check.dart` is a separate demonstration app that saves only test
text. Normal Ovica builds do not include it.

### Main Feature Areas

The app has five main areas, each a tab in the bottom navigation
bar. The table describes what each area is for. Today, each one is a
placeholder screen with only a title and a short description.

| Area | Folder | Purpose |
|---|---|---|
| Home | `features/home/` | Daily wellness overview (the Dashboard in section 3) |
| Cycle | `features/cycle/` | Recorded periods and cycle history |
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

### Encrypted Storage

The files in `core/database/` open an encrypted database. MVP-1a validated
them, but no screen uses them yet, and there are no health record tables.

- **Encryption:** Drift works with SQLite3MultipleCiphers, a version of
  SQLite that can encrypt. The `hooks` setting in `pubspec.yaml` selects
  it. Do not remove that setting.
- **Key:** 256 bits from the operating system's secure random generator,
  kept in the iOS Keychain as `unlocked_this_device`. It can be read only
  while the iPhone is unlocked, is not moved to another device and is not
  synchronised through iCloud.
- **Fails closed:** if anything is unsafe, `openEncryptedDatabase()` throws
  a `StorageException` and opens nothing. It never falls back to plain
  text, and never replaces a missing key when a database file exists.
- **Every connection is checked:** the temporary connection that verifies
  the file and Drift's background connection each confirm that encryption
  is available, apply the key and read from the database before any other
  use.
- **Errors:** a `StorageException` leaves out the original error, which
  could contain the key.
- **Opening at the same time:** calls that overlap share one preparation,
  so a first launch cannot create two competing keys. A failure reaches
  every caller, and a later call can try again. Each call still gets its
  own connection.

Section 13 lists what was tested and the security findings that are still
open.

### Main Dependencies

| Package | Version | Purpose |
|---|---|---|
| `material_ui` | `^1.14.0` | Material widgets and theming |
| `go_router` | `18.2.1` | Navigation |
| `flutter_riverpod` | `3.5.0` | State management (initialized, no providers yet) |
| `drift` | `2.36.0` | Database access |
| `sqlite3` | `3.9.4` | SQLite, set up to use SQLite3MultipleCiphers |
| `flutter_secure_storage` | `11.2.0` | Keeps the encryption key in the iOS Keychain |
| `path_provider` | `2.1.7` | Finds the app's private folder |

For development, `integration_test` (part of the Flutter SDK) runs tests
inside the app on the simulator.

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
    symptoms/
    daily_log/
    history/
    ai_assistant/
    appointments/
```

Later releases may add `authentication/`, `medication/`, `weight/`,
`nutrition/`, `activity/`, `reports/` and `notifications/`.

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

## 8. Privacy, Security and Responsible AI

These are requirements. Until section 13 lists a protection as completed,
do not describe it as working. Encrypted storage has been validated on the
simulator only, and has open security findings (section 13).

### Personal Data

- Health records are local-first: in the MVP they stay on the device.
- Encrypt stored health records. Do not keep them in plain preferences.
- Create the encryption key on the device and keep it in the iOS
  Keychain. Never put it in code, logs or Git.
- Never run `PRAGMA rekey` with an empty key, or `ATTACH` with an empty
  key. Both can write an unencrypted file.
- "Delete all my data" must remove the records and the encryption key.
- Avoid unnecessary collection of personal information.
- Obtain clear consent for data collection and AI processing.
- Encrypt network traffic before the backend is used beyond local
  development.
- Provide data export before a public release.
- When accounts are added, use appropriate authentication and
  authorization, provide account deletion, and restrict each user to
  their own records.

### Secrets

- Never commit credentials or API keys.
- AI provider keys stay on the backend and never appear in Flutter.

### AI Privacy

- Show a privacy notice and get consent before the first chat message.
- The notice must explain that messages go to an external AI provider,
  that the provider's own data retention policy applies, and that users
  should not type personal or medical details.
- Never attach health records, notes or saved questions to an AI request.
- Send only the minimum chat history needed to understand a follow-up
  question. The proposed limit is the last two questions and answers from
  the current chat. The app applies the limit and the backend enforces it.
- Never send messages from an earlier chat. Starting a new chat clears
  the history.
- Any future AI feature that uses personal records needs its own consent
  and privacy design first.

### AI Data Retention

Ovica and the AI provider handle chat text separately:

- **Ovica:** the backend is designed not to store or log chat text. This
  must be tested before it is described as working.
- **AI provider:** its own policies decide whether it keeps messages, for
  how long and how they are deleted. Ovica does not control this.

Check the provider's current retention policy, for the exact service and
model, before selecting and integrating it. Record the source and the
date checked. Do not claim that a provider deletes or does not keep
messages unless its official documentation says so.

### AI Safety

The assistant gives general education. It must:

- Not diagnose, or say whether someone has or may have PCOS
- Not prescribe, recommend a treatment or give dosage instructions
- Not interpret medical test results
- Direct urgent concerns to emergency or professional help
- Base answers on the knowledge base, and say when it has no answer
- Show its sources and explain its limitations

Safety checks reduce risk but cannot catch every case. Record failures
found during evaluation instead of hiding them.

### Urgent Messages

Automated detection of urgent messages is imperfect. It can miss a real
emergency, and it can react to a message that is not urgent.

- It is not an emergency diagnosis, triage or a monitoring service.
- The safety reply must not say that the user is, or is not, having an
  emergency. It suggests contacting local emergency services or a
  healthcare professional.
- A normal answer must never be presented as a sign that all is well.
- The chat screen always says that Ovica cannot help in an emergency,
  whether or not a message was detected as urgent.

### Educational Content

- Every article names its sources and the date it was written.
- Write articles in original words, and respect each source's licence.
- State clearly that the content has not been reviewed by a clinician,
  unless that has happened.

### Demo Data

- Never put real health records in Git, screenshots or videos.
- Synthetic records are allowed only as clearly labelled demo data. Keep
  them separate from a user's own records.

### Claims

Do not claim production readiness, regulatory compliance, medical
accuracy, diagnosis or treatment.

## 9. Testing Requirements

- Unit tests for business logic, including every insight calculation
- Widget tests for UI, including loading, error and empty states
- Repository and database tests, including encryption and deletion
- Integration tests for important user flows
- Tests that tracking works without the backend
- Backend pytest tests for endpoints, retrieval, validation, limits,
  safety replies and AI provider failures
- Tests that health records are never sent and chat text is never stored
- Authentication and authorization tests, when accounts are added

Automated tests use a fake AI provider, so that they are free and give
the same result each time.

### AI Evaluation

Real AI answers are checked separately, using a fixed set of questions
that includes unsafe requests and topics outside the knowledge base.
Check whether each answer is supported by its sources and keeps to the
safety rules. Document the results, the model, the date and any failures.

Do not consider a feature complete until it has been tested.

## 10. Development Rules for AI Coding Agents

1. Inspect existing code before modifying it.
2. Explain the proposed implementation before major changes.
3. Follow the established architecture.
4. Avoid unnecessary dependencies.
5. Do not overwrite working features without approval.
6. Never hardcode secrets or credentials.
7. Write tests for new business logic.
8. Run relevant tests after implementation, and analyse the results.
9. Report changed files and explain important decisions.
10. Do not claim a feature works without verification, or describe an
    incomplete feature as implemented.
11. Ask before making destructive changes.
12. Keep documentation updated.
13. Prefer small, reviewable changes.
14. Explain technical decisions, and unfamiliar Flutter, Dart and Python
    concepts, in beginner-friendly language.
15. Never commit or push without explicit approval.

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
10. Review the complete diff.
11. Commit the verified work to Git, once the developer approves it.

The sprint is short, but these steps still apply to each milestone.

## 12. Future Roadmap

These releases are plans, not commitments.

### Ovica 1.5 – Personalisation

- Calendar view for cycle tracking
- Goals and achievements
- Medication logging and reminders
- Period reminders and habit reminders
- Nutrition and fitness tracking, including activity, weight and body
  measurements
- More advanced analytics, including clearly labelled period estimates
- Personal wellness summaries and personalised habit suggestions
- Appointment preparation improvements
- Data export, including PDF reports
- Theme choice inside the app: System, Light or Dark

### Ovica 2.0 – Connected Platform

- Secure authentication
- Cloud synchronisation
- Public backend deployment
- Multi-device access
- Advanced notifications
- Expanded privacy controls

### Ovica 3.0 – Advanced AI and Ecosystem

- Evaluated, non-diagnostic machine learning components
- Embedding-based semantic retrieval
- Advanced retrieval-augmented generation (RAG)
- HealthKit integration
- Clinician-supported workflows, subject to appropriate review

### Longer-Term Ideas

Not assigned to a release: other wearables, multilingual support and
community features.

All future features must preserve the product's privacy, security and
responsible wellness principles.

## 13. Development Status

### Completed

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

Planned, not implemented yet: everything in section 4 (MVP scope) that is
not listed above or under "MVP-1a Result", and everything in section 12.

The app does not collect, store or send any wellness data yet.

### MVP-1a Result

MVP-1a (encrypted storage validation) is **accepted as validated on the
iOS simulator**. It is not production-ready: a release build has not been
run on a physical iPhone, and security findings are still open. Section 6
describes how the storage works.

| Check | Result |
|---|---|
| Flutter tests | 75 of 75 passed, including 20 for storage |
| Integration tests on the iOS simulator, with its Keychain | 4 of 4 passed |
| Records after an app restart, using the demonstration app | Still readable |
| Release build on a physical iPhone | **Pending** |

As a further check, 18 protections were broken on purpose, one at a time,
in a separate copy of the code:

- The automated tests detected 17 of them.
- The 18th, clearing a failed attempt so that the next one can succeed,
  made the test run hang instead of reporting a failure. Running only the
  retry test then confirmed that it fails without this protection.

### Storage Security Findings

These come from the MVP-1a security review. There were no critical
findings.

**Still open:**

| ID | Severity | Finding | Handling |
|---|---|---|---|
| H1 | High | The database is not excluded from backups, but its key never leaves the iPhone. A backup restored to another iPhone could contain records that cannot be opened | **Blocks MVP-4 from storing real user wellness data.** Exclude the database from backups, and tell users that records stay on this iPhone |
| M1 | Medium | Encryption, the Keychain and a locked iPhone have not been checked in a release build on a physical iPhone | Pending. Needs a physical iPhone |
| M3 | Medium | If the database is missing but the key remains, a new empty database opens without a warning. Reinstalling the app looks the same | Not implemented. Proposed for MVP-4: record that setup was completed, and warn the user if the database is missing |
| M4 | Medium | If the key is lost or damaged, Ovica correctly refuses to open the records, but the user has no way to continue | Not implemented. Proposed for MVP-4: an error screen with a confirmed "delete and start again" choice |
| L1 | Low | SQL added later could write an unencrypted file | No current code does this. Follow the rule in section 8 |
| L3 | Low | The automated leak test captures only text printed by Dart code | Accepted for now. A manual search of the full test output and the simulator log found no key or test record |
| L4 | Low | The demonstration app can be closed before it saves its record | Affects only the demonstration. Wait for "Records:" to appear before closing it |

**Fixed in MVP-1a:**

| ID | Severity | Finding | Correction |
|---|---|---|---|
| M2 | Medium | Opening the database twice at once on first launch could make it permanently unreadable | Calls that overlap share one preparation, with a test that forces the worst order |
| L2 | Low | The file header check and each connection's encryption check had no test of their own | Each now has a test |

M2 covers opening the database only. Two open connections could still get
in each other's way when writing, so MVP-4 should create one shared
database object for the whole app.

### Known Limitations

- The iOS launch screen is white, so it flashes briefly in dark mode.
- On a 320-point-wide iPhone with the largest text, "Get Started" wraps
  and its rounded corners clip some letters.
- On the same iPhone with the largest text and Bold Text, the page title
  "Insights" splits across two lines.
- Flutter limits tab labels to 1.3 times their normal size so that they
  fit in the bar. All other text grows fully.
- VoiceOver labels are tested automatically, but have not been checked
  on a real iPhone.

### MVP Milestones

This is the proposed order. The developer approves a plan before each
milestone starts, and reviews the result before the next one.

| Milestone | Scope | Status |
|---|---|---|
| MVP-1a | Encrypted storage validation | Accepted on the simulator. Physical iPhone release check pending |
| MVP-1b | AI provider access validation | Not started |
| MVP-2 | Backend, PostgreSQL, knowledge base and retrieval | Not started |
| MVP-3 | Chat endpoint, safety rules and backend tests | Not started |
| MVP-4 | Local database, repositories and cycle calculations | Not started |
| MVP-5 | Shared page layout, onboarding and profile | Not started |
| MVP-6 | Cycle, symptom and daily wellness logging, and history | Not started |
| MVP-7 | Home, Insights and Ask Ovica screens | Not started |
| MVP-8 | Appointment preparation, data deletion and demo data | Not started |
| MVP-9 | AI evaluation, accessibility checks, README and demo | Not started |

MVP-1a and MVP-1b do not depend on each other. Each is planned, checked
and reviewed separately, so a problem with one does not block the other.

**MVP-1a is complete when,** on the iOS simulator:
- A test record is still readable after the app restarts.
- The database file cannot be opened without the key or with a wrong key.
- The key is in the iOS Keychain, not in code, logs or plain preferences.
- A failure to open encrypted storage shows an error and never creates
  an unencrypted database.

**MVP-1b is complete when,** after the developer has checked the
provider's retention policy (section 8), chosen a provider and model, and
set up the credentials:
- One real request from Python on the development Mac succeeds, using
  only a general test question.
- Missing or invalid credentials give a clear error.
- No credential appears in Git, logs or the Flutter app.

#### Dependencies

MVP-1a and MVP-1b are foundational prerequisites, so they are not rows in
this table. It lists the later milestones and what each one needs,
including MVP-1a or MVP-1b where specified.

| Milestone | Needs | Why |
|---|---|---|
| MVP-2 | Nothing | The backend and knowledge base can begin before MVP-1b |
| MVP-3 | MVP-1b and MVP-2 | Real AI answers need provider access and retrieval |
| MVP-4 | MVP-1a, and finding H1 resolved before real user data is stored | The database depends on working encryption, and backups could restore records that cannot be opened |
| MVP-5 | MVP-4, for saving the profile only | The page layout and onboarding screens can begin earlier |
| MVP-6 | MVP-4 | Records and history need the database |
| MVP-7 | MVP-6 for Home and Insights, MVP-3 for Ask Ovica | The two parts can be built separately |
| MVP-8 | MVP-4, and MVP-6 for the link from history | Questions, deletion and demo data need the database |
| MVP-9 | MVP-3 for AI evaluation, the finished MVP for the rest | AI evaluation can begin once the chat endpoint works |

Real AI provider integration always requires MVP-1b, in any milestone.

### Earlier Roadmap

Before the MVP was agreed, the plan was M1.4 to M12. This is where that
work went:

| Earlier milestone | Now |
|---|---|
| M1.4 – Not agreed; shared components were proposed | MVP-5, only the components that screens need |
| M1.5 – Theme choice | Ovica 1.5 |
| M1.6 – Accessibility, dark launch screen, documentation | Accessibility and documentation in MVP-9; launch screen not scheduled |
| M2 – Encrypted database and water | MVP-1a, MVP-4 and MVP-6 |
| M3 – Cycle tracking and predictions | Tracking in the MVP; period estimates in Ovica 1.5 |
| M4 – Symptoms, sleep, mood and weight | MVP-6; weight in Ovica 1.5 |
| M5 – Onboarding, consent and dashboard | MVP-5 and MVP-7 |
| M6 – Medication and reminders | Ovica 1.5 |
| M7 – Analytics | MVP-7; advanced analytics in Ovica 1.5 |
| M8 – PDF reports, export and deletion | Deletion in MVP-8; the rest in Ovica 1.5 |
| M9 – Authentication and account deletion | Ovica 2.0 |
| M10 – Cloud sync | Ovica 2.0 |
| M11 – Backend and AI wellness summaries | Backend in MVP-2 and MVP-3; summaries in Ovica 1.5 |
| M12 – Remaining settings and release checks | Before a public release |

### Release Checklist

Do these before a public release. More items will be added as the release
is planned.

- [ ] Include the SQLite3MultipleCiphers copyright and MIT licence notice in
      the app, as its licence requires.
- [ ] Review Apple's encryption export-compliance requirements before any
      App Store release, because Ovica includes its own encryption library.

### Open Decisions

- Which AI provider and model to use, after checking data retention
- Which Git branch to use for each milestone after MVP-1a, which uses
  `feature/mvp-1a-encrypted-storage`
- How to exclude the database from backups (finding H1)

## 14. Internship Portfolio Objectives

Ovica is also a portfolio project for software engineering and AI/ML
internship applications. The finished MVP is intended to demonstrate the
skills below. Present a skill as demonstrated only once the matching work
is completed.

### Software Engineering

- Flutter and Dart
- Python and FastAPI
- REST API design
- Database modelling
- State management
- Architecture and separation of concerns
- Secure local persistence
- Automated testing
- Git and documentation
- Error handling and accessibility

### AI Engineering

- LLM integration
- Prompt engineering
- Retrieval-Augmented Generation (RAG) fundamentals
- Knowledge grounding
- AI safety
- Evaluation
- Python-based AI services

### What This Is Not

Ovica's MVP is LLM application engineering: it uses an existing model
through an API, and adds retrieval, safety rules and evaluation around
it. It does not train or fine-tune a machine learning model, and must not
be described as if it does.
