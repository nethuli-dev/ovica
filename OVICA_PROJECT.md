# OVICA – MASTER PROJECT SPECIFICATION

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

## 6. Suggested Flutter Structure

mobile/lib/
  core/
    constants/
    errors/
    routing/
    theme/
    utils/

  shared/
    widgets/
    services/

  features/
    authentication/
    onboarding/
    dashboard/
    cycle/
    symptoms/
    medication/
    water/
    sleep/
    mood/
    weight/
    nutrition/
    activity/
    analytics/
    ai_assistant/
    reports/
    notifications/
    settings/

  main.dart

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

Final design tokens will be documented separately.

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
