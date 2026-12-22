import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Component data (NIST Chemistry WebBook, except where noted)
#   mw    : molecular weight, g/mol
#   tb    : normal boiling point, °C
#   carbon: carbon number
#   hvap  : enthalpy of vaporization at the boiling point, J/mol
#   cp    : liquid heat capacity near 25 °C, J/(mol·K)
#   antoine: (A, B, C) for log10(P in bar) = A - B / (T in K + C)
# ---------------------------------------------------------------------------
components = {
    'n-hexane':     {'mw': 86.18,  'tb': 69,  'carbon': 6,  'hvap': 28850, 'cp': 195.8,
                     'antoine': (4.00266, 1171.530, -48.784)},
    'benzene':      {'mw': 78.11,  'tb': 80,  'carbon': 6,  'hvap': 30720, 'cp': 135.7,
                     'antoine': (4.01814, 1203.835, -53.226)},
    'toluene':      {'mw': 92.14,  'tb': 111, 'carbon': 7,  'hvap': 33180, 'cp': 157.2,
                     'antoine': (4.07827, 1343.943, -53.773)},
    'n-octane':     {'mw': 114.23, 'tb': 126, 'carbon': 8,  'hvap': 34410, 'cp': 255.7,
                     'antoine': (4.04867, 1355.126, -63.633)},
    'n-decane':     {'mw': 142.29, 'tb': 174, 'carbon': 10, 'hvap': 38750, 'cp': 315.5,
                     'antoine': (4.07857, 1501.268, -78.670)},
    # hvap for n-hexadecane is an estimate: the NIST value at 520 K (59.8 kJ/mol)
    # adjusted to the boiling point with the Watson correlation.
    'n-hexadecane': {'mw': 226.44, 'tb': 287, 'carbon': 16, 'hvap': 55000, 'cp': 501.5,
                     'antoine': (4.17312, 1845.672, -117.054)},
}

# Starting mole fractions for the sliders (they add up to 1)
default_fractions = {
    'n-hexane': 0.15, 'benzene': 0.10, 'toluene': 0.15,
    'n-octane': 0.20, 'n-decane': 0.20, 'n-hexadecane': 0.20,
}

# Boiling ranges used by the simple method, °C
cut_ranges = {
    'Naphtha': (0, 100),
    'Kerosene': (100, 150),
    'Diesel': (150, 200),
    'Residue': (200, 400),
}
cuts = list(cut_ranges)

PRESSURE_BAR = 1.01325  # atmospheric pressure


# ---------------------------------------------------------------------------
# Method 1: simple boiling-point cut
# ---------------------------------------------------------------------------
def boiling_point_split(feed):
    """Send each component entirely to the cut that contains its boiling point."""
    products = {cut: {c: 0.0 for c in feed} for cut in cuts}
    for c, flow in feed.items():
        for cut, (low, high) in cut_ranges.items():
            if low <= components[c]['tb'] < high:
                products[cut][c] = flow
                break
    return products


# ---------------------------------------------------------------------------
# Method 2: vapour-liquid equilibrium (VLE)
# ---------------------------------------------------------------------------
def k_value(component, temp_c):
    """Raoult's law: K = y/x = vapour pressure / total pressure."""
    a, b, c = components[component]['antoine']
    vapour_pressure = 10 ** (a - b / (temp_c + 273.15 + c))
    return vapour_pressure / PRESSURE_BAR


def flash(feed, temp_c):
    """Split a stream into vapour and liquid in equilibrium at temp_c.

    Solves the Rachford-Rice equation for V, the fraction of the feed that
    vaporizes:  sum( z * (K - 1) / (1 + V * (K - 1)) ) = 0
    """
    total = sum(feed.values())
    if total == 0:
        return dict(feed), dict(feed)

    z = {c: flow / total for c, flow in feed.items()}
    k = {c: k_value(c, temp_c) for c in feed}

    def rachford_rice(v):
        return sum(z[c] * (k[c] - 1) / (1 + v * (k[c] - 1)) for c in feed)

    if rachford_rice(0) <= 0:      # too cold: nothing vaporizes
        v = 0.0
    elif rachford_rice(1) >= 0:    # too hot: everything vaporizes
        v = 1.0
    else:                          # two phases: find V by bisection
        low, high = 0.0, 1.0
        for _ in range(60):
            v = (low + high) / 2
            if rachford_rice(v) > 0:
                low = v
            else:
                high = v

    vapour = {c: feed[c] * v * k[c] / (1 + v * (k[c] - 1)) for c in feed}
    liquid = {c: max(feed[c] - vapour[c], 0.0) for c in feed}
    return vapour, liquid


def vle_split(feed, temps):
    """Cool the vapour in three steps and draw off the liquid at each one.

    Hottest step -> Residue, then Diesel, then Kerosene.
    The vapour left at the end is Naphtha.
    """
    products = {}
    vapour = feed
    for cut in ['Residue', 'Diesel', 'Kerosene']:
        vapour, products[cut] = flash(vapour, temps[cut])
    products['Naphtha'] = vapour
    return products


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------
def estimate_heat_duty(feed, feed_temp):
    """Heat to warm each component to its boiling point and vaporize it, GJ/hr."""
    duty = 0
    for c, flow in feed.items():
        data = components[c]
        sensible_heat = data['cp'] * (data['tb'] - feed_temp)
        duty += flow * (sensible_heat + data['hvap'])
    return duty / 1e6  # kmol/hr x J/mol = kJ/hr, then to GJ/hr


