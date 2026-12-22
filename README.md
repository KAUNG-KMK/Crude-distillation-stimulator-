# Crude Distillation Column Simulator

An interactive web application simulating a simplified petroleum refinery crude distillation column built with Python and Streamlit.

---

## Project Overview

This project models how a six-component feed separates into Naphtha, Kerosene, Diesel and Residue at atmospheric pressure. Users can change the feed and the draw temperatures, then see the product flows, what each product contains, and the heat needed to vaporize the feed.

It is a simplified learning tool, not a full column design.

---

## Features

- **Feed inputs:** flow rate, temperature, and mole fractions of n-hexane, benzene, toluene, n-octane, n-decane and n-hexadecane.
- **Two separation methods:**
  - *Vapour-liquid equilibrium:* Raoult's law with Antoine vapour pressures, solved with the Rachford-Rice equation in three cooling steps.
  - *Simple boiling-point cut:* each component goes entirely into one product.
- **Product summary:** molar and mass flow, average boiling point and average carbon number.
- **Component split:** the percentage of each component that ends up in each product.
- **Heat duty estimate** for vaporizing the feed.
- **Stacked bar chart** of what each product contains.
- **CSV export** of the product summary and component split.

---

## Installation & Running

1. Clone the repository:

    ```bash
    git clone https://github.com/KAUNG-KMK/Crude-distillation-stimulator-.git
    cd Crude-distillation-stimulator-
    ```

2. Install dependencies:

    ```bash
    pip install -r requirements.txt
    ```

3. Run the app:

    ```bash
    streamlit run refineapp.py
    ```

4. The app will open in your default web browser.

---

## Usage

1. Set the feed flow, temperature and mole fractions in the sidebar.
2. Choose a separation method. For the equilibrium method, set the three draw temperatures from hottest to coolest.
3. Compare the products, then download the results as CSV files.

---

## Assumptions

- Pressure is constant at 1 atm, and mixtures are ideal.
- The equilibrium method is a series of single flash steps with no trays or reflux, so its cuts overlap more than they would in a real column.
- The Antoine equation is extrapolated outside its fitted temperature range for some components.
- Liquid heat capacities are constant.

## Data Sources

Property data and Antoine constants are from the [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/). The n-hexadecane heat of vaporization at its boiling point is an estimate, adjusted from the NIST value at 520 K with the Watson correlation.

---

## Future Enhancements

- Add trays and reflux for sharper separation.
- Add a pressure input.
- Compare two feeds side by side.

---

## License

This project is licensed under the MIT License.

---

## Contact

Created by Kaung Min Khant — Chemical Engineering Student  
[GitHub](https://github.com/KAUNG-KMK) | [LinkedIn](https://linkedin.com/in/kaung-kmk)
