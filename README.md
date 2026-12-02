English | [Français](README.fr.md)

# Two-wheel parking in Grand Paris Seine Ouest

Individual project for my Data Analysis course at EFREI Paris. I took the open data on bike and motorbike parking spots in GPSO (8 cities: Boulogne-Billancourt, Issy-les-Moulineaux, Meudon, Sèvres, Vanves, Chaville, Ville-d'Avray and Marnes-la-Coquette) and built a Streamlit dashboard to see where the spots are and how the network has grown.

The cleaned dataset has 1,451 parking sites and about 10,800 spaces.

## What's in the app

You pick a city, a type of facility, bikes or motorbikes, and a range of creation years in the sidebar. The page then updates:

- a few KPIs (number of sites, total capacity, median capacity per site)
- a map of all the sites
- charts on the split between bikes and motorbikes and on each city
- a table you can download as CSV

## Data cleaning

The raw file comes from the GPSO open data portal (`data/stationnement-2-roues.csv`). In `app.ipynb` I renamed the columns, split the GPS field into latitude and longitude, cleaned up the city names and removed duplicates. The app reads the cleaned file `data/parking_tw_clean.csv`.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Built with Python, pandas, Streamlit and Plotly.
