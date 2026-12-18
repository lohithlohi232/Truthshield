# TruthShield AI – An AI-Based Digital Forensics Screening System

TruthShield AI is a full-stack local web application for preliminary AI-assisted digital forensics screening. Authenticated users can upload images and documents, extract programmatic metadata, run preliminary screening or scene-level investigation with the Google Gemini API, and generate downloadable ReportLab PDF reports stored alongside MongoDB records.

> **Disclaimer:** TruthShield AI provides preliminary AI-assisted screening observations and programmatic metadata extraction to support human review. Screening outputs and investigative leads are **not** definitive forensic proof or legal authenticity verdicts.

---

## Key Modules

1. **Dashboard** – Live per-user analytics from MongoDB, Recharts module overview bar chart, quick-access launch cards, and real-time Backend/MongoDB/Gemini connection status.
2. **Image Analysis** – Upload JPG/JPEG/PNG/WEBP (max 10 MB), extract EXIF/GPS/software metadata with Pillow, perform Gemini visual screening, and generate a dedicated Image Analysis PDF report.
3. **Document Analysis** – Upload PDF/DOC/DOCX (max 10 MB), extract document properties and content (PyMuPDF, `python-docx`, `olefile` + optional LibreOffice headless conversion for legacy `.doc`), preview in-app, screen with Gemini, and generate a Document Analysis PDF report.
4. **Image Investigation** – Separate scene-examination workflow generating structured visible observations, object/evidence breakdowns, non-identifying visible person descriptions, cautious investigation leads, and an Investigation PDF report.
5. **Reports** – Central searchable, filterable repository for all generated PDFs with inline preview and authenticated PDF download.
6. **Settings** – Real-time connection diagnostics (Backend, API, MongoDB, Gemini) and encrypted user-level custom/backup Gemini API key configuration with automatic fallback.
7. **Profile** – Manage full name, email, profile picture, and bcrypt-hashed password.

---

## 1. Required Software (Windows 11)

Install the following on Windows 11 before running the application:

- **Python 3.11+** (tested with Python 3.14) — [python.org](https://www.python.org/downloads/)
- **Node.js 20+ (LTS)** and **npm** — [nodejs.org](https://nodejs.org/)
- **MongoDB Community Server (Local)** — [mongodb.com/try/download/community](https://www.mongodb.com/try/download/community)
- *(Optional, recommended for full legacy `.doc` text conversion)* **LibreOffice** — [libreoffice.org](https://www.libreoffice.org/download/download-libreoffice/) (If LibreOffice is absent, TruthShield AI uses its built-in OLE2 binary stream metadata & text fallback.)

---

## 2. MongoDB Local Installation & Startup (Windows 11)

1. Download and run the **MongoDB Community Server** `.msi` installer for Windows, choosing the **"Install MongoDB as a Service"** option.
2. Verify the MongoDB Windows service is running in an elevated PowerShell terminal:
   ```powershell
   Get-Service -Name MongoDB
   ```
   If stopped, start it:
   ```powershell
   Start-Service -Name MongoDB
   ```
3. MongoDB will listen on `mongodb://localhost:27017` and TruthShield AI uses database `truthshield_ai`.

---

## 3. Python Environment & Backend Setup

Open PowerShell in `TruthShield-AI`:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## 4. Configuring `backend\.env` and Gemini API Key

1. Copy `.env.example` to `.env` inside `backend/` (if not already present):
   ```powershell
   Copy-Item .env.example .env
   ```
2. Edit `backend\.env` with your configuration:
   ```env
   MONGODB_URL=mongodb://localhost:27017
   DATABASE_NAME=truthshield_ai

   GEMINI_API_KEY=your_primary_gemini_api_key

   SECRET_KEY=replace_with_a_long_random_secret_key
   ENCRYPTION_SECRET=replace_with_a_separate_long_random_encryption_secret
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=60

   MAX_FILE_SIZE=10485760
   CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
   ```
3. **Adding your Gemini API Key:**
   - Replace `your_primary_gemini_api_key` in `backend\.env` with a valid key from [Google AI Studio](https://aistudio.google.com/), **OR**
   - Sign into the app, open **Settings**, test your Gemini API key, and click **Add / Update API Key** to encrypt and store it per user on the backend (no server restart required).

> **Security Note:** Never commit `backend\.env` or expose API keys to the frontend.

---

## 5. Frontend Setup

Open a second PowerShell window in `TruthShield-AI\frontend`:

```powershell
cd frontend
Copy-Item .env.example .env -ErrorAction SilentlyContinue
npm install
```

Ensure `frontend\.env` points to the FastAPI backend:
```env
VITE_API_BASE_URL=http://localhost:8000
```

---

## 6. Running the Application (Windows 11)

### Start the FastAPI Backend (Terminal 1)
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Backend API docs will be available at `http://127.0.0.1:8000/docs`.

### Start the React Frontend (Terminal 2)
```powershell
cd frontend
npm run dev
```

### Open the Application
Open your browser and navigate to:
**http://localhost:5173**

Register a new account on the **Create Account** page to begin.

---

## 7. Running Backend Automated Tests

From the `TruthShield-AI` root directory:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests -v
```

---

## 8. Supported File Formats & Limits

- **Image Analysis & Image Investigation:** `JPG`, `JPEG`, `PNG`, `WEBP`
- **Document Analysis:** `PDF`, `DOC`, `DOCX`
- **Maximum Upload Size:** **10 MB** (`10,485,760` bytes) per file

---

## 9. Local Storage Locations

- **Uploaded Images:** `backend/uploads/images/`
- **Uploaded Documents:** `backend/uploads/documents/`
- **Profile Avatars:** `backend/uploads/avatars/`
- **Image Analysis PDFs:** `backend/generated_reports/image_analysis/`
- **Document Analysis PDFs:** `backend/generated_reports/document_analysis/`
- **Image Investigation PDFs:** `backend/generated_reports/image_investigation/`

All uploaded files and generated reports are protected behind authenticated, owner-verified backend endpoints.

---

## 10. Troubleshooting Common Errors

- **MongoDB shows `Disconnected` in Settings:**
  Ensure MongoDB Community Server is installed and running (`Start-Service MongoDB`) on `localhost:27017`, and verify `MONGODB_URL` in `backend\.env`.
- **Gemini API shows `Disconnected` or returns quota/auth errors:**
  Verify `GEMINI_API_KEY` in `backend\.env` is valid and not a placeholder, or enter a working backup/custom Gemini API key in **Settings** and click **Test Connection** / **Add / Update API Key**.
- **Backend fails on startup with `Missing required environment variable`:**
  Check that `backend\.env` exists and `SECRET_KEY`, `ENCRYPTION_SECRET`, `MONGODB_URL`, and `DATABASE_NAME` do not contain placeholder values.
- **CORS error in browser console:**
  Verify you are opening the frontend at `http://localhost:5173` (or `http://127.0.0.1:5173`) and that `CORS_ORIGINS` in `backend\.env` matches.
- **Legacy `.doc` files show OLE fallback extraction note:**
  Install LibreOffice on Windows 11 if full headless `.doc` text conversion is desired; otherwise TruthShield AI safely extracts OLE2 metadata and readable text streams automatically.
