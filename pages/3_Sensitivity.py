"""Page: sensitivity analysis results.

Owner: Validation role
"""

import streamlit as st
from parking_net.analysis import sensitivity

st.title("Sensitivity Analysis")

st.write(
    "This page shows how changes in parking capacity, demand, value of time, and transportation costs affect the CSULB parking network."
)

parking_price = st.slider(
    "Parking Price ($)",
    min_value=0.0,
    max_value=10.0,
    value=5.0,
    step=0.5
)

results = sensitivity(
    "data/csulb",
    prices={
        "structure": parking_price,
        "general": parking_price,
        "overflow": parking_price,
    }
)

st.write(f"Sensitivity results with a ${parking_price:.2f} parking price.")

for experiment in results["experiment"].unique():

    experiment_data = results[
        results["experiment"] == experiment
    ]

    st.subheader(experiment.replace("_", " ").title())

    st.line_chart(
        experiment_data.set_index("value")["mean_trip_time"]
    )

st.subheader("Experiment Results")

st.dataframe(results)

st.subheader("Overall Conclusion")

st.write(
    "Adjusting the parking price allows users to explore how different network conditions affect travel time and driving share."
)

if results["converged"].all():
    st.success("All experiments converged")
else:
    st.warning("Some experiments did not converge")