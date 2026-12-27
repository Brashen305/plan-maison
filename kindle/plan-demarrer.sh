#!/bin/sh
# Name: Plan de maison - DEMARRER
# Author: Plan de maison
# Branche : la page du plan s'ouvre et l'ecran reste allume. Debranche : liseuse normale.
# Plein ecran : le petit outil « fenetre » (dossier plan-maison, a la racine) agrandit la page par-dessus la barre du Kindle.
# L'interface reste en marche : retour rapide a la liseuse. Sans l'outil, la barre reste visible.
# Si l'ecran reste fige : tenir le bouton 40 s, le Kindle redemarre normalement.
# Rien n'est installe dans le systeme : un redemarrage du Kindle arrete tout (rouvrir ce livre pour relancer).
# Le veilleur tourne depuis /var/tmp, jamais depuis /mnt/us : sinon le mode USB du PC serait bloque.

D="${CH_DOSSIER:-/var/tmp/plan-maison}"
mkdir -p "$D"
fermer() {   # tous les veilleurs, meme coinces : demander, attendre 6 s, puis forcer
  for essai in 1 2 3 4 5 6 7; do
    V=; for c in /proc/[0-9]*/cmdline; do
      if { tr '\0' ' ' < "$c"; } 2>/dev/null | grep -q "^sh $D/veilleur.sh"; then V="$V $(echo "$c" | cut -d/ -f3)"; fi
    done
    [ -z "$V" ] && return
    [ $essai = 1 ] && kill $V 2>/dev/null
    [ $essai = 7 ] && kill -9 $V 2>/dev/null
    sleep 1
  done
}
fermer > /dev/null 2>&1      # tout message s'afficherait sur l'ecran du Kindle

cat > "$D/veilleur.sh" <<'FIN'
#!/bin/sh
D="${CH_DOSSIER:-/var/tmp/plan-maison}"
URL=$(head -n 1 "${CH_RACINE:-/mnt/us}/plan-maison/adresse.txt" 2>/dev/null | tr -d '\r ')
PRISE="${CH_PRISE:-/sys/class/power_supply/bd71827_ac/online}"   # 1 = branche, meme batterie pleine
PAS="${CH_PAS:-3}"
OUTIL="${CH_OUTIL:-/mnt/us/plan-maison/fenetre}"
[ -n "$DISPLAY" ] || export DISPLAY=:0
export PATH="$PATH:/sbin:/usr/sbin"

lu() { lipc-get-prop "$1" "$2" 2>/dev/null; }
met() { lipc-set-prop "$1" "$2" "$3" 2>/dev/null; }
note() {
  echo "$(date '+%m-%d %H:%M:%S') $*" >> "$D/journal.txt"
  if [ "$(wc -l < "$D/journal.txt")" -gt 400 ]; then tail -n 200 "$D/journal.txt" > "$D/j2" && mv "$D/j2" "$D/journal.txt"; fi
}
prise() { [ "$(cat "$PRISE" 2>/dev/null)" = 1 ]; }
RAPPORT="$D/navigateur.txt"
preparer() {   # l'outil est copie dans un dossier d'ou le Kindle accepte d'executer
  for d in "$D" /var/local /tmp; do
    cp "$OUTIL" "$d/fenetre-plan" 2>> "$RAPPORT" && chmod 755 "$d/fenetre-plan"
    if "$d/fenetre-plan" liste >> "$RAPPORT" 2>&1; then FEN="$d/fenetre-plan"; note "outil pret ($d)"; return; fi
    rm -f "$d/fenetre-plan"
  done
  note "outil absent ou refuse : la barre restera visible"
}
agrandir() {
  [ -n "$FEN" ] || return 0
  for mot in com.lab126.browser kindle_browser browser; do
    rep=$("$FEN" plein "$mot" "$D/place" 2>&1); c=$?
    [ $c = 0 ] && { case "$rep" in deja*) ;; *) note "$rep";; esac; return 0; }
  done
  return 1
}
ouvrir() {
  met com.lab126.appmgrd start "app://com.lab126.browser?view=$URL"
  n2=0; while [ $n2 -lt 12 ]; do sleep 2; agrandir && break; n2=$((n2 + 1)); done
  [ $n2 -lt 12 ] || note "fenetre de la page introuvable : $rep"
  tours=0
}
constater() {   # une fois par branchement : de quoi comprendre depuis le PC
  [ -n "$FEN" ] || return
  { echo "=== page ouverte, devant : $(lu com.lab126.appmgrd activeApp)"; "$FEN" liste; "$FEN" photo "$D/ecran.raw"; } >> "$RAPPORT" 2>&1
  [ "$(lu com.lab126.volumd userstoreIsAvailable)" = 0 ] || cp "$D/ecran.raw" "${CH_RACINE:-/mnt/us}/plan-ecran.raw" 2>/dev/null
  copier
}
copier() {   # journal lisible depuis le PC ; jamais quand le stockage est prete au PC
  [ "$(lu com.lab126.volumd userstoreIsAvailable)" = 0 ] || cp "$D/journal.txt" "${CH_RACINE:-/mnt/us}/plan-journal.txt" 2>/dev/null
  [ "$(lu com.lab126.volumd userstoreIsAvailable)" = 0 ] || cp "$RAPPORT" "${CH_RACINE:-/mnt/us}/plan-navigateur.txt" 2>/dev/null
}
liseuse() {   # rend la veille normale, remet le Wi-Fi comme avant, revient a la bibliotheque si la page est devant
  met com.lab126.powerd preventScreenSaver 0
  [ "$WIFI_AVANT" = 0 ] && met com.lab126.cmd wirelessEnable 0
  WIFI_AVANT=
  [ -n "$FEN" ] && "$FEN" rendre "$D/place" >> "$RAPPORT" 2>&1
  if [ "$(lu com.lab126.appmgrd activeApp)" = com.lab126.browser ]; then met com.lab126.appmgrd start "app://com.lab126.KPPMainApp?view=KPP_LIBRARY"; fi
  sleep "$PAS"
  met com.lab126.appmgrd stop "app://com.lab126.browser"      # la prochaine page repart a neuf
  MODE=liseuse
  note "liseuse"
  copier
}
fin() { [ "$MODE" = maison ] && liseuse; note "arret"; exit 0; }
trap fin TERM INT

