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
    logger.warning("PyTorch/torchdiffeq not available. Neural ODE disabled.")


# =============================================
# Classical Compartmental Model Functions
# =============================================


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


# =============================================
# Metrics
# =============================================


def compute_metrics(observed, predicted, n_params):
    residuals = observed - predicted
    n = len(observed)
    rss = float(np.sum(residuals**2))
    tss = float(np.sum((observed - np.mean(observed)) ** 2))

    aic = n * np.log(rss / n) + 2 * n_params if rss > 0 and n > 0 else 1e6
    bic = n * np.log(rss / n) + n_params * np.log(n) if rss > 0 and n > 0 else 1e6
    rmse = np.sqrt(rss / n) if n > 0 else 1e6
    r_squared = 1 - rss / tss if tss > 0 else 0
    mae = float(np.mean(np.abs(residuals)))

    return {
        "aic": round(float(aic), 4),
        "bic": round(float(bic), 4),
        "rmse": round(float(rmse), 4),
        "r_squared": round(float(r_squared), 4),
        "mae": round(float(mae), 4),
        "n_parameters": n_params,
    }


# =============================================
# Classical Model Fitter
# =============================================


def fit_classical(model_func, times, concs, p0, bounds, model_name, param_names):
    try:
        popt, _ = curve_fit(model_func, times, concs, p0=p0, bounds=bounds, maxfev=10000)
        pred_obs = model_func(times, *popt)
        t_fine = np.linspace(float(times.min()), float(times.max()), 200)
        pred_fine = model_func(t_fine, *popt)
        residuals = concs - pred_obs
        metrics = compute_metrics(concs, pred_obs, len(popt))
        parameters = {name: round(float(val), 6) for name, val in zip(param_names, popt)}

        return {
            "model_name": model_name,
            "type": "classical",
            "parameters": parameters,
            "prediction_times": [round(float(x), 6) for x in t_fine],
            "predictions": [round(float(x), 6) for x in pred_fine],
            "observed_predictions": [round(float(x), 6) for x in pred_obs],
            "residuals": [round(float(x), 6) for x in residuals],
            "metrics": metrics,
            "success": True,
        }
    except Exception as e:
        logger.error(f"Failed to fit {model_name}: {e}")
        return {"model_name": model_name, "type": "classical", "success": False, "error": str(e)}


# =============================================
# Neural ODE
# =============================================

if TORCH_AVAILABLE:

    class PKODE(nn.Module):
        def __init__(self, hidden_dim=32):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(1, hidden_dim),
                nn.Softplus(),
                nn.Linear(hidden_dim, hidden_dim),
                nn.Softplus(),
                nn.Linear(hidden_dim, 1),
            )
            with torch.no_grad():
                self.net[-1].weight.fill_(-0.1)
                self.net[-1].bias.fill_(0.0)

        def forward(self, t, y):
            return self.net(y)


def fit_neural_ode(times_np, concs_np, epochs=500, lr=0.01, hidden_dim=32):
    if not TORCH_AVAILABLE:
        return {"model_name": "Neural ODE", "type": "neural_ode", "success": False, "error": "PyTorch not installed"}

    try:
        t_max = float(times_np.max())
        c_max = float(concs_np.max())
        if c_max < 1e-10:
            c_max = 1.0

        t_norm = torch.tensor(times_np / t_max, dtype=torch.float32)
        c_norm = torch.tensor(concs_np / c_max, dtype=torch.float32)
        y0 = c_norm[0:1].unsqueeze(-1)

        model = PKODE(hidden_dim=hidden_dim)
        optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

        training_losses = []
        best_loss = float("inf")
        best_state = None

        for epoch in range(epochs):
            optimizer.zero_grad()
            try:
                pred = odeint(model, y0, t_norm, method="dopri5", rtol=1e-5, atol=1e-6)
            except Exception:
                pred = odeint(model, y0, t_norm, method="euler")
            pred_sq = pred.squeeze()
            loss = torch.mean((pred_sq - c_norm) ** 2)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()

            lv = loss.item()
            training_losses.append(round(lv, 6))
            if lv < best_loss:
                best_loss = lv
                best_state = {k: v.clone() for k, v in model.state_dict().items()}

        if best_state:
            model.load_state_dict(best_state)

        with torch.no_grad():
            t_fine_norm = torch.linspace(0, 1, 200)
            try:
                pred_fine = odeint(model, y0, t_fine_norm, method="dopri5", rtol=1e-5, atol=1e-6)
            except Exception:
                pred_fine = odeint(model, y0, t_fine_norm, method="euler")
            pred_fine_np = pred_fine.squeeze().numpy() * c_max
            t_fine_np = t_fine_norm.numpy() * t_max

            try:
                pred_obs = odeint(model, y0, t_norm, method="dopri5", rtol=1e-5, atol=1e-6)
            except Exception:
                pred_obs = odeint(model, y0, t_norm, method="euler")
            pred_obs_np = pred_obs.squeeze().numpy() * c_max

        residuals = concs_np - pred_obs_np
        n_params = sum(p.numel() for p in model.parameters())
        metrics = compute_metrics(concs_np, pred_obs_np, n_params)

        return {
            "model_name": "Neural ODE",
            "type": "neural_ode",
            "prediction_times": [round(float(x), 6) for x in t_fine_np],
            "predictions": [round(float(x), 6) for x in pred_fine_np],
            "observed_predictions": [round(float(x), 6) for x in pred_obs_np],
            "residuals": [round(float(x), 6) for x in residuals],
            "training_loss": training_losses,
            "metrics": metrics,
            "n_parameters": n_params,
            "success": True,
        }
    except Exception as e:
        logger.error(f"Neural ODE fitting failed: {e}")
        return {"model_name": "Neural ODE", "type": "neural_ode", "success": False, "error": str(e)}


