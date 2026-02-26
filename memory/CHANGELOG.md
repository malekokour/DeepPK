# DeepPK Changelog

## V2.0.1 - Feb 26, 2026 (Bug Fix)
- Fixed "t must be strictly increasing or decreasing" error in Neural ODE fitting
  - Root cause: population/multi-subject data has duplicate time points, torchdiffeq requires strictly monotonic times
  - Fix: Sort and deduplicate times for ODE solver, use index mapping to map predictions back to observations
  - Verified with population theophylline (12 subjects, 108 points) and single-subject data

## V2.0 - Feb 26, 2026
### V2 Features Completed
- Hybrid Neural ODE model: 2-phase training (mechanistic params → full hybrid model), 2 restarts, adaptive ODE solver
- Mechanistic decomposition: Full model vs mechanistic-only vs neural contribution visualization
- Visual Predictive Checks (VPC): 200 simulations, 50% and 90% prediction intervals, model selector
- FDA 7-step AI/ML Credibility Assessment: auto-generated report with risk levels, downloadable JSON
- Learn section: 6 educational topics (Compartmental Models, Neural ODEs, Metrics, FDA Framework, VPC, Decomposition)
- Optimized Neural ODE defaults: 400 epochs, hidden_dim=32, 2 restarts (faster fitting on CPU)
- Config passthrough: epochs/hidden_dim from UI now properly passed to backend fitting
- Fixed VPCChart React Hooks violation (useState after early return)

### V1 MVP (initial release)
- JWT authentication (register/login)
- Project CRUD operations
- CSV upload with auto column detection
- 4 sample PK datasets
- Classical 1/2/3-compartment model fitting
- Basic Neural ODE fitting
- Results visualization (charts, tables, downloads)
- Dark/light theme toggle
