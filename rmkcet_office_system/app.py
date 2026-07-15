import os
import io
from datetime import date
from flask import (Flask, render_template, request, redirect, url_for,
                    send_file, jsonify, flash)

import db
import pdf_gen

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
app.secret_key = "rmkcet-office-system-local-key"

FILTER_COLUMNS = ["BRANCH", "ADMINYEAR", "HD", "SEX"]

COMING_SOON_MODULES = {
    "attendance": {
        "title": "Attendance Management",
        "description": "Daily attendance tracking per class and student is planned for a future phase "
                        "once attendance data is available in the system.",
    },
    "results": {
        "title": "Marks & Results",
        "description": "Marks entry and result processing will appear here once exam/marks data "
                        "is integrated into the system.",
    },
    "staff": {
        "title": "Staff Management",
        "description": "Faculty and staff records will appear here once a staff data source "
                        "is added to the system.",
    },
}


@app.route("/")
def index():
    stats = db.get_dashboard_stats()
    return render_template("index.html", stats=stats)


@app.route("/students/search")
def students_search():
    purpose = request.args.get("purpose", "search")
    return render_template("students_search.html", purpose=purpose)


@app.route("/departments")
def departments():
    breakdown = db.get_department_breakdown()
    stats = db.get_dashboard_stats()
    return render_template("departments.html", breakdown=breakdown, stats=stats)


@app.route("/analytics")
def analytics():
    data = db.get_analytics_data()
    stats = db.get_dashboard_stats()
    return render_template("analytics.html", data=data, stats=stats)


@app.route("/module/<key>")
def coming_soon(key):
    info = COMING_SOON_MODULES.get(key)
    if not info:
        return redirect(url_for("index"))
    return render_template("coming_soon.html", **info)


@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])
    return jsonify(db.search_students(q))


@app.route("/student/<regno>")
def student_detail(regno):
    student = db.get_student(regno)
    if not student:
        flash(f"No student found with register number {regno}", "error")
        return redirect(url_for("students_search"))
    columns = db.get_columns()
    settings = db.get_settings()
    yos = db.year_of_study(student.get("ADMINYEAR"), settings.get("current_academic_year_start"))
    year_roman = db.YEAR_ROMAN.get(yos, "")
    return render_template("student.html", student=student, columns=columns,
                           year_roman=year_roman, settings=settings)


# ---------------------------------------------------------------------------
# BONAFIDE CERTIFICATE
# ---------------------------------------------------------------------------

@app.route("/bonafide/<regno>", methods=["GET", "POST"])
def bonafide(regno):
    student = db.get_student(regno)
    if not student:
        flash(f"No student found with register number {regno}", "error")
        return redirect(url_for("students_search", purpose="bonafide"))
    settings = db.get_settings()
    yos = db.year_of_study(student.get("ADMINYEAR"), settings.get("current_academic_year_start"))
    default_year_roman = db.YEAR_ROMAN.get(yos, "II")
    ay_start = settings.get("current_academic_year_start")
    default_academic_year = f"{ay_start}-{str(ay_start + 1)[-2:]}" if ay_start else ""

    if request.method == "POST":
        ref_no = request.form.get("ref_no")
        cert_date = request.form.get("cert_date")
        academic_year = request.form.get("academic_year")
        year_roman = request.form.get("year_roman")
        purpose = request.form.get("purpose")
        pdf_bytes = pdf_gen.generate_bonafide(regno, ref_no, cert_date, academic_year,
                                               year_roman, purpose)
        return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf",
                          as_attachment=True,
                          download_name=f"Bonafide_{regno}.pdf")

    return render_template("bonafide_form.html", student=student,
                           default_year_roman=default_year_roman,
                           default_academic_year=default_academic_year,
                           today=date.today().strftime("%d.%m.%Y"))


# ---------------------------------------------------------------------------
# FEE RECEIPT
# ---------------------------------------------------------------------------

MAIN_PARTICULARS = pdf_gen.MAIN_PARTICULARS
MISC_PARTICULARS = pdf_gen.MISC_PARTICULARS


@app.route("/receipt/<regno>", methods=["GET", "POST"])
def receipt(regno):
    student = db.get_student(regno)
    if not student:
        flash(f"No student found with register number {regno}", "error")
        return redirect(url_for("students_search", purpose="fee"))
    settings = db.get_settings()
    yos = db.year_of_study(student.get("ADMINYEAR"), settings.get("current_academic_year_start"))
    year_roman = db.YEAR_ROMAN.get(yos, "")
    fee_structure = db.get_fee_structure()
    fees = fee_structure.get(year_roman, {})

    branch = student.get("BRANCH", "")
    degree = "B.E" if str(branch).startswith("BE") else ("B.TECH" if str(branch).startswith("B.TECH") else "")
    default_degree_year = f"{degree}-{year_roman}" if year_roman else degree

    if request.method == "POST":
        receipt_no = request.form.get("receipt_no")
        receipt_date = request.form.get("receipt_date")
        mode_of_pymt = request.form.get("mode_of_pymt")
        degree_year = request.form.get("degree_year")

        main_amounts = {p: float(request.form.get(f"main_{i}", 0) or 0)
                         for i, p in enumerate(MAIN_PARTICULARS)}
        misc_amounts = {p: float(request.form.get(f"misc_{i}", 0) or 0)
                        for i, p in enumerate(MISC_PARTICULARS)}

        pdf_bytes = pdf_gen.generate_fee_receipt(regno, receipt_no, receipt_date, mode_of_pymt,
                                                   degree_year, main_amounts, misc_amounts)
        return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf",
                          as_attachment=True,
                          download_name=f"Receipt_{regno}_{receipt_no}.pdf")

    # Pre-fill suggested amounts from the fee structure for this year
    main_defaults = {
        "Tuition Fee": fees.get("tuition", 0),
        "Development Fee": fees.get("development", 0),
        "Training and Placement": fees.get("tp", 0),
        "Caution Deposit": 0,
    }
    misc_defaults = {
        "Breakfast & Lunch Fee": fees.get("breakfast_lunch", 0),
        "Transport": fees.get("transport", 0),
        "Online Materials and Books": fees.get("materials_books", 0),
        "Hostel": fees.get("hostel", 0),
    }

    return render_template("receipt_form.html", student=student,
                           main_particulars=MAIN_PARTICULARS, misc_particulars=MISC_PARTICULARS,
                           main_defaults=main_defaults, misc_defaults=misc_defaults,
                           default_degree_year=default_degree_year,
                           today=date.today().strftime("%d.%m.%Y"))


