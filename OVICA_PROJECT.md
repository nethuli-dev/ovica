# OVICA – MASTER PROJECT SPECIFICATION

This is the source of truth for Ovica's product, architecture and
progress.

**Most of the MVP is planned, not built.** The app shows educational articles
from a local backend. Encrypted storage has been validated, but the app does
not use it yet. To see what exists today, read "Current Backend" in section 5,
section 6 (except "Planned Folders"), "Current Design System" in section 7, and
"Completed", "MVP-1a Result" and "MVP-2 Result" in section 13. Everything else
describes the goal.

These labels are used for technical choices:

- **In use:** in the code and tested.
- **Approved:** agreed, but not built yet.
- **Proposed:** the current plan, to be confirmed by testing it.

## 1. Product Overview

Product Name: Ovica
Product Type: AI-powered PCOS wellness companion
Initial Platform: iOS
Mobile Framework: Flutter
Primary Languages: Dart (app), Python (backend)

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
  Routes, validation, error handling and (planned) rate limiting
    -> Knowledge retrieval -> PostgreSQL: articles and sources
    -> AI service (planned) -> External AI provider
```

The two data paths are separate by design. The backend has no fields for
health records and refuses extra fields. It cannot stop someone from typing
personal details into a question, so the app must ask users not to.

Today, only the path to the backend is in use. The app sends it the name of a
topic or the words of an article search. Chat is not built.

### Mobile

- Feature-based organization, with presentation, business logic and data
  access kept separate
- Riverpod for state management and GoRouter for navigation
- Repositories for all data access
- Insights calculated on the device by plain Dart code that can be tested
  without a screen

### Backend

- FastAPI routes that validate every request
- An AI service that is the only code allowed to call the AI provider. The
  API does not use it yet
- Knowledge retrieval that finds relevant article sections before the AI
  is called
- PostgreSQL for articles, article sections and sources. Anonymous usage
  counts are planned. Ovica is designed not to store or log chat text on the
  backend. The AI provider has its own policies (section 8).

### Current Backend

```text
backend/
  ovica_api/            The web API. Never imports the AI provider
    main.py             Endpoints and error handling
    schemas.py          Request and response shapes
    knowledge.py        Content shapes, and the checks content must pass
    database.py         Safe connections, and errors without private details
    plan.py             Shows a plan, and checks its confirmation code
    repository.py       Reads content for the API. Never writes
    migrate.py          Runs the numbered files in migrations/ once each
    loader.py           Adds, updates and retires content. Never deletes
    retrieval.py        Chooses passages. Uses no database and no AI
    settings.py         Reads and checks the database address
    migrations/         SQL files that create the tables
    content/pcos.json   Where articles and sources are written
  ovica_ai/             AI provider access. The API does not use it yet
  scripts/              migrate_database.py, load_knowledge.py and
                        check_provider.py
  tests/
