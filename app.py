"""Streamlit app: main page.

Owner: App and visualization role
Run:   uv run streamlit run app.py

TODO:
- sidebar inputs: dataset, scenarios, closed lots, demand level, parking prices,
  value of time
- run the solver on those inputs
- show headline numbers: average trip time (equilibrium and social optimum),
  price of anarchy, share of commuters driving
- draw the network with edge width = flow
- table of lots: cars, capacity, % full, search time
"""

import streamlit as st

st.set_page_config(page_title="CSULB Parking Network", layout="wide")
st.title("CSULB parking network")
st.info("Skeleton app. See the TODO list at the top of app.py.")
