# Leave-one-out cross-validation of comp_error: Ax's default GP (BOTORCH_MODULAR) vs SAASBO
# on the same trials, with Ax 0.4.3. Usage: python cv_saas_vs_gp.py <3|2 inputs> <GP|SAAS> <0|1 refit>
# refit 0 is Ax's default (hyperparameters fit once on all trials, as in the Nov 23 plot);
# refit 1 refits them without the held-out trial.
import json
import sys

import numpy as np
import pandas as pd
import torch
from ax.modelbridge.cross_validation import cross_validate
from ax.modelbridge.registry import Models
from ax.service.ax_client import AxClient, ObjectiveProperties

n_inputs, model_name, refit = int(sys.argv[1]), sys.argv[2], bool(int(sys.argv[3]))
torch.set_num_threads(1)
torch.manual_seed(0)

TRUE_PCT_ALSIMG = np.array([89.675, 10.0, 0.325])
scalarization = np.array([1 / 4, 1, 12])
df = pd.read_csv("trials.csv")
df = df[df.status == "COMPLETED"].reset_index(drop=True)
df["comp_error"] = np.abs(df[["pct_Al", "pct_Si", "pct_Mg"]].values - TRUE_PCT_ALSIMG) @ scalarization

parameters = [
    {"name": "voltage", "type": "choice", "is_ordered": True, "value_type": "float", "sort_values": True, "values": [5.0, 10.0, 15.0, 20.0, 25.0]},
    {"name": "current", "type": "choice", "is_ordered": True, "value_type": "float", "sort_values": True, "values": [0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 6.4]},
    {"name": "x_counts", "type": "range", "value_type": "int", "bounds": [1000000, 16000000]},
][:n_inputs]
names = [p["name"] for p in parameters]

ax_client = AxClient(verbose_logging=False, random_seed=42)
ax_client.create_experiment(parameters=parameters, objectives={"comp_error": ObjectiveProperties(minimize=True)})
for _, r in df.iterrows():
    _, i = ax_client.attach_trial({k: int(r[k]) if k == "x_counts" else float(r[k]) for k in names})
    ax_client.complete_trial(i, raw_data={"comp_error": (float(r.comp_error), None)})

exp = ax_client.experiment
model_enum = {"GP": Models.BOTORCH_MODULAR, "SAAS": Models.SAASBO}[model_name]
model = model_enum(experiment=exp, data=exp.fetch_data(), refit_on_cv=refit)
cv = cross_validate(model, use_posterior_predictive=True)

rows = []
for res in cv:
    j = res.observed.data.metric_names.index("comp_error")
    k = res.predicted.metric_names.index("comp_error")
    rows.append({
        "trial": int(df.trial[res.observed.features.trial_index]),
        "observed": res.observed.data.means[j],
        "predicted": res.predicted.means[k],
        "predicted_sd": float(np.sqrt(res.predicted.covariance[k, k])),
    })
tag = f"{n_inputs}in_{model_name}_refit{int(refit)}"
pd.DataFrame(rows).sort_values("trial").to_csv(f"cv_{tag}.csv", index=False)

# Fitted lengthscales on all trials, in Ax's unit-cube inputs (ordered choices become 0..1 by index)
gp = next(iter(model.model.surrogates.values())).model
ls = gp.median_lengthscale if model_name == "SAAS" else gp.covar_module.lengthscale
json.dump(dict(zip(names, ls.detach().flatten().tolist())), open(f"lengthscales_{tag}.json", "w"), indent=1)
