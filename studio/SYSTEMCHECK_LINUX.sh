#!/usr/bin/env bash
# Read-only; no sudo; avoids distro-specific '-h' or '--h' switches.
set -u
printf '%s\n' '=== RenderFarm Linux-Systemcheck (nur lesend) ==='
if test -r /etc/os-release; then
  ( . /etc/os-release; printf 'System: %s\n' "${PRETTY_NAME:-unbekannt}" )
else
  printf '%s\n' 'System: nicht erkannt'
fi
printf 'Kernel: %s\n' "$(uname -r)"
if command -v nvidia-smi >/dev/null 2>&1; then
  printf '%s\n' 'Grafikkarte / VRAM (MiB) / Treiber:'
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits || true
else
  printf '%s\n' 'nvidia-smi fehlt; Treiber / Hardware pruefen.'
fi
if test -r /proc/meminfo; then
  awk '/^MemTotal:/ {printf "RAM gesamt: %.1f GiB\n", $2/1048576; exit}' /proc/meminfo
fi
if command -v df >/dev/null 2>&1; then
  df -Pk "$HOME" | awk 'NR==2 {printf "Freier HOME-Speicher: %.1f GiB\n", $4/1048576}'
fi
printf '%s\n' 'Fertig. Nichts installiert, geschrieben oder hochgeladen.'
