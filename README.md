# Expense Tracker API

A small REST API for tracking expenses, built with **FastAPI** and **SQLite**. Expenses are stored in a database file, so the data survives a server restart.

- **Frontend:** https://expense-tracker-frontend-lime-chi.vercel.app/
- **Live API:** https://expense-tracker-api-c9bu.onrender.com
- **Try it in the browser:** https://expense-tracker-api-c9bu.onrender.com/docs

> The live demo runs on a free Render instance. It sleeps after about 15 minutes without requests, so the first request can take around 50 seconds. The demo data can also reset when the service restarts.

## What it does

- Add an expense (item and amount)
- List all expenses, or fetch one by id
- Update an expense's item and/or amount
- Delete an expense
- Rejects bad input with clear status codes (400, 404, 422)

## Tech stack

- Python 3
- FastAPI (web framework, with automatic docs at `/docs`)
- Pydantic (request validation)
- SQLite (`sqlite3` from the standard library)
- Uvicorn (server)

## Run it locally

```powershell
# from the repo root
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

uvicorn main:app --reload
```

Then open http://127.0.0.1:8000/docs to try every endpoint in the browser.

The database file `expenses.db` is created automatically on the first run. It is not committed to git.

## Endpoints

| Method | Path | What it does | Success |
|---|---|---|---|
| POST | `/expenses` | Add an expense (JSON body) | 201 |
| GET | `/expenses` | List all expenses | 200 |
| GET | `/expenses/{expense_id}` | Get one expense | 200 |
| PATCH | `/expenses/{expense_id}` | Update `item` and/or `amount` (query parameters) | 200 |
| DELETE | `/expenses/{expense_id}` | Delete an expense | 200 |

### Example: add an expense

`POST /expenses`

```json
{ "item": "tea", "amount": 20 }
```

Response (201):

```json
{ "id": 1, "item": "tea", "amount": 20.0 }
```

### Example: list expenses

`GET /expenses`

```json
[
  { "id": 1, "item": "tea", "amount": 20.0 },
  { "id": 2, "item": "bus ticket", "amount": 35.5 }
]
```

An empty database returns `[]` with status 200.

### Example: update an expense

`PATCH /expenses/1?item=green tea&amount=25`

You can send only `item`, only `amount`, or both.

```json
{
  "Message": "Updated successfully",
  "Before Update": { "id": 1, "item": "tea", "amount": 20.0 },
  "After Update": { "id": 1, "item": "green tea", "amount": 25.0 }
}
```

### Errors

| Status | When |
|---|---|
| 400 | Empty item, or an update with neither `item` nor `amount` |
| 400 | `amount` is 0 or negative in an update |
| 404 | No expense with that id |
| 422 | Invalid body on POST (for example `amount` is 0 or negative, or the wrong type) |

## What I learned building this

- Open a database connection per request and close it in `finally`. FastAPI runs requests in different threads.
- Use `?` placeholders in SQL, never f-strings, so user input can't change the query.
- `cur.lastrowid` gives the id SQLite just assigned.
- `sqlite3.Row` with `dict(row)` turns database rows into JSON objects.
- Validate each input on its own. Combining checks with `or` let `item=tea&amount=0` slip through.
- Don't commit the database file. Add `*.db` to `.gitignore` before the first commit.

## Project structure

```
expense-tracker-api/
    main.py            # the API
    requirements.txt   # fastapi, uvicorn, pydantic
    .gitignore         # keeps .venv, __pycache__ and *.db out of git
    expenses.db        # created on first run (ignored by git)
```

## Roadmap

- [ ] Take the PATCH fields as a JSON body instead of query parameters
- [ ] Monthly summary endpoint (total per month)
- [ ] Tests with pytest and FastAPI's `TestClient`
- [x] Deploy and add the live link above (Render, free tier)
