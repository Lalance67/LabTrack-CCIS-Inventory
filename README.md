# LabTrack

A simple Windows desktop app for managing computer-lab inventory, issue reports,
and maintenance records. It uses Python Tkinter and MySQL.

## Features

- Dashboard reports and summary counts
- Searchable asset and issue lists
- Asset create, update, and delete
- Issue reporting and status/detail updates
- Maintenance logs with date, type, and asset filters
- Laboratory, category, and supplier management
- CSV report export

The included dataset generator creates demo records with generic faculty,
technician, and supplier names. Do not put real personal information or
credentials in sample data or source files.

## Requirements

- Windows 10 or newer
- Python 3.10 or newer
- MySQL Server 8.0 or newer
- MySQL Workbench (recommended for database setup)

## Setup

### 1. Get the project files

Download the repository ZIP from GitHub and extract it, or clone the repository:

```powershell
git clone <repository-url>
cd <repository-folder>
```

Open PowerShell in the extracted project folder. It should contain `app.py`,
`database.py`, `schema.sql`, and `generate_dataset.py`.

### 2. Install the Python dependency

Create a local Python environment and install the app dependency:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Create the database tables

Start MySQL Server, open MySQL Workbench, and connect to your local MySQL
instance. Open `schema.sql` using **File -> Open SQL Script**, then execute the
whole file with the lightning-bolt button. Refresh Schemas; the `labtrack`
database should contain six tables.

### 4. Create an app-only MySQL account

In the Workbench SQL editor, run the following using an administrator
connection. Replace `choose-a-strong-password` with a new password you choose.
This account is separate from MySQL `root` and receives access only to the
LabTrack database:

```sql
CREATE USER 'labtrack_app'@'localhost'
    IDENTIFIED BY 'choose-a-strong-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON labtrack.*
    TO 'labtrack_app'@'localhost';
```

If you already created this account and need to change its password, run:

```sql
ALTER USER 'labtrack_app'@'localhost'
    IDENTIFIED BY 'your-new-password';
```

The app connects to `127.0.0.1:3306` using `labtrack_app`. Never put your
password in `database.py` or commit it to GitHub.

### 5. Generate and import demo data

In PowerShell, generate the sample CSV files and set the password you chose for
`labtrack_app` in this terminal session:

```powershell
.\.venv\Scripts\python.exe generate_dataset.py
$env:LABTRACK_DB_PASSWORD = "your-labtrack-app-password"
.\.venv\Scripts\python.exe import_csvs.py
```

The importer preserves the generated IDs and imports tables in foreign-key
order. It checks all six destination tables first and stops without inserting
anything if any table already contains data. Run it only once against a fresh,
empty database. The generated CSV files are local demo data and are excluded
from GitHub by `.gitignore`.

### 6. Open the app

In that same PowerShell window, run:

```powershell
.\.venv\Scripts\python.exe app.py
```

If `LABTRACK_DB_PASSWORD` is not set, the app asks for the `labtrack_app`
password when it starts. The app does not save that password.

## Using the app

- **Dashboard & Reports:** filter reports by laboratory/category; view expiring
  warranties, inventory cost/count, and open repair tickets.
- **Assets:** search by tag/name/details, filter by status, double-click a row
  for its details, or add/update/delete an asset.
- **Issue Reports:** search/filter, log reports, update status, or edit the
  selected reporter and description.
- **Maintenance Logs:** filter by asset, type, and date range; use **Pick** for
  calendar date selection.
- **Reference Data:** manage laboratories, categories, and suppliers.

Press **Search** or Enter to apply an asset or issue search. Press **×** beside
the search field to clear the query and reset the status filter. Export buttons
save the currently displayed table to CSV.

## Back up and restore

In MySQL Workbench, use **Server -> Data Export**, select the `labtrack` schema
and its six tables, choose **Export to Self-Contained File**, and start export.
Keep database backups private and outside the project folder.

To restore, use **Server -> Data Import** and import the self-contained backup
into an empty schema. Do not restore over populated tables; verify the restored
database before pointing the app at it.

## Optional: build a Windows executable

From PowerShell in the project folder:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name LabTrack app.py
```

The output is `dist\LabTrack.exe`. Double-click it and enter the MySQL app
password when prompted. The executable contains the app, not MySQL Server or
your database. The executable and build files are excluded from GitHub; share
them separately only if you intend to distribute a Windows build.

## Keep the GitHub upload safe

`.gitignore` excludes local CSV data/exports, credentials, database backups,
Python caches, and executable build output. Before uploading, review the
GitHub file list and ensure no `.env` file, password, database backup, or local
CSV export is included. If a password is ever committed, change it immediately;
deleting it in a later commit does not remove it from Git history.
