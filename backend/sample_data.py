import numpy as np


def generate_theophylline_data():
    dose = 320.0
    V = 32.0
    ka = 1.5
    ke = 0.08
    times = np.array([0.25, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 24.0])
    true_conc = (dose * ka) / (V * (ka - ke)) * (np.exp(-ke * times) - np.exp(-ka * times))
    np.random.seed(42)
    concs = true_conc * np.random.normal(1, 0.1, len(times))
    concs = np.maximum(concs, 0.01)
    return {
        "name": "Theophylline Oral",
        "description": "Single oral dose of theophylline (320 mg). Classic 1-compartment PK with first-order absorption. Commonly used as a PK teaching dataset.",
        "dose": dose,
        "route": "oral",
        "times": times.tolist(),
        "concentrations": np.round(concs, 2).tolist(),
        "units": {"time": "hours", "concentration": "mg/L"},
    }


def generate_warfarin_data():
    dose = 10.0
    V = 8.0
    ke = 0.045
    C0 = dose / V
    times = np.array([0.5, 1, 2, 4, 8, 12, 24, 36, 48, 72, 96])
    true_conc = C0 * np.exp(-ke * times)
    np.random.seed(123)
    concs = true_conc * np.random.normal(1, 0.08, len(times))
    concs = np.maximum(concs, 0.001)
    return {
        "name": "Warfarin IV",
        "description": "Single IV bolus of warfarin (10 mg). 1-compartment model with long elimination half-life (~15h). Classic PK dataset for teaching.",
        "dose": dose,
        "route": "iv",
        "times": times.tolist(),
        "concentrations": np.round(concs, 3).tolist(),
        "units": {"time": "hours", "concentration": "mg/L"},
    }


def generate_aminoglycoside_data():
    A = 8.0
    alpha = 2.0
    B = 4.0
    beta = 0.1
    times = np.array([0.08, 0.17, 0.25, 0.5, 1, 2, 4, 6, 8, 12, 24, 36, 48])
    true_conc = A * np.exp(-alpha * times) + B * np.exp(-beta * times)
    np.random.seed(456)
    concs = true_conc * np.random.normal(1, 0.1, len(times))
    concs = np.maximum(concs, 0.01)
    return {
        "name": "Aminoglycoside IV",
        "description": "IV bolus of an aminoglycoside antibiotic (500 mg). Two-compartment model with rapid distribution and slower elimination phases.",
        "dose": 500.0,
        "route": "iv",
        "times": times.tolist(),
        "concentrations": np.round(concs, 2).tolist(),
        "units": {"time": "hours", "concentration": "mg/L"},
    }


def generate_population_theophylline_data():
    np.random.seed(789)
    n_subjects = 12
    dose = 320.0
    pop_V, pop_ka, pop_ke = 32.0, 1.5, 0.08
    all_times, all_concs, all_ids = [], [], []
    obs_times = np.array([0.25, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 24.0])
    for subj in range(1, n_subjects + 1):
        V_i = pop_V * np.exp(np.random.normal(0, 0.3))
        ka_i = pop_ka * np.exp(np.random.normal(0, 0.4))
        ke_i = pop_ke * np.exp(np.random.normal(0, 0.25))
        true_c = (dose * ka_i) / (V_i * (ka_i - ke_i)) * (np.exp(-ke_i * obs_times) - np.exp(-ka_i * obs_times))
        concs = true_c * np.random.lognormal(0, 0.12, len(obs_times))
        concs = np.maximum(concs, 0.01)
        for t, c in zip(obs_times, concs):
            all_times.append(round(float(t), 2))
            all_concs.append(round(float(c), 2))
            all_ids.append(subj)
    return {
        "name": "Population Theophylline (12 subjects)",
        "description": "Population PK: 12 subjects receiving oral theophylline 320 mg. Shows inter-individual variability.",
        "dose": dose, "route": "oral",
        "times": all_times, "concentrations": all_concs,
        "subject_ids": all_ids, "n_subjects": n_subjects,
        "units": {"time": "hours", "concentration": "mg/L"},
    }

        "description": "IV bolus of an aminoglycoside antibiotic (500 mg). Two-compartment model with rapid distribution and slower elimination phases.",
        "dose": 500.0,
        "route": "iv",
        "times": times.tolist(),
        "concentrations": np.round(concs, 2).tolist(),
        "units": {"time": "hours", "concentration": "mg/L"},
    }


SAMPLE_DATASETS = {
    "theophylline": generate_theophylline_data,
    "warfarin": generate_warfarin_data,
    "aminoglycoside": generate_aminoglycoside_data,
    "population_theophylline": generate_population_theophylline_data,
}


def get_sample_dataset(name: str) -> dict:
    if name not in SAMPLE_DATASETS:
        raise ValueError(f"Unknown dataset: {name}. Available: {list(SAMPLE_DATASETS.keys())}")
    return SAMPLE_DATASETS[name]()
