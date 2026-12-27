#!/usr/bin/env bash
# À lancer UNE FOIS, en root, juste après l'installation de Proxmox VE 9 sur un vieux portable.
# Dépôts gratuits, couvercle fermé sans mise en veille, écran éteint, sauvegarde le dimanche (VM 100 et conteneur 101).
set -euo pipefail

[[ $EUID -eq 0 ]] || { echo "À lancer en root."; exit 1; }
SRC=/etc/apt/sources.list.d
CODENAME=$(. /etc/os-release && echo "$VERSION_CODENAME")   # trixie pour Proxmox VE 9

echo "== Dépôts : désactivation des dépôts entreprise =="
for f in "$SRC/pve-enterprise.sources" "$SRC/ceph.sources"; do
  if [[ -f $f ]] && ! grep -q '^Enabled: false' "$f"; then
    echo "Enabled: false" >> "$f"
    echo "   désactivé : $f"
  fi
done

echo "== Dépôts : ajout du dépôt no-subscription =="
if [[ ! -f $SRC/proxmox.sources ]]; then
  cat > "$SRC/proxmox.sources" <<EOF
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: $CODENAME
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
fi

echo "== Mise à jour du système =="
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get -y dist-upgrade

echo "== Portable : couvercle et mise en veille =="
mkdir -p /etc/systemd/logind.conf.d
cat > /etc/systemd/logind.conf.d/portable-serveur.conf <<'EOF'
[Login]
HandleLidSwitch=ignore
HandleLidSwitchExternalPower=ignore
HandleLidSwitchDocked=ignore
HandleSuspendKey=ignore
HandleHibernateKey=ignore
EOF
systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target >/dev/null
systemctl restart systemd-logind

# écran de la console éteint après 1 minute (économise l'écran du portable)
if ! grep -q 'consoleblank=60' /etc/default/grub; then
  sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT="\(.*\)"/GRUB_CMDLINE_LINUX_DEFAULT="\1 consoleblank=60"/' /etc/default/grub
  update-grub
fi

echo "== Sauvegarde hebdomadaire (dimanche 3 h, 4 copies gardées) =="
if ! pvesh get /cluster/backup --output-format json | grep -q '"comment":"maison"'; then
  pvesh create /cluster/backup --schedule "sun 03:00" --vmid 100,101 --storage local \
    --mode snapshot --compress zstd --prune-backups keep-last=4 --enabled 1 --comment maison
fi

echo
echo "Terminé. Redémarrer (commande : reboot), puis lancer 2-creer-vm-homeassistant.sh."
