# CampusPulse AI

**One campus. One platform. Smarter solutions.**

CampusPulse AI is a campus issue reporting and management platform. Students report Wi-Fi, electrical, plumbing, equipment, cleanliness and safety problems in one place. The system suggests a category, a priority and the responsible team, explains why, and checks for similar existing reports. Administrators triage, assign and track every complaint from a single console.

> Built as a hackathon prototype. Demo data is illustrative. The admin access gate is a prototype passcode, not production authentication.

---

## Problem statement

Campus issues are reported through WhatsApp messages, emails, notice boards and verbal complaints. Nobody sees the whole picture. Duplicates pile up, urgent hazards wait behind minor problems, and students cannot tell whether anyone is working on their report.

## Proposed solution

A single web application with two faces:

- **Student portal.** A structured report form with live AI analysis, a similar-complaint check before submission, and a "My complaints" page that shows status and history.
- **Admin console.** A searchable, filterable queue with status workflow, team assignment, AI recommendations with explanations, possible-duplicate detection, analytics, CSV export and a safe demo-reset tool.

## Key features

| Area | What is included |
| --- | --- |
| Reporting | Validated form, building picker with room detail, category override, duplicate blocking (same name, same text, same place, within 24 h) |
| AI triage | Keyword rules with transparent reasons, scikit-learn text classifier as a second opinion, tie-breaking, "needs review" flags, graceful fallback to *General* |
| Explainability | Every suggestion lists its reasons, tagged **Rule-based** or **ML**. Classifier confidence is shown. Priority is always rule-based. |
| Similar complaints | Word-overlap plus character similarity, with a bonus for the same location |
| Student tracking | Look up by name or reference ID (`CP-00012`), status stepper, activity timeline |
| Dashboard | Total, pending, in progress, resolved, open critical, resolution rate, weekly trend, status, category, priority and resolution-by-category charts, recent activity feed |
| Admin console | Search, filters (status, priority, category, team), status and team updates with activity log, AI recommendation, duplicates, analytics, model card, CSV export |
| Demo mode | 34 labelled demo reports spread over eight weeks. Reset removes only demo rows. |
| Data safety | Parameterised SQL, transactional writes, additive schema migration that keeps existing records, unique `CP-#####` references |

## Technology stack

- **Python 3.13** (tested) with **Streamlit** for the interface
- **Plotly** for charts
- **SQLite** (standard library) for persistence
- **pandas** for data frames
- **scikit-learn** for the TF-IDF + logistic regression classifier
- **pytest** for automated tests

## Architecture

```
app.py                     Entry point: page config, sidebar navigation, error boundary
campuspulse/
  config.py                Constants, categories, departments, locations, design tokens
  validation.py            Input cleaning and field-level validation
  textutil.py              Normalisation (Wi-Fi/wifi, laboratory/lab), stemming, tokeniser
  triage.py                Keyword rules + ML hybrid decision with explanations
  ml.py                    Classifier training, prediction, cross-validated evaluation
  similarity.py            Similar-complaint search
  db.py                    Schema, migrations, queries, status workflow, activity log
  stats.py                 Dashboard calculations (pure functions)
  seed.py                  Demo data and safe reset
  ui/theme.py              Design system: CSS and HTML helpers, all user text escaped
  ui/charts.py             Plotly figures in one visual style
  ui/cache.py              Cached classifier training and model report
  views/                   Dashboard, Report, Tracking, Admin, About pages
data/                      Labelled training and holdout CSV files for the classifier
tests/                     Automated tests (backend and optional UI smoke test)
.streamlit/config.toml     Dark theme
```

**Data flow.** A submission passes through `validation` and then `triage.analyze`, which combines keyword rules with the ML prediction. `db.submit_issue` checks for duplicates and writes the complaint and its first activity entry in one transaction. The dashboard and admin pages read through `db` and `stats`, so every figure reflects the database at the moment of the page load.

## Installation

