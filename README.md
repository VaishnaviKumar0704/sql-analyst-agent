# SQL Analyst Agent

SQL Analyst Agent lets you ask business questions about the Chinook sample database in plain English. It generates safe, read-only SQL and presents the results as a table, an automatic chart when the result fits, a plain-English explanation, and an audit log entry.

## Live demo and video

Live demo: https://sql-analyst-agent-project.streamlit.app/  
Demo video: https://www.loom.com/share/e62f437e661c4dec96733e05a7ae034f

## Features

- Ask questions in English and use recent conversation turns for follow-up questions.
- Generate SQLite SQL using the live database schema as context.
- Block write operations and execute queries against a read-only database connection.
- View results in a table with automatic chart selection and a plain-English summary.
- Review recent query outcomes in the audit log.
- Save frequently used questions and run them again from the Saved & digest tab.
- Export answer rows to CSV, with UTF-8 BOM support and formula-injection protection.
- Create a simulated scheduled digest in Markdown. The UI describes a daily 09:00 schedule, but a real scheduler is not configured.
- Run the hand-written 30-question accuracy set and the project tests.

## How it works

1. The user enters a question.
2. The app reads the SQLite schema and builds a schema-aware prompt, including relevant conversation history.
3. Gemini writes one SQL query.
4. The SQL guard checks the statement.
5. The executor runs it against SQLite with a 500-row limit and a 5-second timeout.
6. The app displays a table, an automatic chart when appropriate, and a plain-English explanation.
7. The outcome is written to the audit log.

```mermaid
flowchart LR
    Q[Plain-English question] --> P[Schema-aware prompt]
    P --> L[Gemini writes SQL]
    L --> G[Read-only SQL guard]
    G --> E[SQLite executor<br/>500 rows, 5-second timeout]
    E --> V[Table and automatic chart]
    E --> X[Plain-English explanation]
    E --> A[Audit log]
```

## Safety design

- **SQL guard:** Allows a single `SELECT` or `WITH` statement. It rejects forbidden operation keywords and ignores keyword checks inside SQL string literals. It also removes comments before checking the statement.
- **Read-only connection:** The executor opens the database with SQLite `mode=ro` and sets `PRAGMA query_only = ON`.
- **Row limit:** At most 500 result rows are returned; the app indicates when additional rows were truncated.
- **Timeout:** The executor uses SQLite's progress handler to stop a query after 5 seconds.
- **Audit log:** Audit entries use parameterised SQL inserts.
- **CSV export:** String values beginning with `=`, `+`, `-`, `@`, tab, or carriage return are prefixed with a single quote. Numeric values are left unchanged.
- **Separate databases:** Query logs and saved questions use `data/audit.db` and `data/saved.db`. The sample `data/chinook.db` is opened read-only and is never used to store either.

## Setup

Python 3.10 or newer is required by the Python syntax used in the project. The dependency list is in `requirements.txt`.

Clone the repository and enter its directory:

```shell
git clone https://github.com/VaishnaviKumar0704/sql-analyst-agent
cd sql-analyst-agent
```

Create and activate a virtual environment.

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Mac/Linux:**

```shell
python3 -m venv venv
source venv/bin/activate
```

Install the listed dependencies and configure Gemini:

```shell
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then replace `your_key_here` with a Gemini API key from Google AI Studio. Keep the key private; `.env` is excluded by `.gitignore`.

The Chinook sample database is included at `data/chinook.db`; no separate download is needed.

Run the app and project commands from the project root:

```shell
streamlit run app.py
python run_accuracy.py
python -m pytest
python run_digest.py
```

`python run_accuracy.py` calls the configured Gemini API and writes the accuracy report and results files. The digest uses saved questions and writes a Markdown report under `reports/`.

## Accuracy

The first run scored **25/30**. Some questions and reference answers were ambiguous or incorrect, including a wrong date range, an unordered `LIMIT`, and tie handling. After those were corrected, the second run scored **29/30 (96.7%)**.

| Category | Score |
|---|---:|
| Simple | 6 / 6 |
| Join | 6 / 6 |
| Top N | 5 / 5 |
| Date | 4 / 4 |
| Follow-up | 3 / 3 |
| Refuse | 4 / 4 |
| Hard | 1 / 2 |

The current missed question asks for invoice line units sold by every artist. The generated inner joins omit artists with zero sales. Thirty questions are a small sample, so this score is probably optimistic for unseen questions.

## Assumptions

- The data source is SQLite with the Chinook sample database.
- Questions are written in English.
- The app is intended for read-only analysis and a single user.
- Gemini is used within free-tier LLM limits.
- Invoice dates in this sample data span 2021 to 2025.

## Trade-offs

- SQLite keeps the sample app self-contained; Postgres would better support shared, concurrent production workloads.
- The keyword-based SQL guard is small and easy to inspect, but it is not a full SQL parser.
- A successful question normally uses one LLM call to generate SQL and another to explain the result. The explanation has a local fallback if that call is unavailable.
- The digest is simulated when manually run; a production deployment would need a real scheduler.
- Streamlit makes the interface quick to develop, while a custom frontend would allow more control over interaction and deployment.
- Gemini free-tier rate limits can restrict repeated or concurrent requests.

## Known limitations

- The missed accuracy question uses inner joins and therefore drops artists with zero sales.
- Vague plural questions such as “which genres have the most tracks” can be interpreted as asking for only one result; the model may guess `LIMIT 1`.
- The app has no authentication.
- The keyword guard is not a substitute for a read-only database account in production.
- The LLM can produce a syntactically valid but incorrect query, so users should sanity-check results.
- The public demo uses one shared free-tier Gemini key, so heavy use can hit rate limits.
- The Audit log tab is shared by everyone who opens the demo, so it shows other visitors' questions.
- The hosted demo does not keep audit.db or saved.db permanently, so the log and saved questions can reset after a restart; the three starter questions are re-seeded.
- Free hosted apps can go to sleep when unused and take a moment to wake up.

## Pricing idea

A hypothetical offering could have a free tier with a monthly question limit, a per-seat team plan (for example, $20 per seat each month), and an enterprise plan with SSO, audit export, and private connectors. These figures and package ideas are illustrative and have not been market-tested.

## AI-tools disclosure

AI tools were used: OpenAI Codex generated much of the code; Claude (Anthropic) provided planning, step-by-step guidance, and debugging help; and the Google Gemini API runs at runtime for text-to-SQL and explanations. The author reviewed, tested, and ran the code. The reference answer key was hand-written SQL.

## Project structure

```text
.
├── app.py                    # Streamlit application
├── run_accuracy.py           # Accuracy-set runner
├── run_digest.py             # Simulated digest entry point
├── core/
│   ├── agent.py               # Question-to-query orchestration
│   ├── audit.py               # Audit database
│   ├── charts.py              # Automatic chart selection
│   ├── conversation.py        # Follow-up history
│   ├── digest.py              # Markdown digest generation
│   ├── executor.py            # Read-only SQLite execution
│   ├── export.py              # CSV serialization
│   ├── explain.py             # Plain-English explanation
│   ├── guard.py               # SQL safety checks
│   ├── llm.py                 # Gemini prompts and SQL generation
│   ├── saved.py               # Saved question database
│   └── schema.py              # Database schema inspection
├── data/
│   └── chinook.db             # Included sample database
└── tests/
    ├── accuracy_set.json      # Hand-written evaluation questions
    ├── accuracy_report.md     # Latest accuracy report
    └── test_*.py              # Project tests
```

## Reference products

Altertable, Hex, Julius and ThoughtSpot were studied for scope and UX; this project is original work with no copied branding, code, text or assets.