```

- **Content:** articles are written in `pcos.json`, so that changes can be
  reviewed in Git. `load_knowledge.py` checks them and copies them into
  PostgreSQL. The API reads only from PostgreSQL.
- **Loading never deletes a row.** New rows are added, and changed rows are
  updated. Rows that are not in the file, including any added by hand, are
  retired: they stay in the database, but the API hides them. An update
  replaces the old text in the database. Git keeps the old text only if that
  version of `pcos.json` was committed. Edits made directly in the database
  are overwritten, so change the file instead.
- **What the API hides:** a passage is hidden if it, its article, or any source
  that it currently uses is retired or permanently withdrawn. A retired *link*
  to a source is only ignored: the passage stays visible while it has another
  link. An article without visible passages is not listed.
- **Withdrawing content:** remove it from `pcos.json` and load the file. If a
  hidden passage would become visible again, for whatever reason, the load is
  refused until `--restore passages/ID` names it. Restoring an article or a
  source therefore also needs each of its hidden passages by name. An article
  can also be hidden only because all its passages are. If a new, moved or
  restored passage would show it again, `--restore articles/ID` is needed too.
- **Every content file must declare its withdrawals.** `pcos.json` needs a
  `"withdrawn"` list. If nothing is withdrawn, write `"withdrawn": []`. A file
  where it is missing, `null`, not a list, or has an ID in the wrong format is
  refused before the script connects to the database, with every option. An ID
  has at most 80 characters, and a date must be written as `2026-12-28`. The
  messages say where a problem is, but do not repeat what the file says there. A
  missing list is never read as an empty one, so older files without it cannot
  be loaded.
- **A key may appear only once in each JSON object.** Most JSON readers silently
  keep the last of two equal keys, so a second `"withdrawn": []`, perhaps left by
  a Git merge, could hide the real list. The whole file is refused if any object
  in it repeats a key. The message names the key and its place, such as
  `"text" in articles > item 1 > passages > item 3`, counting from 1. This check
  also comes before any database connection. It does not notice a key or an ID
  that a merge removed, so review changes to the file in Git as well.
- **Withdrawing an ID permanently:** also add it to the `"withdrawn"` list in the
  file, such as `"withdrawn": ["passages/some-id"]`. The database must already
  know the ID, so a misspelled one is refused. The database then remembers the
  withdrawal, and refuses any file, old or new, that uses the ID. Allowing it
  again needs both `--undo-withdrawal NAME` and `--restore NAME`. This memory
  belongs to one database.
- **Withdrawn IDs in a new database:** a new database knows no IDs, so it refuses
  a file whose `"withdrawn"` list names any. For its first load, add
  `--initialize-withdrawals`:

  ```bash
  .venv/bin/python scripts/load_knowledge.py --initialize-withdrawals
  .venv/bin/python scripts/load_knowledge.py --initialize-withdrawals --apply CODE
  ```

  The first command is the preview. It lists every ID that will be registered,
  and changes nothing. The second saves the IDs and the content together, or
  nothing. After that, load content without the option.
  - It works only while the content and withdrawal tables have no rows at all.
    Retired content and withdrawals that were undone count too. So it cannot
    add to, replace or clear an existing list.
  - It is refused if the `"withdrawn"` list is empty, because there is nothing
    to register. Load such a file without the option. An ID that is
    not in the right format, or that the file also uses, is refused as always.
  - **It cannot check that an ID is the right one.** Compare each ID in the
    preview with the withdrawals in your earlier database or in Git. A wrong ID
    leaves the right one unprotected, and the option cannot be used again to
    correct it.
  - **It cannot know that a list is out of date.** A file that says `[]`, or
    leaves out some IDs, could show withdrawn content in a new database. After
    that load, the option no longer works there. Always use the newest file for
    a first load, and never remove an ID from its list to make a load work.
  - Using such an ID again later needs `--undo-withdrawal NAME` and
    `--restore NAME`, as for any other. The old text was never in this database,
    so the loader cannot compare the wording. Check the meaning yourself.
- **An ID keeps its meaning for ever.** Text with a new meaning needs a new ID.
  A script cannot judge meaning, so it refuses any new wording until the
  developer confirms it with `--same-meaning NAME`.
- **A passage keeps its sources until someone checks new ones.** If a passage
  that the database already has would get, lose or swap a source, or name another
  section, the load is refused until `--sources-checked passages/ID` confirms that
  the sources support the text. Read them first: the script cannot. A source that
  the passage used before returns with `--restore passages/ID` instead. A new order
  needs no confirmation. Neither do changes to a source's date, attribution or
  condition name, which the preview shows.
- **Preview first:** both database scripts only show their plan, and end with
  the exact command that carries it out. For content, the plan shows every row
  that would change, with its text, and which passages readers would start or
  stop seeing. The command's `--apply CODE` works only for the same database and
  the same changes. After writing and before saving, the loader compares the
  result with the plan, and undoes everything if they differ. The code prevents
  mistakes. It is not a password: anyone with the same information can calculate
  it. Retiring more than a quarter of the content also needs `--many-retired`.
- **Saving:** a script saves everything or nothing. Only one of Ovica's scripts
  can change a database at a time, but other programs do not ask for that lock.
  If the connection fails during the final save, the script says that the
  result is not known. Run the preview again to see it.
- **Changing tables:** add a new numbered file to `migrations/`, such as
  `0003_add_topics.sql`. Never edit a file that has run. A file may only add
  tables, indexes, columns and constraints to `ovica_content`, with simple
  defaults. Other statements, such as `DROP`, `COMMIT` or `CREATE TABLE ... AS`,
  and function calls are refused before anything runs. So are gaps in the
  numbers and unexpected files. This check catches mistakes in our own files. It
  is not a complete barrier against harmful SQL, so review every file.
- **Tables changed by hand:** the scripts stop if columns, constraints, indexes,
  triggers, rewrite rules, views or row security in `ovica_content` are not as
  the migrations left them. They do not notice every change. Permissions,
  functions, comments and storage settings, for example, are not compared. A
  major PostgreSQL upgrade could also change the comparison, and stop them.
- **Safe connections:** the scripts and the API connect only to `127.0.0.1`,
  with a complete address. They refuse to connect if any `PG*` variable is set,
  because PostgreSQL's driver obeys them, and `PGHOSTADDR` can replace the
  server that an address names. After connecting, and before any other work,
  they check the database, the user and the server ID that the server reports.
  The server ID must match `OVICA_DATABASE_SERVER_ID`. If it is missing or
  different, nothing is read or changed.
- **If the API says "unavailable":** its replies never say why. The reason is in
  the terminal where the API runs, for example that the server ID is wrong, that
  nothing answered, or which columns of a stored row are not valid. It never
  includes passwords, addresses, questions or content. One invalid row makes all
  content unavailable, so that the problem is noticed.
- **What this does not prove:** `127.0.0.1` means that the connection starts at
  this Mac. An SSH tunnel or a container can pass it on to a server somewhere
  else. The server ID tells servers apart, but a copy of a server's data folder
  has the same ID. The server must use `scram-sha-256` passwords, so the password
  itself is not sent, and the server has to prove that it was set up with the
  same one. A public backend (Ovica 2.0) will need its own rules.
- **Tables:** `sources`, `articles`, `passages` and `passage_sources`, in
  their own `ovica_content` schema. `withdrawals` holds the permanently
  withdrawn IDs, and `schema_migrations` the migrations that have run. Each
  passage names at least one source
  and the section of the page it is based on.
- **Request flow:** `POST /v1/retrieve` checks the question, reads the
  passages from PostgreSQL, and picks up to three that share the most
  meaningful words. The question is never sent to the database.
- **Names:** PCOS, PMOS and their full forms find the same passages. Each
  source keeps the name that it uses.
- **Limits of retrieval:** a match means shared words. It does not mean that
  a passage answers the question or is medically correct.

To set it up once, you need Python 3.12 and PostgreSQL 16. From `backend/`,
create the Python environment and install the packages:

```bash
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]" -c constraints.txt
```

`pyproject.toml` fixes the versions of the packages that Ovica uses directly, and
`constraints.txt` those of the packages that these need. Without
`-c constraints.txt`, pip may choose newer versions. The list was made on an Apple
silicon Mac. It does not check downloads against known fingerprints.

#### Identify the server

`createuser` and `createdb` run before any of Ovica's own checks, so first make
sure which server they would change. They obey `PG*` variables, so this must
print nothing:

```bash
env | grep '^PG' | cut -d= -f1
```

Now ask the server what it is. This only reads. Replace `ADMIN` with your
PostgreSQL administrator, which is often `postgres` or your Mac user name, and
`5432` with the port of the server that you mean to use:

```bash
psql -X -h 127.0.0.1 -p 5432 -U ADMIN -d postgres <<'SQL'
\x on
BEGIN READ ONLY;
SELECT version(),
       current_setting('data_directory') AS data_directory,
       inet_server_addr() AS server_address,
       inet_server_port() AS server_port,
       current_setting('password_encryption') AS password_encryption,
       (SELECT system_identifier FROM pg_control_system()) AS server_id;
