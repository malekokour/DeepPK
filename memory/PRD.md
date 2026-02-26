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
4. Built-in sample PK datasets (Theophylline, Warfarin, Aminoglycoside, Population Theophylline)
5. Classical compartmental model fitting (1/2/3-compartment via scipy)
6. Hybrid Neural ODE model fitting (mechanistic skeleton + neural augmentation, PyTorch + torchdiffeq)
7. Side-by-side model comparison (AIC, BIC, RMSE, R², MAE)
8. Automated diagnostics (GOF plots, residual plots, training loss)
9. Mechanistic decomposition (explainability: mechanistic vs neural contribution)
10. Visual Predictive Checks (VPC) with 90% and 50% prediction intervals
11. FDA 7-step AI/ML Credibility Assessment report
12. Educational Learn section about PK modeling, Neural ODEs, VPC, FDA framework
13. Results download (JSON + CSV)
14. Dark/light theme toggle

## What's Been Implemented (V2) - Feb 2026
- [x] Full JWT authentication system
- [x] Project management (create, list, detail, delete)
- [x] CSV data upload with smart column detection + multi-subject support
- [x] 4 built-in sample PK datasets (incl. population theophylline)
- [x] Hybrid Neural ODE fitting (2-phase: mechanistic params first, then full hybrid model)
- [x] Classical 1/2/3-compartment fitting (scipy curve_fit, multi-start optimization)
- [x] Background fitting with status polling
- [x] Concentration-time overlay charts
- [x] GOF plots (observed vs predicted)
- [x] Residual plots
- [x] Neural ODE training loss curve
- [x] Model metrics comparison table
- [x] JSON + CSV results download
- [x] Visual Predictive Checks (VPC) with 200 simulations
- [x] Mechanistic decomposition (Full model vs Mechanistic-only vs Neural contribution)
- [x] Learned PK parameters display (ke, ka, V, CL, t_half)
- [x] FDA 7-step credibility assessment report (downloadable)
- [x] Learn section with 6 educational topics
- [x] Dark/light theme toggle (Apple/Linear-inspired design)
- [x] Responsive sidebar layout
- [x] All V2 tests passing (100% backend 27/27, frontend 100%)

## Prioritized Backlog

### P1 (High Value)
- [ ] Population mixed-effects architecture (NLME with variational inference)
- [ ] Interactive covariate exploration dashboard
- [ ] Multi-subject data visualization and per-subject fitting
- [ ] Model export in regulatory-ready formats

### P2 (Nice to Have)
- [ ] SHAP-based explainability at every layer (beyond mechanistic decomposition)
- [ ] Auto-generated comparison reports for regulatory submissions
- [ ] Batch processing / API mode
- [ ] Hyperparameter auto-tuning for Neural ODE
- [ ] Custom model architecture builder
- [ ] Real-time collaborative projects

## Next Tasks
1. Population mixed-effects (NLME) architecture with variational inference
2. Interactive covariate exploration dashboard
3. Multi-subject data visualization
4. Model export in regulatory-ready formats
