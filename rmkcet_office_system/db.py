"""
Database layer for the RMKCET Office System.

Reads the master student Excel sheet and loads it into a local SQLite
database (data/college.db) keyed by Regno (register number). Re-run
import_excel() any time the office updates the master Excel sheet.
"""
import sqlite3
import os
import json
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "college.db")
EXCEL_PATH = os.path.join(BASE_DIR, "data", "students_master.xlsx")
FEE_STRUCTURE_PATH = os.path.join(BASE_DIR, "data", "fee_structure.json")
SETTINGS_PATH = os.path.join(BASE_DIR, "data", "settings.json")

# The sheet inside the workbook that holds one row per student.
STUDENT_SHEET_NAME = "UG-ALL(2022-2025-BATCH-LIST)"

# Human-friendly labels for the raw column headers found in the master sheet.
# Anything not listed here is still imported and shown, just using its raw name.
FIELD_LABELS = {
    "Regno": "Register Number",
    "APPNO": "Application Number",
    "ADMINYEAR": "Admission Year",
    "BRANCH": "Branch",
    "NAME": "Student Name",
    "FATHERNAME": "Father's Name",
    "MOTHERNAME": "Mother's Name",
    "BG": "Blood Group",
    "CASTE": "Caste",
    "COMMUNITY": "Community",
    "LANGUAGEE": "Mother Tongue",
    "OCUPATION": "Parent Occupation",
    "INCOME": "Annual Income",
    "SEX": "Gender",
    "HD": "Hosteller / Day Scholar",
    "dob": "Date of Birth",
    "GOVTMANGT": "Quota (Govt/Management)",
    "REGULARLATERAL": "Regular / Lateral Entry",
    "PARADDRESS": "Permanent Address",
    "TELENO": "Phone Number",
    "MOBILENO": "Mobile Number",
    "COMADDRESS": "Communication Address",
    "COMTELENO": "Communication Phone",
    "COMUMOBNUMBER": "Communication Mobile",
    "BUSROUTENO": "Bus Route Number",
    "DESTINATION": "Bus Destination",
    "CONSTRIUMNO": "Consortium Number",
    "TNEANO": "TNEA Number",
    "TNEADATE": "TNEA Date",
    "TNEAAMT": "TNEA Amount",
    "HSCNUMBER": "HSC Number",
    "DIPNUMBER": "Diploma Number",
    "HSCCERTIFICATENO": "HSC Certificate Number",
    "DIPLOMACERTIFICATENO": "Diploma Certificate Number",
    "FIRSTGRADUATE": "First Graduate",
    "Aadhar": "Aadhar Number",
    "hscdip_qryualex": "Qualifying Exam (HSC/Diploma)",
    "hscmrk_phymrkob": "Physics Mark",
    "hscmrk_chemrkob": "Chemistry Mark",
    "hscmatmrk_matmrkob": "Maths Mark",
    "hscmrk_overtotmrk": "Overall Total Mark",
    "hscmrk_overper": "Overall Percentage",
}

DEFAULT_FEE_STRUCTURE = {
    "I": {"tuition": 0, "development": 0, "tp": 0, "hostel": 0,
          "breakfast_lunch": 0, "materials_books": 0, "transport": 0},
    "II": {"tuition": 125000, "development": 5000, "tp": 15000, "hostel": 0,
           "breakfast_lunch": 17000, "materials_books": 10000, "transport": 34100},
    "III": {"tuition": 0, "development": 0, "tp": 0, "hostel": 0,
            "breakfast_lunch": 0, "materials_books": 0, "transport": 0},
    "IV": {"tuition": 0, "development": 0, "tp": 0, "hostel": 0,
           "breakfast_lunch": 0, "materials_books": 0, "transport": 0},
}

DEFAULT_SETTINGS = {
    "current_academic_year_start": 2025,  # e.g. 2025 means "2025-26" academic year
    "college_name": "R.M.K. COLLEGE OF ENGINEERING AND TECHNOLOGY",
    "college_subtitle": '(An Autonomous Institution)',
    "college_accreditation": 'All UG Programmes Accredited by NBA & Accredited by NAAC with "A"',
    "college_address": "R.S.M. Nagar, Puduvoyal-601 206.",
    "faculty_count": 0,
}


def ensure_dirs():
    os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)


