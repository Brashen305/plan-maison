#!/usr/bin/env bash
# Certains vieux portables ne voient pas le câble Ethernet au démarrage : il faut le débrancher et le rebrancher.
# Ce script réveille le port chaque minute s'il n'a pas de lien. En root sur Proxmox, seulement si on a ce problème.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "À lancer en root."; exit 1; }
PORT=$(ls /sys/class/net/vmbr0/brif 2>/dev/null | grep -v -E '^(tap|veth|fwpr|fwln)' | head -1 || true)
[[ -n $PORT ]] || { echo "Port physique de vmbr0 introuvable."; exit 1; }
PILOTE=$(basename "$(readlink -f /sys/class/net/$PORT/device/driver)" 2>/dev/null || echo "?")
echo "Port Ethernet : $PORT (pilote $PILOTE)"
command -v ethtool >/dev/null || apt-get install -y -q ethtool >/dev/null

echo "== 1. Réveil du port Ethernet =="
cat > /usr/local/bin/reveil-reseau.sh <<EOF
#!/usr/bin/env bash
# Réveille le port $PORT quand il n'a pas de lien.
PORT=$PORT
PILOTE=$PILOTE
ETAT=/var/lib/surveiller-maison
mkdir -p "\$ETAT"
noter() { logger -t reveil-reseau "\$1"; echo "\$(date '+%F %T') reveil-reseau : \$1" >> "\$ETAT/journal.log"; }
lien() { [[ \$(cat /sys/class/net/\$PORT/carrier 2>/dev/null) == 1 ]]; }
attendre() { for _ in \$(seq 1 \$1); do lien && return 0; sleep 1; done; return 1; }

lien && { rm -f "\$ETAT/reseau.coupe"; exit 0; }
[[ -e "\$ETAT/reseau.coupe" ]] || { touch "\$ETAT/reseau.coupe"; noter "pas de lien sur \$PORT"; }

ip link set dev "\$PORT" down; sleep 2; ip link set dev "\$PORT" up
attendre 10 && { noter "lien rétabli (port coupé puis rétabli)"; ifreload -a 2>/dev/null; exit 0; }
ethtool -r "\$PORT" 2>/dev/null
attendre 10 && { noter "lien rétabli (renégociation)"; ifreload -a 2>/dev/null; exit 0; }

# Dernier recours : recharger le pilote, au plus une fois par 10 min.
if [[ \$PILOTE != "?" && ! \$(find "\$ETAT/pilote.recharge" -mmin -10 2>/dev/null) ]]; then
  touch "\$ETAT/pilote.recharge"
  modprobe -r "\$PILOTE" && sleep 2 && modprobe "\$PILOTE"
  sleep 3; ifreload -a 2>/dev/null
  attendre 15 && { noter "lien rétabli (pilote \$PILOTE rechargé)"; exit 0; }
  noter "toujours pas de lien après rechargement du pilote (câble débranché ?)"
fi
exit 0
EOF
chmod +x /usr/local/bin/reveil-reseau.sh

cat > /etc/systemd/system/reveil-reseau.service <<'EOF'
[Unit]
Description=Réveil du port Ethernet sans lien
After=network.target
[Service]
Type=oneshot
ExecStart=/usr/local/bin/reveil-reseau.sh
EOF
cat > /etc/systemd/system/reveil-reseau.timer <<'EOF'
[Unit]
Description=Vérification du lien Ethernet chaque minute
[Timer]
OnBootSec=20s
OnUnitActiveSec=1min
AccuracySec=5s
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now reveil-reseau.timer

echo "Test : câble branché, reboot ; la machine doit revenir seule sur le réseau en 1 à 2 min."
