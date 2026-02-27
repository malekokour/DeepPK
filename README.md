# DeepPK — Neural ODE Pharmacokinetic Model Builder

A modern web application for pharmacokinetic (PK) modeling that combines classical compartmental models with hybrid Neural Ordinary Differential Equations (Neural ODEs). Built for pharmacometricians, clinical pharmacologists, and pharmaceutical researchers.

![DeepPK](https://img.shields.io/badge/DeepPK-v2.0-6366F1?style=flat-square) ![License](https://img.shields.io/badge/license-CC--BY--NC--4.0-green?style=flat-square) ![Python](https://img.shields.io/badge/python-3.11+-blue?style=flat-square) ![React](https://img.shields.io/badge/react-19-61DAFB?style=flat-square) ![PyTorch](https://img.shields.io/badge/pytorch-2.x-EE4C2C?style=flat-square)

## What It Does

Upload concentration-time data, auto-fit multiple PK models (classical + Neural ODE), compare side-by-side with automated diagnostics, and generate FDA-aligned credibility reports — all from a single dashboard. 

### Key Features

- **Hybrid Neural ODE Models** — Mechanistic PK skeleton + neural network augmentation. Learns unknown dynamics while staying biologically plausible.
- **Classical Compartmental Models** — 1-, 2-, and 3-compartment models fitted via multi-start nonlinear least squares.
- **Model Comparison** — AIC, BIC, RMSE, R², MAE with automatic best-model selection.
- **Explainability** — Mechanistic decomposition showing exactly where the neural network corrects the classical model.
- **Visual Predictive Checks (VPC)** — 200-simulation prediction intervals (50% and 90% CI).
- **FDA Credibility Assessment** — Auto-generated 7-step report per FDA Draft Guidance (Jan 2025) for AI/ML in regulatory decisions.
- **Population Data Support** — Multi-subject datasets with duplicate time points handled correctly.
- **Built-in Sample Datasets** — Theophylline (oral), Warfarin (IV), Aminoglycoside (IV 2-compartment), Population Theophylline (12 subjects).
- **Dark/Light Theme** — Obsidian dark (#09090B) and creamy light (#F7F7F5) themes.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 19, Tailwind CSS, Shadcn/UI, Recharts |
| Backend | FastAPI, Python 3.11+ |
| ML/SciML | PyTorch, torchdiffeq, SciPy |
| Database | MongoDB |
| Auth | JWT (bcrypt + PyJWT) |

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- MongoDB running locally on port 27017

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env with your settings

# Run
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
yarn install

# Create .env file
cp .env.example .env
# Edit .env with your backend URL

# Run
yarn start
```

The app will be available at `http://localhost:3000`.

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description | Example |
|----------|-------------|---------|
| `MONGO_URL` | MongoDB connection string | `mongodb://localhost:27017` |
| `DB_NAME` | Database name | `deeppk` |
| `JWT_SECRET` | Secret key for JWT tokens (use a strong random string) | `your-secret-key-here` |
| `CORS_ORIGINS` | Allowed CORS origins | `http://localhost:3000` |

### Frontend (`frontend/.env`)

| Variable | Description | Example |
|----------|-------------|---------|
| `REACT_APP_BACKEND_URL` | Backend API base URL | `http://localhost:8001` |

## Project Structure

```
deeppk/
├── backend/
│   ├── server.py          # FastAPI app, all API routes
│   ├── pk_models.py       # Classical + Neural ODE fitting logic
│   ├── auth.py            # JWT authentication
│   ├── sample_data.py     # Built-in PK datasets
│   ├── fda_report.py      # FDA 7-step credibility report generator
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.js
        ├── pages/
        │   ├── AuthPage.js        # Login/Register
        │   ├── Dashboard.js       # Project list
        │   ├── NewProject.js      # Create project + load data
        │   └── ProjectDetail.js   # Main analysis view (6 tabs)
        ├── components/
        │   ├── ExplainView.js     # Neural ODE explainability
        │   ├── VPCChart.js        # Visual Predictive Checks
        │   ├── FDAReport.js       # FDA credibility assessment
        │   ├── LearnPanel.js      # Educational content
        │   ├── Layout.js          # Sidebar layout
        │   └── ui/                # Shadcn/UI components
        ├── contexts/
        │   └── AuthContext.js
        └── lib/
            └── api.js             # Axios API client
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login, returns JWT |
| GET | `/api/auth/me` | Current user info |
| GET | `/api/projects` | List user's projects |
| POST | `/api/projects` | Create project |
| GET | `/api/projects/:id` | Get project details + results |
| DELETE | `/api/projects/:id` | Delete project |
| POST | `/api/projects/:id/upload` | Upload CSV data |
| POST | `/api/projects/:id/sample-data` | Load sample dataset |
| POST | `/api/projects/:id/fit` | Start model fitting (async) |
| GET | `/api/projects/:id/fda-report` | Generate FDA report |
| GET | `/api/sample-datasets` | List available datasets |

## How the Neural ODE Works

DeepPK uses a **hybrid** approach:

1. **Mechanistic skeleton**: Known PK equations (e.g., `dC/dt = -ke * C` for IV elimination)
2. **Neural augmentation**: A small neural network that learns corrections: `dC/dt = -ke * C + NN(C, t)`
3. **Two-phase training**:
   - Phase 1: Freeze neural network, fit mechanistic parameters only
   - Phase 2: Unfreeze everything, fine-tune with neural augmentation
4. **Multiple restarts**: Avoid local optima with randomized initialization

This ensures predictions stay biologically plausible while capturing complex dynamics that classical models miss.

## Screenshots

The app features a modern dashboard with:
- Side-by-side model comparison with metrics table
- Concentration-time overlay charts
- Goodness-of-fit and residual diagnostics
- VPC with prediction intervals
- Mechanistic vs neural contribution decomposition
- FDA 7-step credibility assessment

## Contributing

Contributions are welcome for non-commercial use. Please open an issue first to discuss what you'd like to change.

## License

This project is licensed under the [Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0)](LICENSE).

**You are free to:**
- Share — copy and redistribute the material
- Adapt — remix, transform, and build upon the material

**Under the following terms:**
- **Attribution** — You must give appropriate credit
- **NonCommercial** — You may not use the material for commercial purposes

For commercial licensing inquiries, please open an issue.

## Acknowledgments

- [torchdiffeq](https://github.com/rtqichen/torchdiffeq) — Neural ODE solver
- [Shadcn/UI](https://ui.shadcn.com) — UI components
- FDA Draft Guidance: *Considerations for the Use of AI to Support Regulatory Decision-Making* (Jan 2025)
- Inspired by the work of James Lu et al. on hybrid Neural ODE approaches for pharmacometrics
