#!/usr/bin/env bash
set -euo pipefail

CITY="${1:-Toulouse}"
PORT="${2:-8270}"
WIN_GATEWAY="$(ip route show | awk '/default/ {print $3; exit}')"

HOST_IP=""
for candidate in "127.0.0.1" "${WIN_GATEWAY}"; do
    if [ -n "${candidate}" ] && timeout 1 bash -c "</dev/tcp/${candidate}/${PORT}" 2>/dev/null; then
        HOST_IP="${candidate}"
        break
    fi
done

if [ -z "${HOST_IP}" ]; then
    echo "Erreur : aucun agent Windows GUI détecté sur le port ${PORT} (testé : 127.0.0.1 et ${WIN_GATEWAY})."
    echo ""
    echo "Lance d'abord l'agent dans un terminal Windows (PowerShell) :"
    echo "   python (wsl wslpath -w /home/tom/rpa-robot-framework/windows_agent/gui_agent.py)"
    exit 1
fi

echo "Agent Windows détecté sur http://${HOST_IP}:${PORT} — PowerPoint Météo pour : ${CITY}"
robot -d results \
    --variable "REMOTE_URL:http://${HOST_IP}:${PORT}" \
    --variable "CITY:${CITY}" \
    tests/meteo_powerpoint_rpa.robot
