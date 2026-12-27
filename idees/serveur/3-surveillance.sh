#!/usr/bin/env bash
# Filets indépendants, à lancer une fois en root sur Proxmox :
#   URL_HA=http://… URL_APP=http://… bash 3-surveillance.sh
# 1. l'hôte vérifie Home Assistant (VM 100) et l'application (conteneur 101) toutes les 5 min : 15 min sans réponse,
#    il redémarre (3 fois par jour au plus) et envoie un courriel ; 2. watchdog de la VM ; 3. redémarrage après une
#    panique du noyau ; 4. santé du disque.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "À lancer en root."; exit 1; }

VM_HA=${VM_HA:-100}
CT_APP=${CT_APP:-101}
URL_HA=${URL_HA:?exemple : URL_HA=http://192.168.1.20:8123/manifest.json}
URL_APP=${URL_APP:?exemple : URL_APP=http://192.168.1.21:8099/sante}

apt-get install -y -q curl bsd-mailx >/dev/null 2>&1 || true   # « mail » pour les avertissements
echo "== 1. Surveillance de Home Assistant et de l'application =="
cat > /usr/local/bin/surveiller-maison.sh <<EOF
#!/usr/bin/env bash
# Lancé toutes les 5 min (surveiller-maison.timer). 3 échecs de suite (15 min) -> redémarrage.
ETAT=/var/lib/surveiller-maison
mkdir -p "\$ETAT"
JOUR=\$(date +%F)
noter() { logger -t surveiller-maison "\$1"; echo "\$(date '+%F %T') \$1" >> "\$ETAT/journal.log"; }
avertir() { printf '%s\n\nJournal : %s/journal.log\n' "\$2" "\$ETAT" | mail -s "[serveur maison] \$1" root 2>/dev/null || true; }

verifier() {  # nom, url, commande de redémarrage, commande « est-il démarré ? », commande de démarrage
  local nom=\$1 url=\$2 redemarrer=\$3 statut=\$4 demarrer=\$5
  local echecs="\$ETAT/\$nom.echecs" compte="\$ETAT/\$nom.\$JOUR"
  if curl -fsS -m 20 -o /dev/null "\$url"; then
    [[ -s \$echecs && \$(cat "\$echecs") -ge 3 ]] && { noter "\$nom répond de nouveau"; avertir "\$nom est revenu" "\$nom répond de nouveau."; }
    echo 0 > "\$echecs"; return
  fi
  local n=\$(( \$(cat "\$echecs" 2>/dev/null || echo 0) + 1 ))
  echo "\$n" > "\$echecs"
  noter "\$nom ne répond pas (\$n)"
  (( n % 3 == 0 )) || return
  local deja=\$(cat "\$compte" 2>/dev/null || echo 0)
  if (( deja >= 3 )); then
    if [[ ! -e "\$ETAT/\$nom.alerte.\$JOUR" ]]; then
      touch "\$ETAT/\$nom.alerte.\$JOUR"
      avertir "\$nom en panne" "\$nom ne répond plus et a déjà été redémarré 3 fois aujourd'hui : intervention nécessaire."
    fi
    return
  fi
  echo \$(( deja + 1 )) > "\$compte"
  if \$statut | grep -q running; then
    noter "redémarrage de \$nom (\$(( deja + 1 ))/3 aujourd'hui)"; \$redemarrer
  else
    noter "\$nom était arrêté : démarrage"; \$demarrer
  fi
  avertir "\$nom redémarré" "\$nom ne répondait plus depuis environ \$(( n * 5 )) min ; redémarrage lancé (\$(( deja + 1 ))/3 aujourd'hui)."
}

relancer_ha() { qm resume $VM_HA 2>/dev/null; qm reset $VM_HA; }   # une VM mise en pause ne repart pas sur un simple reset
verifier home-assistant "$URL_HA" relancer_ha "qm status $VM_HA" "qm start $VM_HA"
verifier application "$URL_APP" "pct reboot $CT_APP" "pct status $CT_APP" "pct start $CT_APP"
find "\$ETAT" -name '*.20*' -mtime +7 -delete 2>/dev/null || true
EOF
chmod +x /usr/local/bin/surveiller-maison.sh

cat > /etc/systemd/system/surveiller-maison.service <<'EOF'
[Unit]
Description=Surveillance de Home Assistant et de l'application
After=pve-guests.service
[Service]
Type=oneshot
ExecStart=/usr/local/bin/surveiller-maison.sh
EOF
cat > /etc/systemd/system/surveiller-maison.timer <<'EOF'
[Unit]
Description=Surveillance toutes les 5 minutes
[Timer]
OnBootSec=10min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now surveiller-maison.timer

echo "== 2. Watchdog matériel de la VM Home Assistant =="
if qm status "$VM_HA" >/dev/null 2>&1; then
  if ! qm config "$VM_HA" | grep -q '^watchdog:'; then
    qm set "$VM_HA" --watchdog model=i6300esb,action=reset
    echo "Watchdog ajouté : il prendra effet au prochain arrêt complet de la VM (qm shutdown $VM_HA puis qm start $VM_HA)."
  else
    echo "Watchdog déjà en place."
  fi
fi

echo "== 3. Redémarrage de l'hôte après une panique du noyau =="
cat > /etc/sysctl.d/90-maison-panique.conf <<'EOF'
kernel.panic = 10
kernel.panic_on_oops = 1
EOF
sysctl -q --system

echo "== 4. Santé du disque (SMART) =="
apt-get install -y -q smartmontools >/dev/null
if ! grep -q '^# maison' /etc/smartd.conf; then
  sed -i 's/^DEVICESCAN/#DEVICESCAN/' /etc/smartd.conf
  cat >> /etc/smartd.conf <<'EOF'
# maison : test court chaque nuit à 2 h, long le samedi à 3 h ; courriel à root au moindre souci
DEVICESCAN -a -o on -S on -n standby,q -s (S/../.././02|L/../../6/03) -W 4,50,60 -m root -M exec /usr/share/smartmontools/smartd-runner
EOF
fi
systemctl enable --now smartd >/dev/null 2>&1 || systemctl enable --now smartmontools >/dev/null 2>&1 || true
smartctl -H /dev/sda | sed -n '/overall-health/p' || true

echo "== 5. Vérifications =="
qm config "$VM_HA" 2>/dev/null | grep -E '^(onboot|startup|watchdog):' || true
pct config "$CT_APP" 2>/dev/null | grep -E '^(onboot|startup):' || true
systemctl list-timers surveiller-maison.timer --no-pager | sed -n 2p
echo "Test du courriel :"; echo "Test des sécurités du serveur." | mail -s "[serveur maison] test" root && echo "envoyé à root (vérifie aussi les indésirables)"
echo
echo "Terminé. Journal de la surveillance : /var/lib/surveiller-maison/journal.log"