SELECT line_number, type, database, user_name, address, auth_method, error
FROM pg_hba_file_rules ORDER BY line_number;
SELECT rolname FROM pg_roles WHERE rolname = 'ovica';
SELECT datname FROM pg_database WHERE datname = 'ovica';
ROLLBACK;
SQL
```

| Result | Expected |
|---|---|
| `version` | PostgreSQL 16, the only version that Ovica is tested with |
| `data_directory` | A folder that you recognise, and that `ls -ld FOLDER` finds on this Mac. For Homebrew it is usually `/opt/homebrew/var/postgresql@16` |
| `server_address`, `server_port` | `127.0.0.1` and the port that you typed. Anything else means that something passes the connection on, such as a container |
| `password_encryption` | `scram-sha-256`. New passwords are stored this way |
| `auth_method` | `scram-sha-256` in the first rule that fits a `host` connection from `127.0.0.1`. PostgreSQL uses only the first rule that fits |
| `rolname`, `datname` | No rows. Otherwise, something called `ovica` already exists |

**If anything is unexpected, or you are not sure, stop here.** Nothing has been
changed. Do not run the next commands, and do not put the server ID in `.env`.
A wrong server usually means a wrong port. If the login rule is `trust` or
`md5`, Ovica will refuse to connect. The rules are in `pg_hba.conf`, in the data
folder. Changing them affects every program that uses the server, so first find
out what else does.

#### Create the database

Only if every result was as expected, use the same port and administrator:

```bash
createuser -h 127.0.0.1 -p 5432 -U ADMIN --pwprompt ovica
createdb -h 127.0.0.1 -p 5432 -U ADMIN --owner=ovica ovica
```

- `createuser` adds a login called `ovica` to the whole server. It asks for the
  new password twice, and then for the administrator's password.
- `createdb` adds an empty database called `ovica`, which that login owns. It
  asks for the administrator's password.
- If the name already exists, each stops with an error and changes nothing.

Then add both database settings to `.env`, as shown in `.env.example`:

- `OVICA_DATABASE_URL`: every part is required. A password of letters and digits
  is easiest. Other characters must be written as codes: `%40` for `@`, `%3A`
  for `:`, `%2F` for `/` and `%25` for `%`.
- `OVICA_DATABASE_SERVER_ID`: the `server_id` from the step above. If Ovica later
  says that the server is a different one, do not simply replace this number.
  Identify the server again first.

```bash
.venv/bin/python scripts/migrate_database.py   # Shows the plan and a command
.venv/bin/python scripts/migrate_database.py --apply CODE
.venv/bin/python scripts/load_knowledge.py     # Shows the plan and a command
.venv/bin/python scripts/load_knowledge.py --apply CODE
.venv/bin/uvicorn --factory ovica_api.main:create_app
```

If the `"withdrawn"` list in `pcos.json` names any IDs, the first load also needs
`--initialize-withdrawals`. Read "Withdrawn IDs in a new database" above first.

Check the `Target` line before you use a code. The API documentation is then at
`http://127.0.0.1:8000/docs`.

