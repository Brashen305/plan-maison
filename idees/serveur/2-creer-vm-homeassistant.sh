#!/usr/bin/env bash
# Crée la VM Home Assistant OS (n° 100) sur Proxmox, en root : 2 cœurs, 3 Go de RAM, 32 Go, démarrage automatique,
# et un watchdog matériel qui redémarre la VM si son système se fige.
set -euo pipefail

VMID=${VMID:-100}
NOM=homeassistant
RAM=${RAM:-3072}
COEURS=${COEURS:-2}
DISQUE=${DISQUE:-32G}

[[ $EUID -eq 0 ]] || { echo "À lancer en root."; exit 1; }
if qm status "$VMID" >/dev/null 2>&1; then echo "La VM $VMID existe déjà : rien à faire."; exit 0; fi

# stockage des disques : local-lvm (installation par défaut), sinon local-zfs, sinon local
STOCKAGE=""
for s in local-lvm local-zfs local; do
  if pvesm status --content images 2>/dev/null | awk 'NR>1{print $1}' | grep -qx "$s"; then STOCKAGE=$s; break; fi
done
[[ -n $STOCKAGE ]] || { echo "Aucun stockage pour les disques de VM."; exit 1; }
echo "Stockage : $STOCKAGE"

echo "== Recherche de la dernière version de Home Assistant OS =="
DEBIAN_FRONTEND=noninteractive apt-get install -y -q curl xz-utils jq >/dev/null
# La dernière version publiée qui a VRAIMENT son image qcow2 (une version toute neuve peut être annoncée
# avant que ses fichiers soient en ligne). HAOS_VERSION=x.y pour forcer.
if [[ -n ${HAOS_VERSION:-} ]]; then
  VERSION=$HAOS_VERSION
  URL="https://github.com/home-assistant/operating-system/releases/download/${VERSION}/haos_ova-${VERSION}.qcow2.xz"
else
  URL=""
  for u in $(curl -fsSL "https://api.github.com/repos/home-assistant/operating-system/releases?per_page=8" \
      | jq -r '.[] | select(.draft==false and .prerelease==false) | .assets[]
               | select(.name|test("^haos_ova-.*\\.qcow2\\.xz$")) | .browser_download_url'); do
    if curl -fsIL -o /dev/null "$u"; then URL=$u; break; fi
    echo "  pas encore en ligne : $u"
  done
  [[ -n $URL ]] || { echo "Aucune image HAOS qcow2 téléchargeable trouvée."; exit 1; }
  VERSION=$(basename "$URL" | sed -E 's/^haos_ova-(.*)\.qcow2\.xz$/\1/')
fi
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
echo "Téléchargement de HAOS $VERSION…"
curl -fL --progress-bar -o "$TMP/haos.qcow2.xz" "$URL"
xz -d "$TMP/haos.qcow2.xz"

echo "== Création de la VM $VMID =="
qm create "$VMID" --name "$NOM" --machine q35 --bios ovmf --ostype l26 \
  --cores "$COEURS" --memory "$RAM" --balloon 0 --cpu host \
  --net0 virtio,bridge=vmbr0 --scsihw virtio-scsi-single \
  --agent enabled=1 --onboot 1 --startup order=1 \
  --watchdog model=i6300esb,action=reset \
  --efidisk0 "$STOCKAGE:0,efitype=4m,pre-enrolled-keys=0" \
  --description "Home Assistant OS $VERSION"

qm disk import "$VMID" "$TMP/haos.qcow2" "$STOCKAGE"
DISQUE_IMPORTE=$(qm config "$VMID" | awk -F': ' '/^unused0/{print $2}')
[[ -n $DISQUE_IMPORTE ]] || { echo "Import du disque introuvable."; exit 1; }
qm set "$VMID" --scsi0 "$DISQUE_IMPORTE,discard=on,ssd=1" --boot order=scsi0
qm disk resize "$VMID" scsi0 "$DISQUE"

qm start "$VMID"
echo
echo "VM $VMID démarrée. Dans 2 à 5 minutes, Home Assistant répondra sur http://homeassistant.local:8123"
echo "(ou http://<adresse IP de la VM>:8123 — voir l'onglet Résumé de la VM dans Proxmox)."
