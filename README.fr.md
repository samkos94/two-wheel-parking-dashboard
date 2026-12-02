[English](README.md) | Français

# Stationnement deux-roues à Grand Paris Seine Ouest

Projet individuel du cours de Data Analysis à l'EFREI Paris. J'ai repris les données ouvertes sur les places de stationnement vélos et motos de GPSO (8 villes : Boulogne-Billancourt, Issy-les-Moulineaux, Meudon, Sèvres, Vanves, Chaville, Ville-d'Avray et Marnes-la-Coquette) et j'ai construit un dashboard Streamlit pour voir où se trouvent les places et comment le réseau a évolué.

Après nettoyage, le jeu de données compte 1 451 emplacements et environ 10 800 places.

## Ce que fait l'appli

Dans la barre latérale, on choisit une ville, un type d'emplacement, vélos ou motos, et une période de création. La page se met à jour avec :

- quelques indicateurs (nombre d'emplacements, capacité totale, capacité médiane)
- une carte de tous les emplacements
- des graphiques sur la répartition vélos / motos et par ville
- un tableau téléchargeable en CSV

## Nettoyage des données

Le fichier brut vient du portail open data de GPSO (`data/stationnement-2-roues.csv`). Dans `app.ipynb`, j'ai renommé les colonnes, séparé le champ GPS en latitude et longitude, harmonisé les noms de villes et supprimé les doublons. L'appli lit le fichier nettoyé `data/parking_tw_clean.csv`.

## Lancer l'appli

```bash
pip install -r requirements.txt
streamlit run app.py
```

Fait avec Python, pandas, Streamlit et Plotly.