def load_json(path, default):
    ensure_dirs()
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(default, f, indent=2)
        return default
    with open(path) as f:
        return json.load(f)


def save_json(path, data):
    ensure_dirs()
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def get_fee_structure():
    return load_json(FEE_STRUCTURE_PATH, DEFAULT_FEE_STRUCTURE)


def set_fee_structure(data):
    save_json(FEE_STRUCTURE_PATH, data)


def get_settings():
    return load_json(SETTINGS_PATH, DEFAULT_SETTINGS)


def set_settings(data):
    save_json(SETTINGS_PATH, data)


def get_columns():
    """Return list of (raw_column_name, friendly_label) in sheet order."""
    conn = get_conn()
    cur = conn.execute("PRAGMA table_info(students)")
    cols = [row[1] for row in cur.fetchall()]
    conn.close()
    return [(c, FIELD_LABELS.get(c, c)) for c in cols]


def import_excel(excel_path=None):
    """(Re)build the SQLite database from the master Excel sheet."""
    excel_path = excel_path or EXCEL_PATH
    ensure_dirs()
    xl = pd.ExcelFile(excel_path)
    sheet_name = STUDENT_SHEET_NAME if STUDENT_SHEET_NAME in xl.sheet_names else xl.sheet_names[-1]
    df = xl.parse(sheet_name)

    # Normalize column names (strip whitespace)
    df.columns = [str(c).strip() for c in df.columns]

    # Drop fully-empty rows (no register number)
    if "Regno" not in df.columns:
        raise ValueError("Could not find a 'Regno' column in the sheet.")
    df = df.dropna(subset=["Regno"])
    df["Regno"] = df["Regno"].astype("int64").astype(str)

    # Convert date-like columns to ISO strings for storage
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d")

    # Columns pandas reads as float purely because of blank cells elsewhere
    # (phone numbers, application numbers, etc.) should store as whole numbers,
    # not "9840757011.0" - use nullable Int64 so blanks stay blank.
    for col in df.columns:
        if col == "Regno":
            continue
        if pd.api.types.is_float_dtype(df[col]):
            non_null = df[col].dropna()
            if len(non_null) and (non_null == non_null.round()).all():
                df[col] = df[col].astype("Int64")

    # Replace NaN with None for clean SQLite storage
    df = df.where(pd.notnull(df), None)

    conn = sqlite3.connect(DB_PATH)
    df.to_sql("students", conn, if_exists="replace", index=False)
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_regno ON students(Regno)")
    conn.commit()
    conn.close()
    return len(df)


def get_conn():
    ensure_dirs()
    if not os.path.exists(DB_PATH):
        import_excel()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_student(regno):
    conn = get_conn()
    row = conn.execute("SELECT * FROM students WHERE Regno = ?", (str(regno),)).fetchone()
    conn.close()
    return dict(row) if row else None


def search_students(query, limit=25):
    """Search by register number (partial) or name (partial, case-insensitive)."""
    conn = get_conn()
    q = f"%{query.strip()}%"
    rows = conn.execute(
        "SELECT Regno, NAME, BRANCH, ADMINYEAR FROM students "
        "WHERE Regno LIKE ? OR NAME LIKE ? ORDER BY NAME LIMIT ?",
        (q, q, limit)
    ).fetchall()
    conn.close()
    results = [dict(r) for r in rows]
    for r in results:
        if r.get("NAME"):
            r["NAME"] = " ".join(str(r["NAME"]).split())
    return results


def filter_students(branch=None, admin_year=None, hd=None, sex=None, name_query=None):
    conn = get_conn()
    clauses = []
    params = []
    if branch:
        clauses.append("BRANCH = ?")
        params.append(branch)
    if admin_year:
        clauses.append("ADMINYEAR = ?")
        params.append(admin_year)
    if hd:
        clauses.append("HD = ?")
        params.append(hd)
    if sex:
        clauses.append("SEX = ?")
        params.append(sex)
    if name_query:
        clauses.append("(NAME LIKE ? OR Regno LIKE ?)")
        params.extend([f"%{name_query}%", f"%{name_query}%"])
    sql = "SELECT * FROM students"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY BRANCH, ADMINYEAR, NAME"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    results = [dict(r) for r in rows]
    for r in results:
        if r.get("NAME"):
            r["NAME"] = " ".join(str(r["NAME"]).split())
    return results


