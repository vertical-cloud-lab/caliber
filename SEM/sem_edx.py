import numpy as np
from ax.service.ax_client import AxClient, ObjectiveProperties
from ax.modelbridge.factory import Models
from ax.modelbridge.generation_strategy import GenerationStep, GenerationStrategy
from botorch.acquisition import qLogNoisyExpectedImprovement
from ax.service.utils.instantiation import FixedFeatures
import pandas as pd
import os
from datetime import datetime
from ax.modelbridge.factory import get_sobol
from ax.core.parameter import ParameterType, RangeParameter, ChoiceParameter
from ax.core.search_space import SearchSpace
from ax.modelbridge.factory import get_sobol


TRUE_PCT_ALSIMG = np.array([89.675, 10.0, .325])
scalarization = np.array([1/4, 1, 12])
# Every new trial collects this many X-rays. x_counts stays a model input so that earlier
# trials at other counts are still modeled at the count they were taken at.
X_COUNTS = 1_000_000
COLUMNS = ["voltage", "current", "x_counts", "comp_error", "acq_time", "datetime", "pct_Al", "pct_Si", "pct_Mg", "live_time", "pct_dead_time", "X_rate", "status", "reason"]

def run_experiments(prev_data: pd.DataFrame=None):
    obj_name = "comp_error"
    tracking_name = "acq_time"
    gs = GenerationStrategy(steps=[
            # GenerationStep(
            #     model=Models.SOBOL,
            #     num_trials=6,
            #     max_parallelism=1
            # ), 
            GenerationStep(
                model=Models.BOTORCH_MODULAR,
                num_trials=-1,  # No limitation on how many trials should be produced from this step
                max_parallelism=3,  # Parallelism limit for this step, often lower than for Sobol
                model_kwargs={"botorch_acqf_class": qLogNoisyExpectedImprovement}
            ),
        ])
    ax_client = AxClient(generation_strategy=gs, verbose_logging=False, random_seed=42)

    # Define your search space and objectives
    ax_client.create_experiment(
        parameters=[
            {"name": "voltage", "type": "choice", "is_ordered": True, "value_type":"float", "sort_values":True, "values": [5.00, 10.00, 15.00, 20.00, 25.00]},
            {"name": "current", "type": "choice", "is_ordered": True, "value_type":"float", "sort_values":True, "values": [.1, .2, .4, .8, 1.6, 3.2, 6.4]},
            {
                "name": "x_counts",
                "type": "range",
                "value_type":"int",
                "bounds": [1000000, 16000000],
            },
        ],
        objectives={obj_name: ObjectiveProperties(minimize=True)},
        tracking_metric_names=[tracking_name],
    )



    for _, exp in prev_data.iterrows():
        parameters = {"voltage": float(exp["voltage"]), "current": float(exp["current"]), "x_counts": int(exp["x_counts"])}
        _, trial_index = ax_client.attach_trial(parameters=parameters)
        if exp.get("status") == "ABANDONED":
            # No data. Ax keeps abandoned trials as pending points, so new suggestions steer away from them.
            ax_client.abandon_trial(trial_index=trial_index, reason=exp.get("reason"))
        else:
            ax_client.complete_trial(
                trial_index=trial_index,
                raw_data={obj_name: (exp[obj_name], None), tracking_name: (exp[tracking_name], None)},
            )

    # optimization loop
    while True:
        # get_next_trial performs model fitting and acquisition function evaluation
        parameterizations, optimization_complete = ax_client.get_next_trials(
            max_trials=3, fixed_features=FixedFeatures(parameters={"x_counts": X_COUNTS})
        )
        measured = {}
        for trial_index, parameterization in list(parameterizations.items()):
            # extract parameters
            x1 = parameterization["voltage"]
            x2 = parameterization["current"]
            x3 = parameterization["x_counts"]
            print(f"Parameters to test for Trial {trial_index}:\nVoltage -> {x1} kV\nCurrent -> {x2} nA\nNum X-Rays to collect -> {x3}")
            while True:
                ans = input("Did you get the parameters? (Y/N): ").strip().lower()
                if ans == "y":
                    break
                elif ans == "n":
                    print_parameters(parameterization)
                    break

            live_time, dead_time_pct, total_time, x_rate = x_to_live_time(x3)
            if input("Run this trial (R), or abandon it because these settings don't work, e.g. it would take too long (A)? ").strip().lower() == "a":
                reason = input("Why was it abandoned: ")
                ax_client.abandon_trial(trial_index=trial_index, reason=reason)
                prev_data = pd.concat((prev_data, pd.DataFrame([[x1, x2, x3, np.nan, total_time, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), np.nan, np.nan, np.nan, live_time, dead_time_pct, x_rate, "ABANDONED", reason]], columns=COLUMNS)), ignore_index=True, axis=0)
                prev_data.to_csv("SEM_ALSI10MG_OPTIM_data.csv", index=False)
                continue
            measured[trial_index] = (live_time, dead_time_pct, total_time, x_rate)
            print("Now run the experiment under these conditions")

        for trial_index, (live_time, dead_time_pct, total_time, x_rate) in measured.items():
            parameterization = parameterizations[trial_index]
            x1 = parameterization["voltage"]
            x2 = parameterization["current"]
            x3 = parameterization["x_counts"]
            pct_Al = float(input(f"What was the recorded percent of Al for trial {trial_index}: "))
            pct_Si = float(input(f"What was the recorded percent of Silicon for trial {trial_index}: "))
            pct_Mg = float(input(f"What was the recorded percent of Magnesium for trial {trial_index}: "))

            comp_err = np.sum(np.abs((np.array([pct_Al, pct_Si, pct_Mg]) - TRUE_PCT_ALSIMG)) * scalarization)

            # report the results back to the algorithm
            ax_client.complete_trial(trial_index=trial_index, raw_data={obj_name: comp_err, tracking_name: total_time})
            now = datetime.now()

            formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
            prev_data = pd.concat( (prev_data, pd.DataFrame([[x1, x2, x3, comp_err, total_time, formatted_time, pct_Al, pct_Si, pct_Mg, live_time, dead_time_pct, x_rate, "COMPLETED", ""]], columns=COLUMNS)), ignore_index=True, axis=0)
            prev_data.to_csv("SEM_ALSI10MG_OPTIM_data.csv", index=False)
    best_parameters = ax_client.get_best_parameters()