def summary_table(products):
    rows = []
    for cut in cuts:
        flows = products[cut]
        molar = sum(flows.values())
        mass = sum(flow * components[c]['mw'] for c, flow in flows.items()) / 1000
        if molar > 1e-9:
            avg_bp = sum(flow * components[c]['tb'] for c, flow in flows.items()) / molar
            avg_carbon = sum(flow * components[c]['carbon'] for c, flow in flows.items()) / molar
        else:
            avg_bp = avg_carbon = None
        rows.append({
            'Product Cut': cut,
            'Molar Flow (kmol/hr)': molar,
            'Mass Flow (tonnes/hr)': mass,
            'Avg Boiling Point (°C)': avg_bp,
            'Avg Carbon Number': avg_carbon,
        })
    return pd.DataFrame(rows)


def recovery_table(products, feed):
    """Percentage of each component that ends up in each cut."""
    rows = []
    for c, flow in feed.items():
        if flow > 0:
            row = {'Component': c}
            row.update({cut: 100 * products[cut][c] / flow for cut in cuts})
            rows.append(row)
    return pd.DataFrame(rows)


def plot_products(products):
    fig, ax = plt.subplots()
    bottom = [0.0] * len(cuts)
    for c in components:
        values = [products[cut][c] for cut in cuts]
        ax.bar(cuts, values, bottom=bottom, label=c)
        bottom = [b + v for b, v in zip(bottom, values)]
    ax.set_ylabel('Molar flow (kmol/hr)')
    ax.set_title('What each product contains')
    ax.set_ylim(0, max(bottom) * 1.12)
    for i, total in enumerate(bottom):
        ax.text(i, total + max(bottom) * 0.02, f'{total:.1f}', ha='center')
    ax.legend(loc='center left', bbox_to_anchor=(1, 0.5), frameon=False)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
st.title("Crude Distillation Column Simulator")
st.markdown("Adjust the feed and operating conditions to see the resulting products.")

st.sidebar.header("Feed")
feed_flow = st.sidebar.number_input("Feed flow (kmol/hr)", 1.0, 10000.0, 100.0, 10.0)
feed_temp = st.sidebar.slider("Feed temperature (°C)", 0, 60, 25)

st.sidebar.subheader("Mole fractions")
inputs = {c: st.sidebar.slider(c, 0.0, 1.0, default_fractions[c], 0.01) for c in components}

st.sidebar.header("Separation")
method = st.sidebar.radio("Method", ["Vapour-liquid equilibrium", "Simple boiling-point cut"])
temps = {}
if method == "Vapour-liquid equilibrium":
    temps['Residue'] = st.sidebar.slider("Residue draw temperature (°C)", 150, 300, 200)
    temps['Diesel'] = st.sidebar.slider("Diesel draw temperature (°C)", 100, 250, 150)
    temps['Kerosene'] = st.sidebar.slider("Kerosene draw temperature (°C)", 50, 200, 115)

total = sum(inputs.values())
if total == 0:
    st.warning("Set at least one mole fraction above 0.")
    st.stop()
if temps and not temps['Residue'] > temps['Diesel'] > temps['Kerosene']:
    st.warning("Draw temperatures must go from hottest to coolest: Residue, Diesel, Kerosene.")
    st.stop()
if abs(total - 1) > 0.001:
    st.info(f"Your mole fractions add up to {total:.2f}, so they were scaled to add up to 1.")

feed = {c: feed_flow * x / total for c, x in inputs.items()}
products = vle_split(feed, temps) if temps else boiling_point_split(feed)

summary = summary_table(products)
st.subheader("Product summary")
st.dataframe(summary.round(2), hide_index=True)

st.metric("Heat duty to vaporize the feed", f"{estimate_heat_duty(feed, feed_temp):.2f} GJ/hr")

fig = plot_products(products)
st.pyplot(fig)
plt.close(fig)

recovery = recovery_table(products, feed)
st.subheader("Where each component goes (%)")
st.dataframe(recovery.round(1), hide_index=True)

col1, col2 = st.columns(2)
col1.download_button("Download product summary (CSV)", summary.to_csv(index=False),
                     "product_summary.csv", "text/csv")
col2.download_button("Download component split (CSV)", recovery.to_csv(index=False),
                     "component_split.csv", "text/csv")

with st.expander("Model assumptions"):
    st.markdown("""
- Pressure is constant at 1 atm, and mixtures are ideal (Raoult's law).
- The equilibrium method is a series of single flash steps with no trays or reflux,
  so its cuts overlap more than they would in a real column.
- Vapour pressures use the Antoine equation, extrapolated outside its fitted
  temperature range for some components.
- Heat duty is for vaporizing the whole feed, using constant liquid heat capacities.
""")