def distinct_values(column):
    conn = get_conn()
    rows = conn.execute(
        f"SELECT DISTINCT {column} FROM students WHERE {column} IS NOT NULL ORDER BY {column}"
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


def year_of_study(admin_year, current_academic_year_start):
    """Compute year of study (1-4) from admission year and configured current academic year."""
    try:
        y = int(current_academic_year_start) - int(admin_year) + 1
    except (TypeError, ValueError):
        return None
    if y < 1 or y > 5:
        return None
    return y


YEAR_ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}


def _extract_dept_code(branch):
    """'BE-CSE(CS)' -> 'CSE', 'BE-ECE' -> 'ECE', 'B.TECH-AD' -> 'AD'."""
    if not branch:
        return "Unknown"
    b = str(branch)
    if "-" in b:
        b = b.split("-", 1)[1]
    b = b.split("(")[0].strip()
    return b or "Unknown"


DEPT_FULL_NAMES = {
    "CSE": "Computer Science & Engineering",
    "ECE": "Electronics & Communication Engineering",
    "EEV": "Electrical & Electronics Engineering (EEV)",
    "AD": "Artificial Intelligence & Data Science",
}


def get_dashboard_stats():
    """Real, computed stats for the homepage - no fabricated numbers."""
    conn = get_conn()
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    branches = [r[0] for r in conn.execute(
        "SELECT DISTINCT BRANCH FROM students WHERE BRANCH IS NOT NULL").fetchall()]
    conn.close()
    dept_codes = sorted(set(_extract_dept_code(b) for b in branches))
    settings = get_settings()
    return {
        "total_students": total_students,
        "departments": len(dept_codes),
        "active_courses": len(branches),
        "faculty_members": settings.get("faculty_count", 0),
    }


def get_department_breakdown():
    """Real per-department counts (student count, gender split, hosteller split)."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT BRANCH, SEX, HD, COUNT(*) as cnt FROM students "
        "WHERE BRANCH IS NOT NULL GROUP BY BRANCH, SEX, HD"
    ).fetchall()
    conn.close()

    depts = {}
    for r in rows:
        code = _extract_dept_code(r["BRANCH"])
        d = depts.setdefault(code, {
            "code": code, "full_name": DEPT_FULL_NAMES.get(code, code),
            "programmes": set(), "total": 0, "male": 0, "female": 0,
            "hostel": 0, "dayscholar": 0,
        })
        d["programmes"].add(r["BRANCH"])
        d["total"] += r["cnt"]
        if r["SEX"] == "Male":
            d["male"] += r["cnt"]
        elif r["SEX"] == "Female":
            d["female"] += r["cnt"]
        if r["HD"] == "Hostel":
            d["hostel"] += r["cnt"]
        elif r["HD"] == "Dayscholar":
            d["dayscholar"] += r["cnt"]

    result = sorted(depts.values(), key=lambda d: -d["total"])
    for d in result:
        d["programmes"] = sorted(d["programmes"])
    return result


def get_analytics_data():
    """Real distributions computed from the student data for the analytics page."""
    conn = get_conn()
    by_branch = conn.execute(
        "SELECT BRANCH, COUNT(*) c FROM students WHERE BRANCH IS NOT NULL "
        "GROUP BY BRANCH ORDER BY c DESC").fetchall()
    by_year = conn.execute(
        "SELECT ADMINYEAR, COUNT(*) c FROM students WHERE ADMINYEAR IS NOT NULL "
        "GROUP BY ADMINYEAR ORDER BY ADMINYEAR").fetchall()
    by_gender = conn.execute(
        "SELECT SEX, COUNT(*) c FROM students WHERE SEX IS NOT NULL "
        "GROUP BY SEX").fetchall()
    by_hd = conn.execute(
        "SELECT HD, COUNT(*) c FROM students WHERE HD IS NOT NULL "
        "GROUP BY HD").fetchall()
    by_quota = conn.execute(
        "SELECT GOVTMANGT, COUNT(*) c FROM students WHERE GOVTMANGT IS NOT NULL "
        "GROUP BY GOVTMANGT").fetchall()
    conn.close()
    return {
        "by_branch": [dict(r) for r in by_branch],
        "by_year": [dict(r) for r in by_year],
        "by_gender": [dict(r) for r in by_gender],
        "by_hd": [dict(r) for r in by_hd],
        "by_quota": [dict(r) for r in by_quota],
    }
