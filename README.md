# RPA avec Robot Framework (WSL → Windows) — Bulletin Météo PowerPoint

Projet de TP Master 2 (*Technologies RPA et Automatisation des Tâches*) démontrant comment orchestrer un automate **Robot Framework** depuis **WSL (Linux)** pour générer et présenter automatiquement un **rapport PowerPoint (`.pptx`)** sur l'hôte **Windows** de la même machine.

## Fonctionnement de l'automate

1. **Collecte (WSL — API Open-Meteo)** : la librairie Python personnalisée `libraries/WeatherLibrary.py` géocode la ville demandée (**Toulouse** par défaut, paramétrable) et récupère les prévisions du lendemain (`J+1`).
2. **Génération Office (WSL — `python-pptx`)** : création d'une présentation PowerPoint 16:9 (3 slides : couverture, indicateurs clés, conseil RPA & traçabilité) directement sur le **Bureau Windows** (résolu dynamiquement via `resources/windows_interop.resource`).
3. **Vérification automatisée (WSL)** : relecture du texte contenu dans le `.pptx` pour valider la présence de la ville, de la date et des températures.
4. **Pilotage GUI en direct (Windows — `Remote Library`)** : l'agent `windows_agent/gui_agent.py` (port `8270`) ouvre la présentation dans **Microsoft PowerPoint**, lance le diaporama plein écran (`F5`), fait défiler les 3 slides et enregistre une capture d'écran de chaque slide intégrée dans `results/log.html`.

## Structure du projet

```text
.
├── .gitignore
├── README.md
├── requirements.txt
├── libraries/
│   └── WeatherLibrary.py             # API Open-Meteo + génération & lecture PowerPoint
├── resources/
│   └── windows_interop.resource      # Résolution Bureau Windows + wslpath + PowerShell UTF-8
├── scripts/
│   └── run_meteo_pptx_rpa.sh         # Détecte l'IP Windows et lance l'automate PowerPoint
├── tests/
│   └── meteo_powerpoint_rpa.robot    # Suite Robot Framework bout-en-bout
└── windows_agent/
    ├── gui_agent.py                  # Serveur RobotRemoteServer côté Windows
    └── requirements-windows.txt      # Dépendances Python côté Windows
```

## Installation

### 1. Côté WSL (Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Côté Windows (PowerShell)

```powershell
pip install -r (wsl wslpath -w /home/tom/rpa-robot-framework/windows_agent/requirements-windows.txt)
```

## Exécution

### 1. Démarrer l'agent GUI côté Windows (PowerShell)

```powershell
python (wsl wslpath -w /home/tom/rpa-robot-framework/windows_agent/gui_agent.py)
```

### 2. Lancer l'automate depuis WSL (`.venv` activé)

```bash
# Toulouse par défaut
bash scripts/run_meteo_pptx_rpa.sh

# Ou n'importe quelle autre ville
bash scripts/run_meteo_pptx_rpa.sh Castres
```

### 3. Consulter le rapport Robot Framework (avec les captures des 3 slides)

```bash
explorer.exe results/log.html
```
