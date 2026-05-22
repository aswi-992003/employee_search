from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import json
import os

app = FastAPI(
    title="Employee Autocomplete API",
    description="Suggest employee names as user types",
    version="1.0.0",
)

# ---------- CORS (so your HTML/JS can call this API) ----------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # for demo; in real apps, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Data model ----------
class Employee(BaseModel):
    id: int
    name: str
    department: Optional[str] = None
    Email: str   # <-- Email field added

# ---------- Load JSON data ----------
DATA_FILE = "employees.json"

def load_employees() -> List[Employee]:
    if not os.path.exists(DATA_FILE):
        raise FileNotFoundError(f"{DATA_FILE} not found")

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Convert dicts to Employee objects
    return [Employee(**item) for item in data]

# Cache in memory
employees_cache: List[Employee] = load_employees()

# ---------- Autocomplete + search endpoint ----------
@app.get("/suggest", response_model=List[Employee])
def suggest(
    q: str = Query(
        ...,
        min_length=1,
        description="Text typed by user (matches name, ID, or email)",
    ),
    limit: int = Query(30, ge=1, le=50, description="Max results to return"),
):
    """
    Returns employees whose NAME, ID, or EMAIL matches the query.

    Priority:
    1. Name starts-with
    2. Name contains
    3. Email contains
    4. ID contains (when query is digits)
    """
    query = q.strip().lower()

    starts_with_matches: List[Employee] = []
    contains_matches: List[Employee] = []
    email_matches: List[Employee] = []
    id_matches: List[Employee] = []

    for emp in employees_cache:
        name_lower = emp.name.lower()
        email_lower = emp.Email.lower()

        # 1) Name starts-with
        if name_lower.startswith(query):
            starts_with_matches.append(emp)

        # 2) Name contains (but not already counted above)
        elif query in name_lower:
            contains_matches.append(emp)

        # 3) Email contains
        if query in email_lower:
            email_matches.append(emp)

        # 4) ID contains (only if query is numeric)
        if query.isdigit() and query in str(emp.id):
            id_matches.append(emp)

    # Combine in priority order
    results = (
        starts_with_matches +
        contains_matches +
        email_matches +
        id_matches
    )

    # Remove duplicates while keeping order
    unique_results: List[Employee] = []
    seen_ids = set()

    for emp in results:
        if emp.id not in seen_ids:
            unique_results.append(emp)
            seen_ids.add(emp.id)

    return unique_results[:limit]


@app.get("/")
def root():
    return {
        "message": "Employee Autocomplete API running",
        "example": "/suggest?q=a"
    }
