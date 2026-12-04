# Visual Task Factory

**AI-Powered Visual Reasoning Benchmark & Evaluation Platform**  
Built for **Innodata Frontier AI Hackathon 2026 – Track 2: Visual Task Factory**.

Visual Task Factory automatically generates synthetic visual reasoning tasks (Bar Charts, Pie Charts, Line Graphs, Data Tables, and Flowcharts), creates multi-step questions grounded in structured source datasets, independently verifies ground-truth answers in Python, supports user image uploads with manual ground-truth review, evaluates AI vision models (Google Gemini Vision + local Demo Simulator), and exports full CSV and PDF evaluation reports.

---

## Key Features

1. **Synthetic Visual Generation Engine** (`Matplotlib` + `Pillow` + `NumPy`)
   - **Bar Charts**: Simple, Multiple, Horizontal, Grouped, Stacked
   - **Pie Charts**: Basic, Multi-Category, Percentage-based
   - **Line Graphs**: Single-line, Multi-line, Trends, Peaks/Minima, Intersections
   - **Data Tables**: Numerical, Comparison, Sales, Student Performance, Missing Values
   - **Flowcharts**: Process and Decision flowcharts with conditional branches
   - Supports both **auto-randomized generation** and **custom chart data builder**.

2. **Grounded Question Generation**
   - Generates **Easy**, **Medium**, and **Hard** questions across 8 reasoning types:
     `object_identification`, `value_extraction`, `comparison`, `counting`, `mathematical_reasoning`, `relationship_understanding`, `trend_analysis`, `multi_step_reasoning`.

3. **Independent Python Verification Engine**
   - Never relies on AI output as the sole source of ground truth.
   - Re-computes answers programmatically from stored `ImageSourceDataset` JSON records.
   - Logs verification status (`verified`, `corrected`, `failed`, `pending_manual_review`, `manually_verified`), step-by-step explanations, and mismatch details.

4. **User Image Upload & Manual Review**
   - Drag-and-drop PNG/JPG/JPEG upload with Pillow validation and 10 MB size guard.
   - Optional AI image analysis + candidate question generation, with explicit manual ground-truth approval workflow.

5. **Modular AI Vision Evaluation & Analytics**
   - Integrates **Google Gemini Vision** (`gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`) via `google-genai` with timeout and API-key error handling.
   - Includes a clearly labelled **Demo Simulator (`demo_mock`)** for offline pipeline testing without fabricating real AI results.
   - Computes Exact Match Accuracy, Numerical Accuracy (with configurable tolerance), Category/Difficulty/Reasoning breakdowns, Model Comparison, Strengths & Weaknesses, and CSV/PDF reports.

---

## Project Structure

```text
Visual-Task-Factory/
├── .env.example
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              # FastAPI app + CORS + static image serving
│   │   ├── config.py            # Environment & path configuration
│   │   ├── database.py          # SQLite + SQLAlchemy setup
│   │   ├── models.py            # 7 ORM tables
│   │   ├── schemas.py           # Pydantic validation schemas
│   │   ├── api/routes.py        # REST API endpoints
│   │   ├── generators/          # Bar, Pie, Line, Table, Flowchart generators
│   │   ├── questions/           # Grounded question generator
│   │   ├── verification/        # Independent Python verification engine
│   │   ├── ai/                  # Modular Vision providers (Gemini + Demo Simulator)
│   │   ├── evaluation/          # Accuracy & error analysis engine
│   │   └── export/              # CSV & ReportLab PDF exporters
│   └── tests/                   # End-to-end pytest suites
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── api/client.js
        ├── components/
        └── pages/               # 9 SaaS dashboard views
```

---

## Setup & Running Locally

### 1. Environment Configuration
Copy `.env.example` to `.env` (or `backend/.env`) and optionally add your Google Gemini API key:
```bash
cp .env.example .env
```
Variables:
- `GEMINI_API_KEY`: Your Google Gemini API key (leave empty if using Demo Simulator or manual workflows).
- `DEFAULT_AI_PROVIDER`: `gemini`
- `DEFAULT_GEMINI_MODEL`: `gemini-2.5-flash`

### 2. Backend Setup (FastAPI + SQLite)
```powershell
cd backend
.\venv\Scripts\activate      # or: python -m venv venv && .\venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/generate-images` | Generate synthetic or custom-data visual tasks |
| `GET` | `/api/images` | List stored images with filters |
| `GET` | `/api/images/{id}` | Get image metadata & structured source dataset |
| `DELETE` | `/api/images/{id}` | Delete image and associated records |
| `POST` | `/api/upload-image` | Upload & validate PNG/JPG/JPEG image |
| `POST` | `/api/images/{id}/analyze` | AI understanding & candidate questions for uploads |
| `POST` | `/api/generate-questions` | Generate grounded reasoning questions |
| `POST` | `/api/questions/manual` | Add a custom question to an image |
| `GET` | `/api/questions/{image_id}` | List questions (use `all` for all questions) |
| `POST` | `/api/verify-answers` | Run independent Python verification engine |
| `POST` | `/api/manual-verify-answer` | Human review & ground-truth approval |
| `POST` | `/api/check-answer` | Verify a submitted candidate answer against GT |
| `POST` | `/api/evaluate-model` | Evaluate AI vision model (`gemini` or `demo_mock`) |
| `GET` | `/api/evaluation-results` | Fetch evaluation metrics & detailed results |
| `GET` | `/api/dashboard-stats` | Aggregated KPIs, distributions, model comparison |
| `GET` | `/api/export-report` | Download CSV (`?format=csv`) or PDF (`?format=pdf`) |
| `GET` | `/api/providers` | List registered vision providers |
| `GET/POST` | `/api/settings/provider` | View or update runtime Gemini & tolerance settings |

---

## Running Tests

### Backend Tests (`pytest`)
```powershell
.\backend\venv\Scripts\python.exe -m pytest backend/tests -v
```

### Frontend Production Build Check
```powershell
cd frontend
npm run build
```
