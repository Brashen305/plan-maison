#!/bin/sh
# Name: Plan de maison - ARRETER
# Author: Plan de maison
# Arrete le veilleur, rend la veille normale et copie son journal a la racine du Kindle.
D="${CH_DOSSIER:-/var/tmp/plan-maison}"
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
lipc-set-prop com.lab126.powerd preventScreenSaver 0 2>/dev/null
[ -f "$D/journal.txt" ] && cp "$D/journal.txt" "${CH_RACINE:-/mnt/us}/plan-journal.txt"
[ -f "$D/navigateur.txt" ] && cp "$D/navigateur.txt" "${CH_RACINE:-/mnt/us}/plan-navigateur.txt"
exit 0
