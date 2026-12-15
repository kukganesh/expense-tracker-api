allow_origins=[
    "http://localhost:5173",
    "https://expense-tracker-frontend-lime-chi.vercel.app",
],

from fastapi import FastAPI, HTTPException
import sqlite3
from pydantic import BaseModel, Field
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware

DB_PATH = Path(__file__).parent / "expenses.db"


class ExpenseIn(BaseModel) :
    item: str
    amount: float = Field(gt=0)    

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

conn = get_conn()
cur = conn.cursor()

cur.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item TEXT NOT NULL,
        amount REAL NOT NULL CHECK (amount > 0)
    )
    
""") 
conn.close()

@app.get("/expenses") 
def root() :
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("SELECT * FROM expenses")
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

@app.get("/expenses/{expense_id}")
def getById(expense_id : int) :
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("SELECT * FROM expenses WHERE id = ?" , (expense_id,))
        x = cur.fetchone()
        if x :
            return dict(x)
        else :
            raise HTTPException(status_code=404, detail="Expense not found")
    finally:
        conn.close()

@app.post("/expenses",status_code=201) 
def add(expense : ExpenseIn) :
    amount = expense.amount
    item = expense.item.strip()
    if not item:
        raise HTTPException(status_code=400, detail="Item feild should not be empty")
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("INSERT INTO expenses (item, amount) VALUES (?, ?)", (item, amount))
        conn.commit()
        return {"id" : cur.lastrowid, "item" : item, "amount" : amount}
    finally:
         conn.close()


@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id : int) :
    conn = get_conn()
    try :
        cur = conn.cursor()
        cur.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
        deleted = cur.fetchone()
        if not deleted :
            raise HTTPException(status_code=404, detail="Expense not found")
        cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        conn.commit()
        return {"message" : "Expense deleted sucessfully", "deleted" : dict(deleted)}
    finally:
       conn.close()

@app.patch("/expenses/{expense_id}")
def update_expense(expense_id : int, item : str = None, amount : float = None) :
    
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
    
        