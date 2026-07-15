# RMKCET Office System

A local web application for the Administrative Office: look up any student by
register number, generate Bonafide Certificates and Fee Receipts as PDFs, and
export custom reports (chosen fields, one student or many) as a PDF.

Your student data stays on your own computer — nothing is uploaded anywhere.

---

## 1. One-time setup

You need a computer with **Python 3.9 or newer** installed (any office PC or
laptop, Windows/Mac/Linux all work).

1. **Install Python** (skip if already installed): download from
   https://www.python.org/downloads/ — during installation on Windows, make
   sure to tick **"Add Python to PATH"**.

2. **Copy this whole folder** (`rmkcet_office_system`) onto the computer that
   will run the app — e.g. the AO's desktop.

3. **Open a Command Prompt / Terminal** in this folder:
   - Windows: open the folder in File Explorer, click the address bar, type
     `cmd`, press Enter.
   - Mac: right-click the folder → "New Terminal at Folder" (or use Finder's
     Services menu).

4. **Install the required libraries** (one-time, needs internet the first time):
   ```
   pip install -r requirements.txt
   ```

That's it — setup is done.

---

## 2. Running the app

In the same Command Prompt / Terminal, in this folder, run:

```
python app.py
```

You'll see a message like:

```
RMKCET Office System is running.
On this computer, open: http://localhost:5000
```

Open that address in any browser (Chrome/Edge) **on the same computer**.

### To use it from other office computers on the same network
Look at the terminal output for a line like `Running on http://192.168.x.x:5000`
— that's the address other computers on the same WiFi/LAN should type into
their browser. Leave this Command Prompt window open and running; closing it
stops the app for everyone.

To stop the app, click into the terminal window and press `Ctrl + C`.

---

## 3. First-time data check

The student data already loaded comes from the Excel sheet in
`data/students_master.xlsx` (2,428 students, all 42 columns from your
original file). If you ever get an updated master sheet from the exam
office or elsewhere:

1. Go to **Settings** in the app (top menu).
2. Under "Student Data", choose the new Excel file and click
   **"Re-import Student Data"**.

The app will rebuild its internal database from the new sheet. Your fee
structure and college-detail settings (below) are kept separately and won't
be affected.

---

## 4. Before generating certificates/receipts — set the Fee Structure

Go to **Settings** → **Fee Structure**. Fill in the amount for each fee head
(Tuition, Development, Training & Placement, Hostel, Breakfast & Lunch,
Materials & Books, Transport) for each year (I/II/III/IV), based on your
current fee circular. These numbers are what will appear on generated
Bonafide Certificates, and as the suggested starting amounts on Fee Receipts
(which you can still edit per receipt).

Also set the **Current Academic Year** once at the start of each academic
year (e.g. `2025` for "2025-26") — this is used to automatically work out
each student's year of study (I/II/III/IV) from their admission year.

---

## 5. Day-to-day use

The home page is now a dashboard: a welcome banner up top, then a grid of
clickable cards for every office function, then live statistics (total
students, departments, faculty members, active courses) computed from your
data.

- **Student Search** card / **Students** in the nav bar — type a register
  number or name, click the result to open the student's full page.
- From a student's page:
  - **Generate Bonafide Certificate** — fill in the reference number and
    date, pick the year, and download the PDF.
  - **Generate Fee Receipt** — fill in receipt number, date, mode of payment;
    amounts are pre-filled from your Fee Structure settings but you can
    change any of them before generating. The "Miscellaneous" block
    (Transport/Hostel/etc.) only appears as a second page if you enter an
    amount in at least one of those fields.
- **Fee Management** / **Bonafide Certificate** cards — same student search,
  just pre-aimed at the receipt or certificate flow so office staff land in
  the right place.
- **Student Records** / **Custom Reports** cards / **Reports** in the nav —
  tick up to 5–6 fields, filter students by branch/admission year/hostel-
  dayscholar/gender (or search by name), click "Load Matching Students", then
  click each student you want to include. One student selected produces a
  detail sheet; several produce a table — both as a single PDF.
- **Department Information** card — live headcounts and gender/hosteller
  breakdown per department, computed from your actual student data.
- **Analytics Dashboard** card — enrolment breakdowns by branch, admission
  year, gender, hosteller status, and quota, all computed live.
- **Attendance Management**, **Marks & Results**, and **Staff Management**
  cards are marked "Coming Soon" — there's no attendance/marks/staff data
  source yet, so rather than show fake numbers these are honest placeholders
  for a future phase.

### About the "Faculty Members" statistic
There's no faculty data in your student sheet, so this number doesn't
compute itself. Set it once in **Settings** and it'll show correctly on the
dashboard from then on — until you do, it shows 0 with a note rather than a
made-up figure.

---

## 6. Files in this folder

```
app.py                  the web application (routes/pages)
db.py                    reads the Excel sheet into a local database
pdf_gen.py               builds the Bonafide / Receipt / Report PDFs
num2words_inr.py         converts amounts to "Rupees in words"
data/
  students_master.xlsx   your student data (replace via Settings page)
  college.db             auto-built database (safe to delete; rebuilds from Excel)
  fee_structure.json      your saved fee amounts per year
  settings.json           college name/address/current academic year
assets/college_logo.png  crest used on generated PDFs
templates/, static/       web page layouts and styling
```

---

## 7. Notes / things worth knowing

- The Bonafide Certificate fee table currently shows every fee head that has
  a non-zero amount for that year in Settings. If Hostel fees don't apply to
  a day-scholar, just leave Hostel blank/0 in Settings, or edit the specific
  certificate's numbers by adjusting Settings beforehand.
- Register numbers are the unique key — if two rows ever share one, the
  import will still work but only the later row will "win". Worth a quick
  check in Excel if that's ever a concern.
- This runs as a simple local server, good for a handful of office PCs on one
  network. If RMKCET ever wants this properly hosted (accessible from
  anywhere, with logins per staff member, audit trail of who generated what),
  that's a bigger next step — happy to help with that separately if it comes up.