The tests (`.venv/bin/pytest`) start their own temporary PostgreSQL server, with
a random password. While they run, `PG*` variables are removed, connections made
through the `psycopg` package to any other server are refused, and Python cannot
open `.env`. These guards prevent mistakes in ordinary tests. They do not cover
other programs that a test starts, or code that goes around `psycopg`.

### API

| Endpoint | Purpose | Status |
|---|---|---|
| `GET /v1/health` | Report server and database availability separately | In use |
| `GET /v1/topics` | List the educational articles | In use |
| `GET /v1/topics/{slug}` | Return one article and its sources | In use |
| `POST /v1/retrieve` | Return matching passages and sources, with no AI | In use |
| `POST /v1/chat` | Answer an educational question, with sources | Proposed. Blocked by findings AI-H1 and AI-H2 (section 13) |

The health endpoint has one field for each part, so that a database
problem is not mistaken for a stopped server:

| Situation | Result |
|---|---|
| Server and database available | `{"server": "ok", "database": "ok"}` |
| Server available, database not | `{"server": "ok", "database": "unavailable"}` |
| Server not available | No response, which the app treats as offline |

The database is "ok" only if the educational content can be read from it.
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
| Riverpod | In use | Used by the educational screens |
| Health records only on the device | Approved | Replaces cloud storage for the MVP |
| Python 3.12, FastAPI 0.169.1 and Uvicorn 0.58.0 | In use | Local development only |
| PostgreSQL for educational content | In use | Tested on PostgreSQL 16, through psycopg 3.3.11. No health records |
| Drift with SQLite3MultipleCiphers (encrypted SQLite) | In use | Tested on the simulator only. No screen uses it yet |
| Encryption key in the iOS Keychain | In use | Tested on the simulator only. No screen uses it yet |
| Keyword retrieval in Python | In use | Simple to test and explain for a small knowledge base. Replaces the PostgreSQL full-text search proposal. Semantic search is planned for 3.0 |
| OpenAI, model `gpt-6-luna`, as the AI provider | In use | Only in `scripts/check_provider.py`. No endpoint uses it |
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
    education/
      domain/education.dart
      data/api_education_repository.dart
      presentation/
        education_providers.dart
        education_widgets.dart
        topics_screen.dart
        article_screen.dart
        search_screen.dart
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
  features/education/
    api_education_repository_test.dart
    education_screens_test.dart
  features/navigation/main_navigation_test.dart

mobile/integration_test/
  education_test.dart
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
placeholder screen with only a title and a short description. Home also
opens the educational topics.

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
| `AppRoutes.topics` | `/home/topics` |
| `AppRoutes.searchTopics` | `/home/topics/search` |
| `AppRoutes.topic(slug)` | `/home/topics/article/...` |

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
`ProviderScope`. The providers in `features/education/` load the topics, one
article or a search. They forget the result when its screen closes, and never
repeat a failed request by themselves.

### Educational Content in the App

Home opens the topic list, then an article with its sources, or a search.