def x_to_live_time(x_counts):
    while True:
        X_rate = float(input("What is the X ray count rate: "))
        live_time = x_counts / X_rate
        dead_time_pct = float(input("What is the dead time (will be percentage): "))
        total_time = live_time / (1 - dead_time_pct / 100)
        print(f"This is the Live Time for EDAX: {live_time}")
        ans = input("Did you get the Live Time? (Type Y/y to move on): ")
        if ans.strip().lower() == "y":
            break
    return live_time, dead_time_pct, total_time, X_rate

def print_parameters(parameters):
    while True:
        print("Parameters to Test:\n")
        for name, param in parameters.items():
            print(f"{name} -> {param}\n")
        ans = input("Did you get the parameters? (Type Y/y to move on): ")
        if ans.strip().lower() == "y":
            break


search_root = "./"
target_file = "SEM_ALSI10MG_OPTIM_data.csv"
full_path = None

for root, dirs, files in os.walk(search_root):
    if target_file in files:
        full_path = os.path.join(root, target_file)
if full_path == None:
    # TRUE_PCT_ALSIMG = np.array([89.675, 10.0, .325])
    # [2.22625 3.97625 1.08125 4.07875 2.85875 4.94375]
    # "voltage", "current", "x_counts", "comp_error", "acq_time", "datetime", "pct_Al", "pct_Si", "pct_Mg", "live_time", "pct_dead_time", "X_rate"
    data = pd.DataFrame([[5.0, 6.4, 13344683, 2.22625, 620.56, "11/6/26 11:43 AM", 88.01, 11.35, .63, 332.0, 46.5, 40100.0], 
                         [20.0, .2, 7714719, 3.97625, 758.54, "11/6/26 11:58 AM", 90.55, 9.27, .17, 622.0, 18.0, 12400.0],
                         [10.0, .8, 8656621, 1.08125, 635.55, "11/6/26 12:14 PM", 89.34, 10.15, .51, 478.0, 24.7, 18100.0],
                         [25.0, 3.2, 3027888, 4.07875, 866.67, "11/6/26 12:28 PM", 89.81, 10.19, 0.0, 13.0, 98.5, 238000.0],
                         [15.0, .8, 5229196, 2.85875, 250.0, "11/6/26 12:47 PM", 89.72, 10.03, .25, 135.0, 46.0, 38800.0],
                         [25.0, .4, 14599716, 4.94375, 760.0, "11/11/26 11:23 AM", 90.57, 9.43, 0.0, 456.0, 40.0, 32000.0]], columns=["voltage", "current", "x_counts", "comp_error", "acq_time", "datetime", "pct_Al", "pct_Si", "pct_Mg", "live_time", "pct_dead_time", "X_rate"])
else:
    data = pd.read_csv(full_path)

run_experiments(data)


