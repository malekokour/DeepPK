import numpy as np
from scipy.optimize import curve_fit
import logging

logger = logging.getLogger(__name__)

try:
    import torch
    import torch.nn as nn
    from torchdiffeq import odeint
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch/torchdiffeq not available")


def compute_metrics(observed, predicted, n_params):
    residuals = observed - predicted
    n = len(observed)
    rss = float(np.sum(residuals**2))
    tss = float(np.sum((observed - np.mean(observed))**2))
    aic = n * np.log(max(rss / n, 1e-30)) + 2 * n_params
    bic = n * np.log(max(rss / n, 1e-30)) + n_params * np.log(n)
    rmse = np.sqrt(rss / n) if n > 0 else 1e6
    r_squared = max(0, 1 - rss / tss) if tss > 0 else 0
    mae = float(np.mean(np.abs(residuals)))
    return {"aic": round(float(aic), 4), "bic": round(float(bic), 4), "rmse": round(float(rmse), 4),
            "r_squared": round(float(r_squared), 4), "mae": round(float(mae), 4), "n_parameters": n_params}


# ===========================================
# Classical Model Functions
# ===========================================

def one_comp_iv(t, C0, ke):
    return C0 * np.exp(-ke * t)

def one_comp_oral(t, ka, ke, V, F_dose):
    if abs(ka - ke) < 1e-10:
        return (F_dose / V) * t * np.exp(-ke * t)
    return (F_dose * ka) / (V * (ka - ke)) * (np.exp(-ke * t) - np.exp(-ka * t))

def two_comp_iv(t, A, alpha, B, beta):
    return A * np.exp(-alpha * t) + B * np.exp(-beta * t)

def three_comp_iv(t, A, alpha, B, beta, C_val, gamma):
    return A * np.exp(-alpha * t) + B * np.exp(-beta * t) + C_val * np.exp(-gamma * t)


# ===========================================
# Parameter Estimation Helpers
# ===========================================

