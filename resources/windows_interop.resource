*** Settings ***
Documentation       Mots-clés réutilisables pour l'interopérabilité WSL <-> Windows
...                 (résolution du Bureau Windows, conversion de chemins et appels PowerShell).
Library             Process
Library             String


*** Keywords ***
Run PowerShell Command
    [Documentation]    Exécute une commande PowerShell côté Windows depuis WSL en forçant
    ...                l'encodage UTF-8 sur la sortie standard, vérifie le code retour (0)
    ...                et retourne la sortie nettoyée.
    [Arguments]    ${command}
    ${utf8_command}=    Set Variable    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8; ${command}
    ${result}=    Run Process
    ...    powershell.exe
    ...    -NoProfile
    ...    -NonInteractive
    ...    -Command
    ...    ${utf8_command}
    Should Be Equal As Integers    ${result.rc}    0    msg=Erreur PowerShell: ${result.stderr}
    ${output}=    Strip String    ${result.stdout}
    RETURN    ${output}

Get Windows Desktop Path
    [Documentation]    Retourne le chemin Windows exact du Bureau de l'utilisateur courant
    ...                (gère automatiquement Desktop, Bureau et redirection OneDrive).
    ${win_desktop}=    Run PowerShell Command    [Environment]::GetFolderPath('Desktop')
    Should Not Be Empty    ${win_desktop}    msg=Impossible de résoudre le chemin du Bureau Windows.
    RETURN    ${win_desktop}

Convert Windows Path To WSL
    [Documentation]    Convertit un chemin Windows (ex: C:\Users\...) en chemin WSL (/mnt/c/Users/...).
    [Arguments]    ${windows_path}
    ${result}=    Run Process    wslpath    -u    ${windows_path}
    Should Be Equal As Integers    ${result.rc}    0    msg=Erreur wslpath: ${result.stderr}
    ${wsl_path}=    Strip String    ${result.stdout}
    RETURN    ${wsl_path}

Get WSL Path To Windows Desktop
    [Documentation]    Retourne le chemin WSL pointant directement vers le Bureau Windows.
    ${win_desktop}=    Get Windows Desktop Path
    ${wsl_desktop}=    Convert Windows Path To WSL    ${win_desktop}
    RETURN    ${wsl_desktop}
