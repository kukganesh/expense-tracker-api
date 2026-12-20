# Expense Tracker API

A REST API for tracking expenses, built with **FastAPI** and **SQLite**. Users register and log in, and every user sees and changes only their own expenses. Login returns a **JWT**, and the expense endpoints need it.

- **Live API:** https://expense-tracker-api-c9bu.onrender.com
- **Try it in the browser:** https://expense-tracker-api-c9bu.onrender.com/docs
- **Frontend (React):** https://expense-tracker-frontend-lime-chi.vercel.app/ ([repo](https://github.com/kukganesh/expense-tracker-frontend))

> The live demo runs on a free Render instance. It sleeps after about 15 minutes without requests, so the first request can take around 50 seconds. The database can also reset when the service restarts, so you may need to register again.

## What it does

- Register an account and log in to get a token
- Add an expense (item and amount)
- List your expenses, or fetch one by id
- Update an expense's item and/or amount
- Delete an expense
- Keeps users apart: you cannot read, change or delete another user's expense
- Rejects bad input with clear status codes (400, 401, 403, 404, 409, 422)

## Tech stack

- Python 3
- FastAPI (web framework, with automatic docs at `/docs`)
- Pydantic (request validation)
- SQLite (`sqlite3` from the standard library)
- bcrypt (password hashing)
- PyJWT (JSON Web Tokens)
- Uvicorn (server)

## How login works

1. `POST /register` stores the username and a **bcrypt hash** of the password. The password itself is never stored, and the hash is never returned by the API.
2. `POST /login` checks the password against the hash. If it matches, the API returns a signed token that expires after 30 minutes.
3. The client sends the token with every expense request in the header `Authorization: Bearer <token>`.
4. The API checks the signature and expiry, reads the user id from the token, and only touches that user's rows.

A wrong username and a wrong password give the same error message, so nobody can use the login to find out which usernames exist.

In `/docs`, log in, copy the `access_token`, click **Authorize** and paste it. Then you can call the expense endpoints from the page.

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

## Run the tests

```powershell
pip install -r requirements-dev.txt
pytest
```

The tests use a temporary database, so your real `expenses.db` is never touched. They check registering, logging in, that the expense endpoints need a token, and that one user cannot read or delete another user's expenses.

### Environment variable

| Name | What it is |
|---|---|
| `SECRET_KEY` | The key used to sign tokens. Set a long random value in production. |

If `SECRET_KEY` is not set, the code uses a development-only default, so **never deploy without setting it**. Anyone who knows the key can create valid tokens. Generate one with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

On Render it is set under the service's Environment settings. It is never written in the code or committed.

## Run it with Docker

```powershell
docker build -t expense-api .
docker run --rm -p 8000:8000 -e SECRET_KEY=local-test-key expense-api
```

Then open http://localhost:8000/docs. The database lives inside the container, so the data is gone when the container stops. Use a real random `SECRET_KEY` anywhere that is not local testing.

## Endpoints

| Method | Path | What it does | Needs a token | Success |
|---|---|---|---|---|
| POST | `/register` | Create an account (JSON body) | No | 201 |
| POST | `/login` | Log in and get a token (JSON body) | No | 200 |
| GET | `/me` | Show the id of the logged-in user | Yes | 200 |
| POST | `/expenses` | Add an expense (JSON body) | Yes | 201 |
| GET | `/expenses` | List your expenses | Yes | 200 |
| GET | `/expenses/{expense_id}` | Get one of your expenses | Yes | 200 |
| PATCH | `/expenses/{expense_id}` | Update `item` and/or `amount` (query parameters) | Yes | 200 |
| DELETE | `/expenses/{expense_id}` | Delete one of your expenses | Yes | 200 |

### Example: register and log in

`POST /register`

```json
{ "username": "ganesh", "password": "secret123" }
```

Response (201):

```json
{ "id": 1, "username": "ganesh" }
```

`POST /login` with the same body returns (200):

```json
{ "access_token": "eyJhbGciOi...", "token_type": "bearer" }
```

The password must be at least 6 characters.

### Example: add an expense

`POST /expenses` with the header `Authorization: Bearer <token>`

```json
{ "item": "tea", "amount": 20 }
```

Response (201):

```json
{ "id": 1, "item": "tea", "amount": 20.0, "user_id": 1 }
```

### Example: list expenses

`GET /expenses` with the header `Authorization: Bearer <token>`

```json
[
  { "id": 1, "item": "tea", "amount": 20.0, "user_id": 1 },
  { "id": 2, "item": "bus ticket", "amount": 35.5, "user_id": 1 }
]
```

A user with no expenses gets `[]` with status 200. Other users' expenses never appear in the list.

### Example: update an expense

`PATCH /expenses/1?item=green tea&amount=25`

You can send only `item`, only `amount`, or both.

```json
{
  "Message": "Updated successfully",
  "Before Update": { "id": 1, "item": "tea", "amount": 20.0, "user_id": 1 },
  "After Update": { "id": 1, "item": "green tea", "amount": 25.0, "user_id": 1 }
}
```

### Errors

| Status | When |
|---|---|
| 400 | Empty item, or an update with neither `item` nor `amount` |
| 400 | `amount` is 0 or negative in an update |
| 401 | Wrong username or password on login, or an invalid or expired token |
| 403 | The expense exists but belongs to another user |
| 404 | No expense with that id |
| 409 | Registering a username that is already taken |
| 422 | Invalid body (for example `amount` is 0 or negative, the wrong type, or a password shorter than 6 characters) |

## What I learned building this

- Open a database connection per request and close it in `finally`. FastAPI runs requests in different threads.
- Use `?` placeholders in SQL, never f-strings, so user input can't change the query.
- `cur.lastrowid` gives the id SQLite just assigned. An INSERT is not saved until `conn.commit()`.
- Validate each input on its own. Combining checks with `or` let `item=tea&amount=0` slip through.
- A password is hashed, not encrypted. A hash can't be turned back into the password, so login re-hashes what was typed and compares.
- A JWT is signed, not hidden. Anyone can read its contents, so it must never hold a password. The signature only proves it wasn't changed, and `exp` makes it stop working after a time.
- `Depends(get_current_user)` runs the token check before the endpoint. If it raises a 401, the endpoint never runs.
- The user id comes from the token, never from the request, so a user can't ask for someone else's data.
- Check "not found" before "not yours", or a missing row crashes with a 500.
- A secret like `SECRET_KEY` belongs in an environment variable, not in the repository.
- Work on a branch (`jwt-auth`) while a change would break the live site, then merge when the frontend is ready.
- Don't commit the database file. Add `*.db` to `.gitignore` before the first commit.

## Project structure

```
expense-tracker-api/
    main.py            # the API
    requirements.txt   # fastapi, uvicorn, pydantic, pyjwt, bcrypt
    .gitignore         # keeps .venv, __pycache__ and *.db out of git
    expenses.db        # created on first run (ignored by git)
```

## Roadmap

- [x] Deploy and add the live link above (Render, free tier)
- [x] User accounts with password hashing and JWT login
- [x] Each user only sees their own expenses
- [x] Tests with pytest and FastAPI's `TestClient`
- [x] Dockerfile
- [ ] Take the PATCH fields as a JSON body instead of query parameters
- [ ] Move from SQLite to PostgreSQL, so data survives restarts on the free tier
- [ ] Monthly summary endpoint (total per month)