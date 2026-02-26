# DeepPK - Neural ODE PK Model Builder

## Original Problem Statement
Open-source web interface for uploading PK data, auto-fitting hybrid Neural ODE models within a population mixed-effects architecture, comparing against standard compartmental models, with built-in SHAP explainability mapped to FDA's credibility assessment framework.

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Shadcn UI + Recharts
- **Backend**: FastAPI + PyTorch + torchdiffeq + scipy
- **Database**: MongoDB (Motor async + PyMongo sync for background tasks)
- **Auth**: JWT-based (bcrypt + PyJWT)

## User Personas
- Pharmacometricians analyzing concentration-time data
- Clinical pharmacologists comparing model architectures
- Pharmaceutical researchers exploring Neural ODE approaches
- Regulatory scientists needing model comparison diagnostics

## Core Requirements (Static)
1. JWT authentication (register/login)
2. Project-based workflow with CRUD operations
3. CSV upload with automatic column detection
4. Built-in sample PK datasets (Theophylline, Warfarin, Aminoglycoside)
5. Classical compartmental model fitting (1/2/3-compartment via scipy)
6. Neural ODE model fitting (PyTorch + torchdiffeq)
7. Side-by-side model comparison (AIC, BIC, RMSE, R², MAE)
8. Automated diagnostics (GOF plots, residual plots, training loss)
9. Results download (JSON + CSV)

## What's Been Implemented (V1 MVP) - Feb 2026
- [x] Full JWT authentication system
- [x] Project management (create, list, detail, delete)
- [x] CSV data upload with smart column detection
- [x] 3 built-in sample PK datasets
- [x] Real PyTorch Neural ODE fitting (torchdiffeq odeint)
- [x] Classical 1/2-compartment fitting (scipy curve_fit)
- [x] Background fitting with status polling
- [x] Concentration-time overlay charts (Recharts)
- [x] GOF plots (observed vs predicted)
- [x] Residual plots
- [x] Neural ODE training loss curve
- [x] Model metrics comparison table
- [x] JSON + CSV results download
- [x] Dark/light theme toggle (Apple/Linear-inspired design)
- [x] Responsive sidebar layout
- [x] All tests passing (100% backend, frontend, integration)

## Prioritized Backlog

### P0 (Critical for V2)
- [ ] Population mixed-effects architecture (NLME with variational inference)
- [ ] SHAP explainability at every layer
- [ ] FDA 7-step credibility framework mapping

### P1 (High Value)
- [ ] 3-compartment model fitting improvements
- [ ] Interactive covariate exploration dashboard
- [ ] VPC (Visual Predictive Check) generation
- [ ] Model export in regulatory-ready formats
- [ ] Multi-subject data support

### P2 (Nice to Have)
- [ ] Auto-generated comparison reports for regulatory submissions
- [ ] Batch processing / API mode
- [ ] Hyperparameter auto-tuning for Neural ODE
- [ ] Custom model architecture builder
- [ ] Real-time collaborative projects

## Next Tasks
1. Implement SHAP-based explainability for Neural ODE predictions
2. Add population mixed-effects (NLME) wrapper with variational inference
3. Map explainability outputs to FDA's 7-step credibility assessment
4. Add VPC generation
5. Support multi-subject PK data