# =============================================
# Main Orchestrator
# =============================================


def fit_all_models(times_list, concs_list, dose=None, route="iv", models_to_fit=None):
    times = np.array(times_list, dtype=float)
    concs = np.array(concs_list, dtype=float)

    if dose is None:
        dose = float(concs.max() * 10)

    if models_to_fit is None:
        models_to_fit = ["1-compartment", "2-compartment", "neural_ode"]

    results = {
        "data": {"times": times.tolist(), "concentrations": concs.tolist()},
        "models": [],
        "dose": dose,
        "route": route,
    }

    if "1-compartment" in models_to_fit:
        if route == "iv":
            r = fit_classical(
                one_comp_iv,
                times,
                concs,
                p0=[float(concs.max()), 0.1],
                bounds=([0, 0.001], [float(concs.max()) * 20, 50]),
                model_name="1-Compartment",
                param_names=["C0", "ke"],
            )
        else:
            r = fit_classical(
                lambda t, ka, ke, V: one_comp_oral(t, ka, ke, V, dose),
                times,
                concs,
                p0=[1.0, 0.1, dose / float(concs.max())],
                bounds=([0.01, 0.001, 0.1], [50, 50, dose * 10]),
                model_name="1-Compartment",
                param_names=["ka", "ke", "V"],
            )
        results["models"].append(r)

    if "2-compartment" in models_to_fit:
        r = fit_classical(
            two_comp_iv,
            times,
            concs,
            p0=[float(concs.max()) * 0.6, 1.0, float(concs.max()) * 0.4, 0.1],
            bounds=([0, 0.001, 0, 0.0001], [float(concs.max()) * 20, 100, float(concs.max()) * 20, 100]),
            model_name="2-Compartment",
            param_names=["A", "alpha", "B", "beta"],
        )
        results["models"].append(r)

    if "3-compartment" in models_to_fit and len(times) >= 8:
        r = fit_classical(
            three_comp_iv,
            times,
            concs,
            p0=[float(concs.max()) * 0.5, 2.0, float(concs.max()) * 0.3, 0.5, float(concs.max()) * 0.2, 0.05],
            bounds=([0] * 6, [float(concs.max()) * 20, 100, float(concs.max()) * 20, 100, float(concs.max()) * 20, 100]),
            model_name="3-Compartment",
            param_names=["A", "alpha", "B", "beta", "C", "gamma"],
        )
        results["models"].append(r)

    if "neural_ode" in models_to_fit:
        r = fit_neural_ode(times, concs)
        results["models"].append(r)

    successful = [m for m in results["models"] if m.get("success")]
    if successful:
        results["best_model"] = min(successful, key=lambda m: m["metrics"]["aic"])["model_name"]
        results["ranking"] = sorted(
            [
                {"name": m["model_name"], "aic": m["metrics"]["aic"], "bic": m["metrics"]["bic"], "rmse": m["metrics"]["rmse"], "r_squared": m["metrics"]["r_squared"]}
                for m in successful
            ],
            key=lambda x: x["aic"],
        )
    else:
        results["best_model"] = None
        results["ranking"] = []

    return results
