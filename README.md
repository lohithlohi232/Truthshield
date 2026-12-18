# TruthShield AI

### AI-Powered Digital Forensics Screening System

**Analyze. Investigate. Verify.**

TruthShield AI is an AI-assisted digital forensics platform designed to perform preliminary screening of digital images and documents using artificial intelligence, metadata extraction, document inspection, and file integrity verification.

---

## Overview

Digital content can be manipulated, modified, or artificially generated. Identifying suspicious characteristics in digital evidence can be challenging.

TruthShield AI provides a unified platform to help users examine images and documents, review AI-generated observations, investigate suspicious visual content, and generate structured PDF reports.

The system integrates Google Gemini AI with digital file processing tools to support preliminary forensic screening.

> **Disclaimer:** TruthShield AI is an assistance tool for preliminary screening. Its results are not definitive forensic proof or legal conclusions. All findings require independent verification.

## Features

### Dashboard
- Centralized application dashboard.
- Overview of analysis activities.
- Summary of uploaded files and reports.
- Recent activity and statistics.

### Image Analysis
- Supports JPG, JPEG, PNG, and WEBP.
- Maximum upload size of 10 MB.
- Image metadata extraction.
- AI-assisted image screening using Google Gemini.
- Suspicious characteristic analysis.
- PDF report generation.

### Document Analysis
- Supports PDF, DOC, and DOCX.
- Maximum upload size of 10 MB.
- Document metadata extraction.
- Text extraction and content inspection.
- AI-assisted document screening.
- Downloadable analysis reports.

### Image Investigation
- Detailed visual examination of suspicious images.
- Scene and object observations.
- Identification of potentially relevant visual details.
- Structured investigation findings.

### Reports Management
- Centralized report management.
- PDF report generation.
- Report preview and download.
- Search and filtering.
- Analysis history.

### Settings
- Google Gemini API configuration.
- API connectivity checking.
- User-specific settings.
- Secure handling of sensitive configuration.

### Authentication and Profile
- User registration and login.
- JWT-based authentication.
- Password hashing.
- Protected application access.
- Profile management.

---

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js, JavaScript, Vite |
| Styling | Tailwind CSS |
| Icons | Lucide React |
| Charts | Recharts |
| Backend | Python, FastAPI |
| Database | MongoDB |
| AI Integration | Google Gemini API |
| Image Processing | Pillow |
| PDF Processing | PyMuPDF |
| Word Processing | python-docx |
| PDF Generation | ReportLab |
| Authentication | JWT, bcrypt |
| Configuration | python-dotenv |

---

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]

    C --> D[Authentication]
    C --> E[Image Processing]
    C --> F[Document Processing]
    C --> G[Image Investigation]

    E --> H[Google Gemini AI]
    F --> H
    G --> H

    C --> I[(MongoDB Database)]
    H --> I

    I --> J[Analysis Results]
    J --> K[PDF Report Generation]
    K --> L[Reports Management]
```

## Project Structure

```text
TruthShield-AI/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── .env.example
│
├── backend/
│   ├── app/
│   ├── uploads/
│   ├── generated_reports/
│   ├── requirements.txt
│   └── .env.example
│
├── README.md
└── .gitignore
```

*Refer to the actual project directory for the complete folder structure.*

---

## Installation and Setup

### Prerequisites

- Python 3.10+
- Node.js and npm
- MongoDB Community Server
- Git
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/lohithlohi232/Truthshield.git
cd TruthShield-AI
```

### 2. Backend Setup

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Create the environment file:

```powershell
Copy-Item .env.example .env
```

Configure your local environment variables according to the backend configuration.

Example:

```env
GEMINI_API_KEY=your_gemini_api_key
SECRET_KEY=your_secret_key
ENCRYPTION_SECRET=your_encryption_secret
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=truthshield_ai
```

Start MongoDB if it is not already running.

Start the FastAPI backend using the actual application entry point. The current backend port is `8001`.

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

Backend:

`http://127.0.0.1:8001`

API documentation:

`http://127.0.0.1:8001/docs`

### 3. Frontend Setup

Open another terminal:

```powershell
cd frontend

npm install
```

Configure the frontend API URL:

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
```

Start the frontend:

```powershell
npm run dev
```

Frontend:

`http://localhost:5173`

---

## Database

TruthShield AI uses MongoDB for application data storage.

**Database:** `truthshield_ai`

Main collections:

| Collection | Purpose |
|---|---|
| users | User account information |
| uploaded_files | Uploaded file records |
| analyses | Analysis information |
| reports | Generated report records |
| user_settings | User-specific configuration |

---

## Security

The platform incorporates security mechanisms such as:

- JWT-based authentication.
- Password hashing using bcrypt.
- Protected API endpoints.
- File type and size validation.
- Unique file naming.
- Secure API credential handling.
- User-specific data access.
- SHA-256 file integrity verification.

**SHA-256 verification:** A hash comparison can identify whether file contents have changed relative to a previously recorded hash. It does not independently prove the authenticity of a file.

---

## Screenshots

Add screenshots of the actual running application in this section.

| Module | Screenshot |
|---|---|
| Login | Add login screenshot |
| Dashboard | Add dashboard screenshot |
| Image Analysis | Add image analysis screenshot |
| Document Analysis | Add document analysis screenshot |
| Image Investigation | Add investigation screenshot |
| Reports | Add reports screenshot |
| Settings | Add settings screenshot |

Example:

```markdown
![TruthShield AI Dashboard](screenshots/dashboard.png)
```

---

## Limitations

- AI-generated observations may contain inaccuracies.
- Metadata may be missing or modified.
- AI screening cannot guarantee detection of every manipulated image or document.
- File integrity verification does not prove original authenticity.
- Professional forensic examination may be required for legal or investigative purposes.

## Future Enhancements

- Advanced image manipulation detection.
- Enhanced document forensic analysis.
- Additional AI model integrations.
- Advanced evidence comparison.
- Detailed audit logging.
- Improved forensic reporting.

---

## Author

**Lohith B**

Artificial Intelligence and Machine Learning

## GitHub Repository

[TruthShield AI – GitHub](https://github.com/lohithlohi232/Truthshield)

---

<p align="center">
  <strong>TruthShield AI</strong><br>
  Analyze. Investigate. Verify.
</p>
