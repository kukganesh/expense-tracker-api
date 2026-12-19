from fastapi import FastAPI, HTTPException, Depends
import sqlite3
import os, bcrypt, jwt
from pydantic import BaseModel, Field
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta, timezone
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")

DB_PATH = Path(os.environ.get("DB_PATH", Path(__file__).parent / "expenses.db"))

class ExpenseIn(BaseModel) :
    item: str
    amount: float = Field(gt=0)    

class UserIn(BaseModel):
    username: str
    password: str = Field(min_length=6)

app = FastAPI()
bearer = HTTPBearer()

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    try :
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
    return int(payload["sub"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "https://expense-tracker-frontend-lime-chi.vercel.app",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

conn = get_conn()
cur = conn.cursor()

cur.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item TEXT NOT NULL,
        amount REAL NOT NULL CHECK (amount > 0),
        user_id INTEGER NOT NULL
    )
    
""") 

cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
    )
""")
conn.close()

@app.get("/me")
def me(user_id: int = Depends(get_current_user)):
    return {"user_id": user_id}

@app.get("/expenses") 
def root(user_id: int = Depends(get_current_user)):
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("SELECT * FROM expenses WHERE user_id = ?", (user_id,   ))
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

@app.post("/login")
def login(user : UserIn) :
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?",(user.username,))
        row = cur.fetchone()
        if row :
            if bcrypt.checkpw(user.password.encode(), row["password_hash"].encode()) :
                payload = {
                    "sub" : str(row["id"]),
                    "exp" : datetime.now(timezone.utc) + timedelta(minutes=30),
                }
                token = jwt.encode(payload, SECRET_KEY, algorithm = "HS256")
                return {"access_token": token, "token_type": "bearer"}
            else :
                raise HTTPException(status_code=401, detail="Wrong username or password")
        else :
            raise HTTPException(status_code=401, detail="Wrong username or password")
    finally:
        conn.close()

@app.get("/expenses/{expense_id}")
def getById(expense_id : int, user_id: int = Depends(get_current_user)) :
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("SELECT * FROM expenses WHERE id = ?" , (expense_id,))
        x = cur.fetchone()
        if not x:
            raise HTTPException(status_code=404, detail="Expense not found")

        if x["user_id"] != user_id :
            raise HTTPException(status_code=403, detail="forbidden")
        return dict(x)

    finally:
        conn.close()

@app.post("/expenses",status_code=201) 
def add(expense : ExpenseIn, user_id: int = Depends(get_current_user)) :
    amount = expense.amount
    item = expense.item.strip()
    if not item:
        raise HTTPException(status_code=400, detail="Item feild should not be empty")
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("INSERT INTO expenses (item, amount, user_id) VALUES (?, ?, ?)", (item, amount, user_id))
        conn.commit()
        return {"id" : cur.lastrowid, "item" : item, "amount" : amount, "user_id": user_id}

    finally:
         conn.close()

@app.post("/register",status_code=201)
def register(user : UserIn) :
    hashed = bcrypt.hashpw(user.password.encode(), bcrypt.gensalt()).decode()
    conn = get_conn()
    try :
        cur = conn.cursor()
        try :
            cur.execute("INSERT INTO users (username, password_hash) VALUES (?,?)", (user.username, hashed))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Username already taken")
        return {"id": cur.lastrowid, "username": user.username}
    finally :
        conn.close()

@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id : int, user_id: int = Depends(get_current_user)) :
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
        deleted = cur.fetchone()
        if not deleted:
            raise HTTPException(status_code=404, detail="Expense not found")
        if deleted["user_id"] == user_id :
            cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            conn.commit()
            return {"message" : "Expense deleted sucessfully", "deleted" : dict(deleted)}
        else :
            raise HTTPException(status_code=403, detail="forbidden")
    finally:
       conn.close()

@app.patch("/expenses/{expense_id}")
def update_expense(expense_id : int, item : str = None, amount : float = None, user_id: int = Depends(get_current_user)) :
    
    if item is None and amount is None:
        raise HTTPException(status_code=400, detail="atleast one felid should be updated")
    if amount is not None and amount <= 0:
        raise HTTPException(status_code=400, detail="Amount should be greater than zero")
    if item is not None and not item.strip():
        raise HTTPException(status_code=400, detail="Item feild should not be empty")
    if item is not None:
        item = item.strip()
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
        B_update = cur.fetchone()
        if not B_update :
            raise HTTPException(status_code=404, detail="Expense not found")
        if B_update["user_id"] != user_id :
            raise HTTPException(status_code=403, detail="forbidden")
        if item is not None :
            cur.execute("UPDATE expenses SET item = ? where id = ?", (item, expense_id) )
        if amount is not None:
            cur.execute("UPDATE expenses SET amount = ? WHERE id = ?", (amount, expense_id))
        conn.commit()
        cur.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
        A_update = cur.fetchone()
        return {"Message" : "Updated successfully", "Before Update" : dict(B_update), "After Update" : dict(A_update)}
    finally:
        conn.close()
    
        