MODE=liseuse; PC=0; FEN=; WIFI_AVANT=; tours=0; accueil=0
rm -f "$D/place"; note "demarrage"; copier
case "$URL" in http://*|https://*) ;; *) note "adresse.txt absent ou vide : rien a ouvrir"; copier; exit 1;; esac
date > "$RAPPORT"; preparer; copier
while :; do
  if [ "$MODE" = liseuse ]; then
    if ! prise; then PC=0
    elif [ "$PC" = 1 ]; then :      # cable du PC, meme apres l'ejection : attendre qu'il soit debranche
    elif [ "$(lu com.lab126.volumd userstoreIsAvailable)" = 0 ]; then PC=1; note "branche au PC"
    else
      sleep $((PAS * 3))      # laisse au mode USB du PC le temps de s'annoncer
      # branche au PC en mode USB : le stockage est prete au PC, ne pas deranger
      if prise && [ "$(lu com.lab126.volumd userstoreIsAvailable)" != 0 ]; then
        MODE=maison; tours=0; accueil=0
        [ "$(lu com.lab126.powerd state)" = active ] || { met com.lab126.powerd wakeUp 1; sleep "$PAS"; }
        met com.lab126.powerd preventScreenSaver 1
        WIFI_AVANT=$(lu com.lab126.cmd wirelessEnable)
        [ "$WIFI_AVANT" = 0 ] && met com.lab126.cmd wirelessEnable 1
        n=0
        while [ $n -lt 20 ] && [ "$(lu com.lab126.wifid cmState)" != CONNECTED ] && prise; do n=$((n + 1)); sleep "$PAS"; done
        note "branche"; copier
        prise && ouvrir
        note "maison (wifi avant=$WIFI_AVANT, attente=$n, etat=$(lu com.lab126.powerd state))"; copier
      fi
    fi
  else
    if ! prise; then
      sleep "$PAS"
      prise || liseuse        # deux lectures : un faux contact ne compte pas
    else
      tours=$((tours + 1))
      [ $tours -le 10 ] && agrandir
      [ $tours -eq 5 ] && constater
      if [ $((tours % 10)) -eq 0 ]; then
        [ "$(lu com.lab126.appmgrd activeApp)" = com.lab126.browser ] && agrandir
        if [ "$(lu com.lab126.powerd preventScreenSaver)" != 1 ]; then
          met com.lab126.powerd preventScreenSaver 1; note "veille empechee de nouveau"
        fi
        # revenu a l'accueil depuis 10 minutes (navigateur ferme ou plante) : rouvrir ; un livre ouvert n'est pas derange
        if [ "$(lu com.lab126.appmgrd activeApp)" = com.lab126.KPPMainApp ] && [ "$(lu com.lab126.powerd state)" = active ]; then
          accueil=$((accueil + 1))
          if [ $accueil -ge 20 ]; then accueil=0; ouvrir; note "page rouverte"; fi
        else accueil=0; fi
      fi
    fi
  fi
  sleep "$PAS"
done
FIN

cd /
setsid sh "$D/veilleur.sh" < /dev/null > /dev/null 2>&1 &
exit 0