def estimate_iv_params(times, concs):
    C0 = float(concs[0]) if times[0] < 0.5 else float(concs.max())
    if len(times) >= 3:
        try:
            idx = max(len(times) // 2, 1)
            slope = np.polyfit(times[idx:], np.log(np.clip(concs[idx:], 1e-10, None)), 1)[0]
            ke = max(-slope, 0.01)
        except Exception:
            ke = 0.1
    else:
        ke = 0.1
    return C0, ke

def estimate_oral_params(times, concs, dose):
    tmax_idx = int(np.argmax(concs))
    Cmax = float(concs[tmax_idx])
    tmax = float(times[tmax_idx])
    ka = 2.0 / max(tmax, 0.1)
    if tmax_idx < len(times) - 2:
        try:
            slope = np.polyfit(times[tmax_idx + 1:], np.log(np.clip(concs[tmax_idx + 1:], 1e-10, None)), 1)[0]
            ke = max(-slope, 0.001)
        except Exception:
            ke = 0.05
    else:
        ke = 0.05
    V = dose / (max(Cmax, 0.01) * np.e)
    return ka, ke, max(V, 0.1)


# ===========================================
# Classical Multi-Start Fitting
# ===========================================

def fit_classical(model_func, times, concs, p0, bounds, model_name, param_names, n_restarts=8):
    best_result = None
    best_rss = float("inf")
    best_pcov = None
    for i in range(n_restarts):
        if i == 0:
            p_try = p0
        else:
            p_try = [max(v * np.exp(np.random.normal(0, 0.5)), b_lo * 1.01)
                      for v, b_lo in zip(p0, bounds[0])]
            p_try = [min(v, b_hi * 0.99) for v, b_hi in zip(p_try, bounds[1])]
        try:
            popt, pcov = curve_fit(model_func, times, concs, p0=p_try, bounds=bounds, maxfev=15000)
            pred = model_func(times, *popt)
            rss = float(np.sum((concs - pred)**2))
            if rss < best_rss:
                best_rss = rss
                best_result = popt
                best_pcov = pcov
        except Exception:
            continue
    if best_result is None:
        return {"model_name": model_name, "type": "classical", "success": False, "error": "Fitting failed across all restarts"}

    popt = best_result
    pred_obs = model_func(times, *popt)
    t_fine = np.linspace(float(times.min()), float(times.max()), 200)
    pred_fine = model_func(t_fine, *popt)
    residuals = concs - pred_obs
    metrics = compute_metrics(concs, pred_obs, len(popt))
    parameters = {n: round(float(v), 6) for n, v in zip(param_names, popt)}
    param_se = {}
    if best_pcov is not None:
        for i, n in enumerate(param_names):
            try:
                param_se[n] = round(float(np.sqrt(best_pcov[i, i])), 6)
            except Exception:
                pass
    return {
        "model_name": model_name, "type": "classical", "parameters": parameters, "parameter_se": param_se,
        "prediction_times": [round(float(x), 6) for x in t_fine],
        "predictions": [round(float(x), 6) for x in pred_fine],
        "observed_predictions": [round(float(x), 6) for x in pred_obs],
        "residuals": [round(float(x), 6) for x in residuals],
        "metrics": metrics, "success": True,
    }


# ===========================================
# Hybrid Neural ODE
# ===========================================

if TORCH_AVAILABLE:
    class HybridPKODE(nn.Module):
        """Mechanistic skeleton + Neural augmentation for PK dynamics."""
        def __init__(self, route="iv", hidden_dim=64):
            super().__init__()
            self.route = route
            state_dim = 2 if route == "oral" else 1
            # Learnable scaled PK parameters (log-transformed for positivity)
            self.log_a = nn.Parameter(torch.tensor(0.7))   # ~ke*t_max
            if route == "oral":
                self.log_b = nn.Parameter(torch.tensor(1.6)) # ~ka*t_max
                self.log_c = nn.Parameter(torch.tensor(0.0)) # ~ka*dose*t_max/(V*c_max)
            # Neural augmentation
            self.augment = nn.Sequential(
                nn.Linear(state_dim + 1, hidden_dim),
                nn.Tanh(),
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.Tanh(),
                nn.Linear(hidden_dim // 2, state_dim),
            )
            self.log_aug_scale = nn.Parameter(torch.tensor(-4.0))
            self._init_augmentation()

        def _init_augmentation(self):
            for m in self.augment.modules():
                if isinstance(m, nn.Linear):
                    nn.init.xavier_normal_(m.weight, gain=0.01)
                    nn.init.zeros_(m.bias)

        def forward(self, t, y):
            a = torch.exp(self.log_a)
            s = torch.exp(self.log_aug_scale)
            t_feat = t.reshape(1, 1).expand(y.shape[0], 1)
            aug = self.augment(torch.cat([y, t_feat], dim=-1)) * s
            if self.route == "oral":
                b = torch.exp(self.log_b)
                c = torch.exp(self.log_c)
                A, C = y[:, 0:1], y[:, 1:2]
                dA = -b * A + aug[:, 0:1]
                dC = c * A - a * C + aug[:, 1:2]
                return torch.cat([dA, dC], dim=-1)
            else:
                return -a * y[:, 0:1] + aug[:, 0:1]

        def mechanistic_only(self, t, y):
            """Forward with zero neural augmentation."""
            a = torch.exp(self.log_a)
            if self.route == "oral":
                b = torch.exp(self.log_b)
                c = torch.exp(self.log_c)
                A, C = y[:, 0:1], y[:, 1:2]
                dA = -b * A
                dC = c * A - a * C
                return torch.cat([dA, dC], dim=-1)
            else:
                return -a * y[:, 0:1]

        def get_real_params(self, t_max, c_max, dose):
            a = torch.exp(self.log_a).item()
            ke = a / t_max
            params = {"ke": round(ke, 6), "t_half": round(0.693 / max(ke, 1e-10), 2)}
            if self.route == "oral":
                b = torch.exp(self.log_b).item()
                c_val = torch.exp(self.log_c).item()
                ka = b / t_max
                V = dose * b / (c_val * c_max) if c_val > 1e-10 else 999
                params.update({"ka": round(ka, 6), "V": round(V, 2), "CL": round(ke * V, 4)})
            return params


def _ode_solve(model, y0, t, method="dopri5"):
    try:
        return odeint(model, y0, t, method=method, rtol=1e-4, atol=1e-5)
    except Exception:
        try:
            return odeint(model, y0, t, method="rk4", options={"step_size": 0.005})
        except Exception:
            return odeint(model, y0, t, method="euler", options={"step_size": 0.002})


def fit_neural_ode(times_np, concs_np, dose=100.0, route="iv", epochs=400, hidden_dim=32, n_restarts=2):
    if not TORCH_AVAILABLE:
        return {"model_name": "Neural ODE", "type": "neural_ode", "success": False, "error": "PyTorch not available"}
    try:
        # Sort by time first
        sort_idx = np.argsort(times_np)
        times_np = times_np[sort_idx]
        concs_np = concs_np[sort_idx]

        t_max = float(times_np.max())
        c_max = float(concs_np.max())
        if c_max < 1e-10:
            c_max = 1.0

        # Prepare normalized time (include t=0 for oral)
        need_zero = route == "oral" and times_np[0] > 0.01
        raw_times = np.concatenate([[0.0], times_np]) if need_zero else times_np.copy()

        # ODE solver requires strictly increasing times — deduplicate
        unique_times, inv_idx = np.unique(raw_times, return_inverse=True)
        t_norm = torch.tensor(unique_times / t_max, dtype=torch.float32)
        # inv_idx maps each element in raw_times to its position in unique_times
        # Observations start after the prepended zero (if any)
        obs_inv = torch.tensor(inv_idx[1:] if need_zero else inv_idx, dtype=torch.long)
        c_target = torch.tensor(concs_np / c_max, dtype=torch.float32)

        # Initial condition (normalized)
        if route == "oral":
            y0 = torch.tensor([[1.0, 0.0]])  # A_n=1, C_n=0
        else:
            y0 = torch.tensor([[1.0]])  # C_n=C0/c_max ≈ 1

        # Estimate initial PK params
        if route == "oral":
            ka_est, ke_est, V_est = estimate_oral_params(times_np, concs_np, dose)
            init_a = ke_est * t_max
            init_b = ka_est * t_max
            init_c = ka_est * dose * t_max / (V_est * c_max)
        else:
            _, ke_est = estimate_iv_params(times_np, concs_np)
            init_a = ke_est * t_max

        best_model = None
        best_loss = float("inf")
        best_extras = None

        for restart in range(n_restarts):
            model = HybridPKODE(route=route, hidden_dim=hidden_dim)
            with torch.no_grad():
                model.log_a.data.fill_(np.log(max(init_a * np.exp(0.3 * np.random.randn()), 0.01)))
                if route == "oral":
                    model.log_b.data.fill_(np.log(max(init_b * np.exp(0.3 * np.random.randn()), 0.01)))
                    model.log_c.data.fill_(np.log(max(init_c * np.exp(0.3 * np.random.randn()), 0.001)))

            # PHASE 1: Train PK params only (freeze neural augmentation)
            for p in model.augment.parameters():
                p.requires_grad = False
            model.log_aug_scale.requires_grad = False
            pk_params = [p for p in model.parameters() if p.requires_grad]
            opt1 = torch.optim.Adam(pk_params, lr=0.05)
            phase1_ep = min(200, epochs // 3)

            for ep in range(phase1_ep):
                opt1.zero_grad()
                pred = _ode_solve(model, y0, t_norm)
                pred_c_all = pred[:, 0, 1] if route == "oral" else pred[:, 0, 0]
                pred_c = pred_c_all[obs_inv]
                loss = torch.mean((pred_c - c_target) ** 2)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(pk_params, 5.0)
                opt1.step()

            # PHASE 2: Train everything (unfreeze neural network)
            for p in model.parameters():
                p.requires_grad = True
            opt2 = torch.optim.Adam(model.parameters(), lr=0.005)
            sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt2, T_max=epochs - phase1_ep)

            losses = []
            best_ep_loss = float("inf")
            best_state = None

            for ep in range(epochs - phase1_ep):
                opt2.zero_grad()
                pred = _ode_solve(model, y0, t_norm)
                pred_c_all = pred[:, 0, 1] if route == "oral" else pred[:, 0, 0]
                pred_c = pred_c_all[obs_inv]
                mse = torch.mean((pred_c - c_target) ** 2)
                log_mse = torch.mean((torch.log(pred_c.clamp(min=1e-6)) - torch.log(c_target.clamp(min=1e-6))) ** 2)
                loss = mse + 0.3 * log_mse
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt2.step()
                sched.step()
                lv = mse.item()
                losses.append(round(lv, 6))
                if lv < best_ep_loss:
                    best_ep_loss = lv
                    best_state = {k: v.clone() for k, v in model.state_dict().items()}

            if best_state:
                model.load_state_dict(best_state)
            if best_ep_loss < best_loss:
                best_loss = best_ep_loss
                best_model = model
                best_extras = {"losses": losses, "y0": y0.clone(), "t_norm": t_norm.clone(), "obs_inv": obs_inv.clone()}

        if best_model is None:
            return {"model_name": "Neural ODE", "type": "neural_ode", "success": False, "error": "All restarts failed"}

        model = best_model
        y0 = best_extras["y0"]
        t_norm = best_extras["t_norm"]
        obs_inv = best_extras["obs_inv"]

        with torch.no_grad():
            # Fine grid predictions (full model)
            t_fine = torch.linspace(t_norm[0].item(), t_norm[-1].item(), 200)
            pred_fine = _ode_solve(model, y0, t_fine)
            pred_fine_c = (pred_fine[:, 0, 1] if route == "oral" else pred_fine[:, 0, 0]).numpy() * c_max
            t_fine_actual = t_fine.numpy() * t_max

            # Observed-time predictions (map from unique ODE times to each observation)
            pred_obs = _ode_solve(model, y0, t_norm)
            pred_obs_c_unique = (pred_obs[:, 0, 1] if route == "oral" else pred_obs[:, 0, 0]).numpy() * c_max
            pred_obs_c = pred_obs_c_unique[obs_inv.numpy()]

            # Mechanistic-only predictions for decomposition
            class MechWrapper(nn.Module):
                def __init__(self, base_model):
                    super().__init__()
                    self.base = base_model
                def forward(self, t, y):
                    return self.base.mechanistic_only(t, y)

            mech_model = MechWrapper(model)
            pred_mech_fine = _ode_solve(mech_model, y0, t_fine)
            pred_mech_c = (pred_mech_fine[:, 0, 1] if route == "oral" else pred_mech_fine[:, 0, 0]).numpy() * c_max
            neural_contrib = pred_fine_c - pred_mech_c

        residuals = concs_np - pred_obs_c
        n_params = sum(p.numel() for p in model.parameters())
        metrics = compute_metrics(concs_np, pred_obs_c, n_params)
        pk_params = model.get_real_params(t_max, c_max, dose)

        return {
            "model_name": "Neural ODE", "type": "neural_ode",
            "parameters": pk_params,
            "prediction_times": [round(float(x), 4) for x in t_fine_actual],
            "predictions": [round(float(x), 6) for x in pred_fine_c],
            "observed_predictions": [round(float(x), 6) for x in pred_obs_c],
            "residuals": [round(float(x), 6) for x in residuals],
            "training_loss": best_extras["losses"],
            "metrics": metrics, "n_parameters": n_params,
            "decomposition": {
                "times": [round(float(x), 4) for x in t_fine_actual],
                "full": [round(float(x), 6) for x in pred_fine_c],
                "mechanistic": [round(float(x), 6) for x in pred_mech_c],
                "neural_contribution": [round(float(x), 6) for x in neural_contrib],
            },
            "success": True,
        }
    except Exception as e:
        logger.error(f"Neural ODE fitting failed: {e}")
        import traceback; traceback.print_exc()
        return {"model_name": "Neural ODE", "type": "neural_ode", "success": False, "error": str(e)}


# ===========================================
# VPC Generation
# ===========================================

def generate_vpc_data(results, n_sim=200):
    vpc = {}
    for m in results.get("models", []):
        if not m.get("success"):
            continue
        times = np.array(m["prediction_times"])
        preds = np.array(m["predictions"])
        obs_preds = np.array(m["observed_predictions"])
        obs_concs = np.array(results["data"]["concentrations"])
        sigma = float(np.std(obs_concs - obs_preds)) if len(obs_concs) > 1 else 0.1
        sims = np.array([np.maximum(preds + np.random.normal(0, max(sigma, 0.01), len(preds)), 0) for _ in range(n_sim)])
        vpc[m["model_name"]] = {
            "times": [round(float(x), 4) for x in times],
            "median": [round(float(x), 4) for x in np.percentile(sims, 50, axis=0)],
            "ci90_lower": [round(float(x), 4) for x in np.percentile(sims, 5, axis=0)],
            "ci90_upper": [round(float(x), 4) for x in np.percentile(sims, 95, axis=0)],
            "ci50_lower": [round(float(x), 4) for x in np.percentile(sims, 25, axis=0)],
            "ci50_upper": [round(float(x), 4) for x in np.percentile(sims, 75, axis=0)],
        }
    return vpc


# ===========================================
# Main Orchestrator
# ===========================================

def fit_all_models(times_list, concs_list, dose=None, route="iv", models_to_fit=None, neural_ode_epochs=400, neural_ode_hidden=32):
    times = np.array(times_list, dtype=float)
    concs = np.array(concs_list, dtype=float)
    if dose is None:
        dose = float(concs.max() * 10)
    if models_to_fit is None:
        models_to_fit = ["1-compartment", "2-compartment", "neural_ode"]

    results = {"data": {"times": times.tolist(), "concentrations": concs.tolist()}, "models": [], "dose": dose, "route": route}

    if "1-compartment" in models_to_fit:
        if route == "iv":
            C0_est, ke_est = estimate_iv_params(times, concs)
            r = fit_classical(one_comp_iv, times, concs,
                              p0=[C0_est, ke_est],
                              bounds=([0, 0.0001], [float(concs.max()) * 30, 50]),
                              model_name="1-Compartment", param_names=["C0", "ke"])
        else:
            ka_est, ke_est, V_est = estimate_oral_params(times, concs, dose)
            r = fit_classical(lambda t, ka, ke, V: one_comp_oral(t, ka, ke, V, dose), times, concs,
                              p0=[ka_est, ke_est, V_est],
                              bounds=([0.001, 0.0001, 0.01], [100, 50, dose * 100]),
                              model_name="1-Compartment", param_names=["ka", "ke", "V"])
        results["models"].append(r)

    if "2-compartment" in models_to_fit:
        C0_est, ke_est = estimate_iv_params(times, concs)
        r = fit_classical(two_comp_iv, times, concs,
                          p0=[C0_est * 0.6, max(ke_est * 5, 0.5), C0_est * 0.4, ke_est],
                          bounds=([0, 0.001, 0, 0.00001], [float(concs.max()) * 30, 200, float(concs.max()) * 30, 200]),
                          model_name="2-Compartment", param_names=["A", "alpha", "B", "beta"])
        results["models"].append(r)

    if "3-compartment" in models_to_fit and len(times) >= 8:
        C0_est = float(concs.max())
        r = fit_classical(three_comp_iv, times, concs,
                          p0=[C0_est * 0.5, 3.0, C0_est * 0.3, 0.5, C0_est * 0.2, 0.05],
                          bounds=([0]*6, [C0_est * 30, 300, C0_est * 30, 300, C0_est * 30, 300]),
                          model_name="3-Compartment", param_names=["A", "alpha", "B", "beta", "C", "gamma"])
        results["models"].append(r)

    if "neural_ode" in models_to_fit:
        r = fit_neural_ode(times, concs, dose=dose, route=route, epochs=neural_ode_epochs, hidden_dim=neural_ode_hidden)
        results["models"].append(r)

    successful = [m for m in results["models"] if m.get("success")]
    if successful:
        results["best_model"] = min(successful, key=lambda m: m["metrics"]["aic"])["model_name"]
        results["ranking"] = sorted(
            [{"name": m["model_name"], "aic": m["metrics"]["aic"], "bic": m["metrics"]["bic"],
              "rmse": m["metrics"]["rmse"], "r_squared": m["metrics"]["r_squared"]} for m in successful],
            key=lambda x: x["aic"])
    else:
        results["best_model"] = None
        results["ranking"] = []

    # Generate VPC
    results["vpc"] = generate_vpc_data(results)
    return results
