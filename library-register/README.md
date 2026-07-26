# Library Book Circulation and Overdue Register

**Problem, in two lines:** A library tracks issues and returns on paper cards, so nobody
can quickly see what's out, what's overdue, or what's actually popular. This app
replaces the drawer with a searchable register that computes overdue status automatically.

Built for SIH 2026 Internal Practical Assessment (Easy level).

---

## Tech stack

- **Backend:** Python 3 + Flask (REST-style API, serves the page too)
- **Database:** SQLite (single file, no server to install)
- **Frontend:** Plain HTML + CSS + JavaScript (no build step, no framework)

This stack was chosen because the brief explicitly allows it, it needs zero paid
tools, and it's the fastest path to something that actually runs for an Easy-level
assessment — nothing here is trying to be more elaborate than the brief asks for.

## How to run it

```bash
# 1. Clone your copy of the repo and enter it
git clone <your-repo-url>
cd library-register

# 2. (Recommended) create a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install the one dependency
pip install -r requirements.txt

# 4. Create and seed the database (creates library.db with 20 sample records)
python database.py

# 5. Run the app
python app.py

# 6. Open the register
# visit http://127.0.0.1:5000 in your browser
```

To start over with a fresh dataset at any point: `python database.py` re-seeds
only if the table is empty. To force a full reset, delete `library.db` first,
then run `python database.py` again.

## What each field means

| Field | Meaning | Notes |
|---|---|---|
| `issue_id` | Unique ID for one issue event | Assigned automatically by the database |
| `book_id` | The library's own code for the physical book | e.g. `BK-101` |
| `title` | The book's title | |
| `member_name` | Who borrowed it | Can be blank — see "missing value" below |
| `issue_date` | The date the book left the library | `YYYY-MM-DD` |
| `due_date` | The date the book is due back | `YYYY-MM-DD` |
| `return_date` | The date the book actually came back | Blank while still out |
| `status` *(derived)* | `Issued`, `Overdue`, `Returned`, or `Returned late` | See below |
| `days_overdue` *(derived)* | How many days past due, if currently overdue | `0` unless status is `Overdue` |

## How the derived values are calculated — read this first

`status` and `days_overdue` are **never stored** — they're recalculated by the
server, from `due_date` and `return_date`, every single time a record is read.
That's deliberate: a stored status can drift out of sync with reality the moment
someone forgets to update it by hand; a calculated one can't.

The rule, in `app.py` → `derive_status_and_overdue()`:
- If `return_date` is set and it's after `due_date` → **Returned late**
- If `return_date` is set and it's on or before `due_date` → **Returned**
- If there's no `return_date` and today is past `due_date` → **Overdue**, with `days_overdue` = today − `due_date`
- Otherwise → **Issued**

**Hand-verified example (Task 5 requirement):** `BK-117`, *The Immortals of
Meluha*, was issued 2026-07-05. With a 14-day loan period its due date is
2026-07-19. As of today (2026-07-26) that's 26 − 19 = **7 days overdue**,
which is exactly what the app shows.

### Assumption flagged: the 14-day loan period

The brief doesn't state a loan period, so this project assumes **14 days**
from issue to due date, applied when the sample dataset was generated. This
is a property of the seed data, not a hard rule in the code — the app reads
whatever `due_date` is actually stored, so a real deployment can use any loan
policy simply by setting `due_date` accordingly when a book is issued.

## The three "awkward cases" from the sample dataset, and why

| Case | Where | Why it's there |
|---|---|---|
| Missing value | `BK-107`, *1984* — `member_name` is blank | Proves the app doesn't crash or misrender when a field a librarian forgot to fill in is empty (Task 4) |
| Unusually old date | `BK-113`, *Malgudi Days* — issued 1998-03-14 | Proves date parsing and the overdue calculation don't break on dates far outside the "normal" range |
| Duplicate name | "Ravi Kumar" appears on `BK-101` and `BK-109` | Proves search and filtering return **all** matching records for a person, not just one, and that the app doesn't silently assume names are unique |

## Loading, empty, and error states (Task 4)

- **Loading:** a spinner shows while the register fetches records.
- **Empty:** if a search/filter matches nothing, the page says so and suggests
  clearing the search — never a blank table.
- **Error:** if the server can't be reached or returns a failure, the page shows
  a plain-language message and a **Try again** button — never a silent failure.
- **Not found:** editing a record that no longer exists (e.g. deleted by
  someone else) shows an alert and refreshes the list, instead of crashing.

All four are triggerable with the awkward-case data above, or by stopping the
server while the page is open (to see the error state) and searching for
nonsense text (to see the empty state).

## Project structure

```
library-register/
├── app.py              # Flask routes, validation, derived-value logic
├── database.py         # Schema + 20-record seed dataset
├── requirements.txt
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   └── app.js
└── README.md
```

## What's not finished

- No login/authentication — anyone with the URL can add or edit records. Fine
  for a single-librarian demo, not for a real multi-branch deployment.
- No delete endpoint — records can only be added or edited, not removed
  (kept out on purpose so the register can't lose history by accident).
- No pagination — fine at 20–200 records, would need it at library scale.

## Assumptions made while building this (flagged, not hidden)

1. **Loan period = 14 days**, used only to generate the sample dataset (not enforced in code).
2. **book_id is free text**, not validated against a separate books catalogue (no catalogue exists in this brief).
3. **"Overdue" is computed against today's date** in the server's timezone; a real deployment would pin this to the library's local timezone explicitly.
