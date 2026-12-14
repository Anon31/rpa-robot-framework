*** Settings ***
Documentation       Scénario RPA bout-en-bout — Génération & Diaporama PowerPoint (.pptx) en direct.
...                 Interroge Open-Meteo pour la météo du lendemain (Toulouse par défaut), génère un
...                 PowerPoint 16:9 (3 slides) sur le Bureau Windows, vérifie son contenu depuis WSL,
...                 puis l'ouvre dans Microsoft PowerPoint et lance le diaporama (F5) en direct.
Library             OperatingSystem
Library             ../libraries/WeatherLibrary.py
Library             Remote    ${REMOTE_URL}    WITH NAME    WinGUI
Resource            ../resources/windows_interop.resource


*** Variables ***
${REMOTE_URL}       http://127.0.0.1:8270
${CITY}             Toulouse


*** Test Cases ***
Generer Et Presenter Le PowerPoint Meteo De Demain En Direct
    [Documentation]    Génère un rapport PowerPoint 3 slides pour la météo de demain, vérifie le
    ...                contenu du .pptx côté WSL, puis ouvre Microsoft PowerPoint en mode diaporama
    ...                (F5) et fait défiler les 3 slides avec capture d'écran dans log.html.
    [Tags]    meteo    powerpoint    pptx    e2e    remote    wsl-to-windows
    # 1. Collecte des données météo J+1 via Open-Meteo (WSL)
    ${weather}=    Get Tomorrow Weather Data    ${CITY}
    Log    Météo de demain (${weather}[date]) à ${weather}[city] : ${weather}[condition], ${weather}[temp_min]°C / ${weather}[temp_max]°C    console=True

    # 2. Résolution du Bureau Windows et génération du .pptx 3 slides
    ${filename}=    Set Variable    rapport_meteo_${weather}[city_slug]_${weather}[date].pptx
    ${win_desktop}=    Get Windows Desktop Path
    ${wsl_desktop}=    Convert Windows Path To WSL    ${win_desktop}
    ${win_pptx_path}=    Set Variable    ${win_desktop}\\${filename}
    ${wsl_pptx_path}=    Join Path    ${wsl_desktop}    ${filename}

    Build Weather Powerpoint Report    ${weather}    ${wsl_pptx_path}
    File Should Exist    ${wsl_pptx_path}

    # 3. Vérification automatisée du texte embarqué dans les 3 slides du .pptx
    ${pptx_text}=    Extract Powerpoint Text    ${wsl_pptx_path}
    Should Contain    ${pptx_text}    ${weather}[city]
    Should Contain    ${pptx_text}    ${weather}[date]
    Should Contain    ${pptx_text}    ${weather}[temp_max]

    # 4. Ouverture en direct dans Microsoft PowerPoint + Diaporama (F5)
    WinGUI.Open File On Windows    ${win_pptx_path}    2.0
    WinGUI.Wait And Focus Window    PowerPoint    20.0
    WinGUI.Sleep Windows    1.5

    # Lance le diaporama plein écran et fait défiler les 3 slides
    WinGUI.Press Key    f5    2.5
    WinGUI.Take Screenshot    ${win_desktop}\\pptx_slide1.png

    WinGUI.Press Key    right    2.5
    WinGUI.Take Screenshot    ${win_desktop}\\pptx_slide2.png

    WinGUI.Press Key    right    2.5
    WinGUI.Take Screenshot    ${win_desktop}\\pptx_slide3.png

    # Quitte le plein écran (laisse PowerPoint ouvert sur la présentation)
    WinGUI.Press Key    esc    1.0

    # 5. Archive les 3 captures dans results/ et les intègre dans log.html
    Create Directory    ${OUTPUT DIR}
    Move File    ${wsl_desktop}/pptx_slide1.png    ${OUTPUT DIR}/pptx_slide1.png
    Move File    ${wsl_desktop}/pptx_slide2.png    ${OUTPUT DIR}/pptx_slide2.png
    Move File    ${wsl_desktop}/pptx_slide3.png    ${OUTPUT DIR}/pptx_slide3.png

    Log    [Météo PowerPoint RPA] Présentation générée et projetée : ${win_pptx_path}    console=True
    Log    <h3>Slide 1 — Couverture</h3><img src="pptx_slide1.png" width="800px">    html=True
    Log    <h3>Slide 2 — Indicateurs clés</h3><img src="pptx_slide2.png" width="800px">    html=True
    Log    <h3>Slide 3 — Conseil RPA & Traçabilité</h3><img src="pptx_slide3.png" width="800px">    html=True