- **Requests:** `ApiEducationRepository` uses Dart's built-in HTTP client. It
  calls `/v1/topics`, `/v1/topics/{slug}` and `/v1/retrieve`. If a search finds
  nothing, it also calls `/v1/health`, to tell "no match" from "no content".
- **Address:** `http://127.0.0.1:8000`. The iOS simulator shares the Mac's
  network, so this is the Mac. It does not work on a physical iPhone. For another
  port, add `--dart-define=OVICA_API_URL=http://127.0.0.1:8001`.
- **Notice:** every one of these screens says that the content has not been
  reviewed by a clinician, also while loading and after an error. The wording is
  in the app (`EducationNotice`). `/v1/topics` does not send a notice.
- **Search** shows passages that share words. It does not answer questions and
  uses no AI. The screen asks users to leave out personal health details.
- **Problems:** no connection, no content, a missing article and a reply that is
  not understood each have a message. A reply with a missing field is refused.
- **Limits:** nothing is saved, so articles need the backend. A source's address
  can be selected and copied, but not opened with a tap.

`integration_test/education_test.dart` checks the journey on the simulator. It
needs the backend to be running, with its content loaded.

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
| `flutter_riverpod` | `3.5.0` | State management |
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
not listed above or under "MVP-1a Result" or "MVP-2 Result", and everything
in section 12.

The app does not ask for or store any wellness data yet. An article search sends
the typed words to the local backend, which does not store them. The screen asks
users to leave out personal health details, but cannot prevent them.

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

### MVP-2 Result

The backend foundation is **built and tested, and awaits the developer's
review**. It runs locally only.

- The endpoints marked "In use" in section 5 work, with 6 articles, 19
  passages and 4 sources. The content is not reviewed by a clinician.
- The tests use a real temporary PostgreSQL 16 server.
- A first review found that the loader deleted and rebuilt its tables on every
  run, and that a `PG*` variable could redirect the tests to another server.
  Both are corrected, with tests.
- Two more reviews found that the real scripts and the API could be redirected
  too, that withdrawn content could reappear, and several smaller problems. The
  corrections and their tests are written, and await the developer's review.
- A new database can register the file's withdrawn IDs with
  `--initialize-withdrawals`, and every content file must declare its
  `"withdrawn"` list. This also awaits the developer's review.
- A final audit found nine smaller problems, such as an article that could return
  without being named. The corrections and their tests await the developer's
  review.
- The development database exists on a separate PostgreSQL 16 server on the
  developer's Mac, with the content loaded.
- The app shows the topics, articles and sources (section 6). On 30 December
  2026, all 116 Flutter tests passed, and so did the journey on the iOS simulator
  with the real backend and its content. It has not been checked on a physical
  iPhone. This part also awaits the developer's review.
- **Not built:** rate limiting, which is needed before the chat endpoint.
- The NHS page is used only for one exact, dated quotation, because the NHS
  terms do not allow adapted text to be credited to the NHS.

### AI Safety Findings

These come from the MVP-1b safety audit. They are not the storage findings
below, which have their own H1. **Both are open, and both block any endpoint
that returns AI-generated answers.**

| ID | Finding |
|---|---|
| AI-H1 | The provider checks can accept diagnostic statements, treatment recommendations and unsafe medication advice |
| AI-H2 | Checking that a source ID exists does not prove that the source supports the answer |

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
| MVP-1b | AI provider access validation | One real request succeeded. To confirm: the retention policy check is recorded, and the exposed key is replaced |
| MVP-2 | Backend, PostgreSQL, knowledge base and retrieval | Built and tested, with the development database loaded. Awaiting review |
| MVP-3 | Chat endpoint, safety rules and backend tests | Not started |
| MVP-4 | Local database, repositories and cycle calculations | Not started |
| MVP-5 | Shared page layout, onboarding and profile | Not started |
| MVP-6 | Cycle, symptom and daily wellness logging, and history | Not started |
| MVP-7 | Home, Insights and Ask Ovica screens | Not started, except the educational topics opened from Home |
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
| MVP-3 | MVP-1b, MVP-2, and findings AI-H1 and AI-H2 resolved | Real AI answers need provider access, retrieval and tested safety checks |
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
- [ ] Confirm which licence terms apply to the WHO fact sheet that the
      articles use. Rewording alone does not settle this.
- [ ] Limit the size of requests to the API. Its length check runs only
      after the whole request has been read.
- [ ] Use HTTPS for any backend that is not on the same Mac, because searches
      contain the user's own words.

### Open Decisions

- Recording OpenAI's data retention policy, with its source and the date
  checked (section 8)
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
