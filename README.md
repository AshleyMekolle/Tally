# Tally

<img width="1280" height="831" alt="image" src="https://github.com/user-attachments/assets/85dcf27a-326a-41f7-9556-9b551b9689ae" />


**Tally checks supplier invoices before they are paid.** It reads the PDF, compares it with what was ordered and delivered, explains what looks wrong, and waits for a person to approve or reject.

**[Try the live demo](https://tally-three-pied.vercel.app)**. The backend runs on a free server, so the first load can take about a minute. All invoices in the demo are made up.

> **The AI reads. Python checks. The human decides.**

## The problem

Small wholesalers often check supplier invoices by hand against purchase orders and delivery notes. Wrong prices, short deliveries and duplicates can be missed, so the business may pay for goods it never agreed to or never received.

Tally is designed for an accountant at a wholesale food business in Kigali who checks invoices in English and French.

**Example:** a supplier bills 100 bags of maize flour, but only 90 were delivered. Tally finds the 10 missing bags and shows RWF 100,000 at risk.

## How it works

```mermaid
flowchart LR
    A[Read the PDF<br/>AI] --> B[Check the facts<br/>Python]
    B -->|nothing wrong| C[No problems]
    B -->|problem or warning| D[Explain it<br/>AI]
    D --> E{Approve or reject?<br/>Human}
    E -->|approve| F[Approved]
    E -->|reject| G[Email draft<br/>never sent]
```

1. **Read:** an LLM turns the PDF text into structured data.
2. **Check:** Python compares the invoice with the purchase order, the deliveries and past invoices.
3. **Explain:** an AI agent looks up the records and explains the problem in a few sentences.
4. **Decide:** the workflow pauses until a person approves or rejects. Progress is saved in Postgres, so they can come back later.
5. **Draft:** after a reject, Tally writes an email in English or French. It never sends it.

### What Python looks for

| Problem | Meaning |
|---|---|
| Quantity mismatch | Billed for more than was delivered |
| Unit price mismatch | The price is above the agreed price |
| Total mismatch | The total does not match the line items |
| Duplicate invoice | The invoice was already received |
| Missing purchase order | There is no valid purchase order number |

Tally also warns when a product on the invoice can't be matched to the purchase order.

## Results

| Test | Invoices | Read fully correctly | Right problems and amounts |
|---|---|---|---|
| Known invoices | 7 | 7 | 7 |
| Unseen invoices, first run | 20 | 17 | 15 |
| Same 20, after first fixes | 20 | 18 | 19 |

**The first run on unseen invoices is the fair score.** The later run only shows that the fixes work, because I had already seen those invoices. All invoices are synthetic and made by me, so real ones will vary more. A full run on the final code has not been done yet.

What went wrong and what I changed is in [docs/RESULTS.md](docs/RESULTS.md).

## Design choices

- **Python does the maths, not the AI.** Amounts must be exact and the same every time.
- **A person makes every decision.** The AI is told not to approve or reject, and its explanation is labelled "AI explanation, please verify".
- **The status comes from the saved workflow.** There is no second copy of the data that could disagree.
- **A failed check continues from the step that failed.** The PDF is not read again if only the explanation failed.
- **Each visitor has a private inbox.** A random ID in a secure cookie keeps visitors apart, without a login.
- **Checks have a daily limit.** Postgres does the counting in one step, so two clicks can't both take the last check.

## Built with

| Part | Tools |
|---|---|
| AI and workflow | LangGraph, LangChain, Groq (`openai/gpt-oss-20b`) |
| Evaluation | LangSmith |
| Backend | Python, FastAPI, Pydantic, PostgreSQL |
| Frontend | React, TypeScript, Vite |
| Hosting | Vercel (website), Render (backend), Neon (database) |

## Run it on your computer

You need Python 3.11 or newer, Node.js, PostgreSQL and a [Groq](https://console.groq.com) API key. These commands are for Windows PowerShell.

**1. Get the code and install it**

```powershell
git clone https://github.com/AshleyMekolle/Tally.git
cd Tally
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
npm --prefix frontend install
```

**2. Add your settings**

Create an empty PostgreSQL database called `tally`. Then copy the example file and fill in `GROQ_API_KEY` and `DATABASE_URL`. LangSmith is optional. To run without it, set `LANGSMITH_TRACING=false`.

```powershell
Copy-Item .env.example .env
```

**3. Start the backend**

```powershell
.\.venv\Scripts\python.exe -m uvicorn tally.api:app --port 8000
```

**4. Start the website in a second terminal, then open http://localhost:5173**

```powershell
npm --prefix frontend run dev
```

## Tests

The tests use a fake AI and in-memory storage, so they need no API key and no database.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## API

| Request | What it does |
|---|---|
| `GET /api/invoices` | List all invoices and their status |
| `GET /api/invoices/{case_id}` | Show one invoice with its facts, problems and decision |
| `GET /api/invoices/{case_id}/pdf` | Return the PDF |
| `POST /api/invoices/{case_id}/start` | Check the invoice (uses AI) |
| `POST /api/invoices/{case_id}/decision` | Save `{"decision": "approve"}` or `{"decision": "reject"}` |

## Project structure

```
src/tally/      Workflow, checks, AI steps and API
frontend/       React website
tests/          Automated tests
data/           Synthetic invoices, orders and deliveries
scripts/        Command-line tools and evaluations
docs/           Scope and evaluation results
```

## What it can't do yet

- Visitors can't upload their own invoices.
- It can't read scanned or photographed invoices, because it needs text inside the PDF.
- It has no user accounts.
- It isn't connected to real accounting or email systems.

## Author

Built by **Mekolle Ashley**, software engineer and AI and automation engineer in Kigali.

[Portfolio](https://portfolio-zeta-nine-4lg1fq4hy0.vercel.app) | [LinkedIn](https://www.linkedin.com/in/mekolle-ashley-66136b256/) | [GitHub](https://github.com/AshleyMekolle)