# ---------------------------------------------------------------------------
# CUSTOM REPORT
# ---------------------------------------------------------------------------

@app.route("/custom-report")
def custom_report():
    columns = db.get_columns()
    branches = db.distinct_values("BRANCH")
    admin_years = db.distinct_values("ADMINYEAR")
    return render_template("custom_report.html", columns=columns,
                           branches=branches, admin_years=admin_years)


@app.route("/api/filter-students")
def api_filter_students():
    branch = request.args.get("branch") or None
    admin_year = request.args.get("admin_year") or None
    hd = request.args.get("hd") or None
    sex = request.args.get("sex") or None
    name_query = request.args.get("q") or None
    students = db.filter_students(branch=branch, admin_year=admin_year, hd=hd,
                                   sex=sex, name_query=name_query)
    return jsonify([{"Regno": s["Regno"], "NAME": s["NAME"], "BRANCH": s["BRANCH"]}
                     for s in students])


@app.route("/custom-report/generate", methods=["POST"])
def custom_report_generate():
    fields = request.form.getlist("fields")
    regnos = request.form.getlist("regnos")
    if not fields:
        flash("Please select at least one field.", "error")
        return redirect(url_for("custom_report"))
    if not regnos:
        flash("Please select at least one student.", "error")
        return redirect(url_for("custom_report"))

    if len(regnos) == 1:
        pdf_bytes = pdf_gen.generate_custom_report_single(regnos[0], fields)
        name = f"Student_Report_{regnos[0]}.pdf"
    else:
        pdf_bytes = pdf_gen.generate_custom_report_table(regnos, fields)
        name = f"Student_Report_{len(regnos)}_students.pdf"

    return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf",
                      as_attachment=True, download_name=name)


# ---------------------------------------------------------------------------
# SETTINGS (fee structure + re-import Excel)
# ---------------------------------------------------------------------------

@app.route("/settings", methods=["GET", "POST"])
def settings_page():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "save_fees":
            fee_structure = db.get_fee_structure()
            for year_roman in ["I", "II", "III", "IV"]:
                for key in ["tuition", "development", "tp", "hostel",
                            "breakfast_lunch", "materials_books", "transport"]:
                    field_name = f"{year_roman}_{key}"
                    val = request.form.get(field_name, 0)
                    try:
                        val = float(val or 0)
                    except ValueError:
                        val = 0
                    fee_structure.setdefault(year_roman, {})[key] = val
            db.set_fee_structure(fee_structure)
            flash("Fee structure updated.", "success")
        elif action == "save_settings":
            settings = db.get_settings()
            settings["current_academic_year_start"] = int(request.form.get("current_academic_year_start"))
            settings["college_name"] = request.form.get("college_name")
            settings["college_subtitle"] = request.form.get("college_subtitle")
            settings["college_accreditation"] = request.form.get("college_accreditation")
            settings["college_address"] = request.form.get("college_address")
            try:
                settings["faculty_count"] = int(request.form.get("faculty_count") or 0)
            except ValueError:
                settings["faculty_count"] = 0
            db.set_settings(settings)
            flash("Settings updated.", "success")
        elif action == "reimport":
            file = request.files.get("excel_file")
            if file and file.filename:
                save_path = os.path.join(BASE_DIR, "data", "students_master.xlsx")
                file.save(save_path)
            try:
                n = db.import_excel()
                flash(f"Imported {n} student records from the Excel sheet.", "success")
            except Exception as e:
                flash(f"Import failed: {e}", "error")
        return redirect(url_for("settings_page"))

    fee_structure = db.get_fee_structure()
    settings = db.get_settings()
    conn = db.get_conn()
    count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    conn.close()
    return render_template("settings.html", fee_structure=fee_structure,
                           settings=settings, student_count=count)


if __name__ == "__main__":
    db.ensure_dirs()
    if not os.path.exists(db.DB_PATH):
        db.import_excel()
    print("\n  RMKCET Office System is running.")
    print("  On this computer, open:  http://localhost:5000")
    print("  On other office computers (same WiFi/network), open the address shown below as 'Running on http://...:5000'\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