Developed and tested on Python 3.13. Other recent Python 3 versions should work but were not tested.

```bash
# 1. Enter the project folder
cd CampusPulse_AI

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

For running the tests, also install the development requirements:

```bash
pip install -r requirements-dev.txt
```

## How to run

```bash
streamlit run app.py
```

Open the address Streamlit prints (usually http://localhost:8501).

- On first launch the app creates `campuspulse.db` in the project folder and fills it with demo reports.
- The classifier trains once when the server starts (about one second).

### Admin access

Open **Admin console** and enter the passcode. The default for the prototype is `campus-admin`. To change it:

```bash
# macOS / Linux
export CAMPUSPULSE_ADMIN_PASSCODE="your-passcode"
# Windows (PowerShell)
$env:CAMPUSPULSE_ADMIN_PASSCODE="your-passcode"
```

To use a different database file, set `CAMPUSPULSE_DB=/path/to/file.db` before launching.

### Run the tests

```bash
pytest -q
```

The test suite uses its own temporary database, so it never reads or changes your real data. The Streamlit smoke test runs only when Streamlit is installed; otherwise pytest reports it as skipped.

## Demo workflow

1. **Dashboard.** Point out the KPI cards, the weekly trend and the category and priority charts. The demo banner shows which rows are illustrative.
2. **Report an issue.** Type *"Wi-Fi is not working in the computer science laboratory"* with the description *"The wifi in the CS lab has been down since morning."* The live analysis shows **Network / Wi-Fi**, **High** priority and **IT Support**, with reasons and classifier confidence. Similar complaints appear below. Submit the report and note the `CP-` reference.
3. **My complaints.** Search by the reference ID, then by the reporter name, and show the status stepper and history.
4. **Admin console.** Sign in, open the new complaint, show the AI recommendation and its reasons, save a status change, assign a team, and check the activity timeline.
5. **Analytics.** Show resolution progress by category and the classifier model card. Be upfront about the limits described there.
6. **Data and demo.** Export the CSV, or reset demo data. The reset removes only demo rows, and the real report from step 2 survives.
7. **About and method.** Explain the rules-first design and the data-safety measures.

## Screenshots

Screenshots are not included in this submission. Run the app, capture the Dashboard, Report, Admin and Analytics pages, and save them to `screenshots/`.

## Team contributions

- **[Team member 1]:** [role and contribution]
- **[Team member 2]:** [role and contribution]
- **[Team member 3]:** [role and contribution]

*Replace the placeholders above before submission.*

## Testing

The automated suite covers validation, triage decisions and priority levels, the ambiguous-keyword path, fallback when the ML model is unavailable, similarity scoring, database initialisation and migration, duplicate blocking, status and assignment workflows, search and wildcard handling, SQL-injection resistance, demo seeding and reset safety, dashboard calculations, weekly bucketing and the classifier.

## Limitations

- **Authentication.** The admin console uses one shared prototype passcode. There are no user accounts, roles or audit identities. Replace this with real authentication before any real use.
- **Machine learning.** The classifier is trained on a small, hand-written dataset of 96 examples across six categories. Its cross-validated accuracy is shown in the admin console. It is an indicator for this prototype, not a validated model for campus data.
- **Priority.** Priority comes from keyword rules and is not learned. Administrators must confirm it.
- **Similarity.** Similar-complaint detection is lexical. It does not understand meaning, so paraphrases with no shared words can be missed.
- **Scale.** SQLite and in-process queries suit a single campus demo. A multi-user deployment would need a server database.
- **Notifications and SLAs.** Students are not emailed and there are no response-time targets.
- **Demo data.** Demo reports are illustrative and must not be treated as real campus records.

## Future scope

- Real authentication with role-based access for students, staff and administrators
- A classifier trained on consented, anonymised campus data, with a proper evaluation split
- Notifications by email or messaging, and SLA timers per department
- Photo uploads with image-based classification
- A PostgreSQL backend and audit trail for deployment
