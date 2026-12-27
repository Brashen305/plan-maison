/* fenetre : petit client X11 autonome pour le Kindle (aucune bibliotheque).
   fenetre liste            toutes les fenetres (position, taille, nom), de la plus basse a la plus haute
   fenetre plein <mot> [memoire]
                            la fenetre dont le nom ou la classe contient <mot> prend tout l'ecran, devant les barres
                            code 0 : deja bon ou fait ; 1 : fenetre absente ; 2 : pas de serveur X
   fenetre rendre <memoire> remet les fenetres agrandies comme avant, derriere les autres
   fenetre photo <fichier>  copie de l'ecran (entete texte, puis pixels bruts)
   Rien d'autre n'est touche : la fenetre retrouve sa place en se fermant.
   Processeur du KT4 : Cortex-A9, sans division materielle (un binaire cortex_a7 y est refuse) ; verifier avec qemu-arm -cpu cortex-a9.
   Compiler : python3 -m ziglang cc -target arm-linux-musleabi -mcpu=cortex_a9 -Os -static -s fenetre.c -o fenetre */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#include <unistd.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/time.h>

typedef uint32_t W;
static int fd; static W racine; static int LE, HE, prof; static uint16_t seq;
static unsigned char rep[32], *plus; static uint32_t nplus;

static int lire(void *p, size_t n) { char *c = p; while (n) { ssize_t r = read(fd, c, n); if (r <= 0) return -1; c += r; n -= r; } return 0; }
static void ecrire(const void *p, size_t n) { const char *c = p; while (n) { ssize_t r = write(fd, c, n); if (r <= 0) exit(2); c += r; n -= r; } }
static uint16_t u16(const unsigned char *p) { uint16_t v; memcpy(&v, p, 2); return v; }
static uint32_t u32(const unsigned char *p) { uint32_t v; memcpy(&v, p, 4); return v; }

static int relier(void) {
  struct sockaddr_un a; int i; struct timeval t = {5, 0};
  static const char *ch = "/tmp/.X11-unix/X0"; const char *d = getenv("DISPLAY"); char nom[64];
  snprintf(nom, sizeof nom, "%s", ch); if (d && d[0] == ':') snprintf(nom, sizeof nom, "/tmp/.X11-unix/X%d", atoi(d + 1));
  for (i = 0; i < 2; i++) {                       /* socket ordinaire, puis abstrait */
    memset(&a, 0, sizeof a); a.sun_family = AF_UNIX; strcpy(a.sun_path + i, nom);
    fd = socket(AF_UNIX, SOCK_STREAM, 0);
    if (!connect(fd, (void *)&a, i ? offsetof(struct sockaddr_un, sun_path) + 1 + strlen(nom) : sizeof a)) break;
    close(fd); fd = -1;
  }
  if (fd < 0) { fprintf(stderr, "serveur X introuvable\n"); return -1; }
  setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &t, sizeof t);
  uint16_t s[6] = {0, 11, 0, 0, 0, 0}; *(char *)s = 'l'; ecrire(s, 12);
  unsigned char h[8]; if (lire(h, 8)) return -1;
  uint32_t n = u16(h + 6) * 4; unsigned char *b = malloc(n + 1); if (lire(b, n)) return -1;
  if (h[0] != 1) { b[n] = 0; fprintf(stderr, "refus du serveur X : %.*s\n", h[1], b); return -1; }
  uint32_t v = u16(b + 16), nf = b[21]; unsigned char *e = b + 32 + ((v + 3) & ~3u) + nf * 8;
  racine = u32(e); LE = u16(e + 20); HE = u16(e + 22); prof = e[38]; free(b); return 0;
}
/* envoie une requete ; attend=1 : lit la reponse (0 = ok, -1 = erreur X) */
static int demander(const void *q, size_t n, int attend) {
  ecrire(q, n); seq++; if (!attend) return 0;
  for (;;) {
    if (lire(rep, 32)) { fprintf(stderr, "serveur X muet\n"); exit(2); }
    if (rep[0] == 1) {
      nplus = u32(rep + 4) * 4; free(plus); plus = malloc(nplus + 1); if (lire(plus, nplus)) exit(2); plus[nplus] = 0;
      if (u16(rep + 2) == seq) return 0;
    } else if (rep[0] == 0) {
      if (u16(rep + 2) == seq) return -1;
      fprintf(stderr, "erreur X %d (requete %d)\n", rep[1], rep[10]);
    }
  }
}
static int simple(int op, W w) { uint32_t q[2] = {0, w}; ((uint8_t *)q)[0] = op; ((uint16_t *)q)[1] = 2; return demander(q, 8, 1); }
static void texte(W w, W prop, char *s, int max) {
  uint32_t q[6] = {0, w, prop, 0, 0, 64}; ((uint8_t *)q)[0] = 20; ((uint16_t *)q)[1] = 6; s[0] = 0;
  if (demander(q, 24, 1) || rep[1] != 8) return;
  uint32_t n = u32(rep + 16), i; if (n > (uint32_t)max - 1) n = max - 1;
  for (i = 0; i < n; i++) s[i] = plus[i] < 32 ? ' ' : plus[i];
  s[n] = 0;
}
typedef struct { W id; int x, y, l, h, visible, entree, libre; char nom[256], classe[96]; } F;
static int voir(W w, F *f) {
  memset(f, 0, sizeof *f); f->id = w;
  if (simple(3, w)) return -1;                      /* attributs */
  f->entree = u16(rep + 12) == 2; f->visible = rep[26] == 2; f->libre = rep[27];
  if (simple(14, w)) return -1;                     /* geometrie */
  f->x = (int16_t)u16(rep + 12); f->y = (int16_t)u16(rep + 14); f->l = u16(rep + 16); f->h = u16(rep + 18);
  texte(w, 39, f->nom, sizeof f->nom); texte(w, 67, f->classe, sizeof f->classe); return 0;
}
static int enfants(W w, W **t) { if (simple(15, w)) return 0; int n = u16(rep + 16); *t = malloc(n * 4 + 4); memcpy(*t, plus, n * 4); return n; }

static void lister(W w, int niv) {
  F f; W *t; int i, n;
  if (!voir(w, &f)) printf("%*s0x%x %d,%d %dx%d%s%s%s \"%s\" [%s]\n", niv * 2, "", w, f.x, f.y, f.l, f.h, f.visible ? " visible" : "",
                           f.entree ? " entree" : "", f.libre ? " libre" : "", f.nom, f.classe);
  if (niv > 4) return;
  n = enfants(w, &t); for (i = 0; i < n; i++) lister(t[i], niv + 1); if (n) free(t);
}
/* chemin[0] = fenetre trouvee … dernier = enfant de la racine */
static int chercher(W w, const char *mot, W *chemin, int niv) {
  W *t; int i, n = enfants(w, &t), r = 0; F f;
  for (i = n - 1; i >= 0 && !r; i--) {
    if (voir(t[i], &f) || f.entree || !f.visible) continue;
    if ((strstr(f.nom, mot) || strstr(f.classe, mot)) && f.l > 100 && f.h > 100) { chemin[0] = t[i]; r = 1; }
    else if (niv < 4 && (r = chercher(t[i], mot, chemin, niv + 1))) chemin[r++] = t[i];
  }
  if (n) free(t); return r;
}
static const char *memoire;
static void retenir(W w, const F *f) {              /* place d'origine, une seule fois par fenetre */
  unsigned id; int a, b, c, d, e; FILE *s; if (!memoire) return;
  if ((s = fopen(memoire, "r"))) { while (fscanf(s, "%x %d %d %d %d %d", &id, &a, &b, &c, &d, &e) == 6) if (id == w) { fclose(s); return; } fclose(s); }
  if ((s = fopen(memoire, "a"))) { fprintf(s, "%x %d %d %d %d %d\n", w, f->x, f->y, f->l, f->h, f->libre); fclose(s); }
}
static int rendre(const char *nomf) {
  unsigned id; int x, y, l, h, libre; FILE *s = fopen(nomf, "r"); F f; if (!s) return 0;
  while (fscanf(s, "%x %d %d %d %d %d", &id, &x, &y, &l, &h, &libre) == 6) {
    if (voir(id, &f)) continue;
    uint32_t c[8] = {0, id, 0, x, y, l, h, 1}; ((uint8_t *)c)[0] = 12; ((uint16_t *)c)[1] = 8; ((uint16_t *)c)[4] = 15 | 64; demander(c, 32, 0);
    uint32_t a[4] = {0, id, 1 << 9, libre}; ((uint8_t *)a)[0] = 2; ((uint16_t *)a)[1] = 4; demander(a, 16, 0);
    printf("rendue : %d,%d %dx%d\n", x, y, l, h);
  }
  fclose(s); unlink(nomf); voir(racine, &f); return 0;
}
static void placer(W w, int devant) {
  uint32_t a[4] = {0, w, 1 << 9, 1}; ((uint8_t *)a)[0] = 2; ((uint16_t *)a)[1] = 4; demander(a, 16, 0);   /* hors gestionnaire */
  uint32_t c[8] = {0, w, 0, 0, 0, LE, HE, 0}; ((uint8_t *)c)[0] = 12; ((uint16_t *)c)[1] = devant ? 8 : 7;
  ((uint16_t *)c)[4] = 15 | (devant ? 64 : 0); demander(c, devant ? 32 : 28, 0);
}
static int plein(const char *mot) {
  W ch[8], *t; int n = chercher(racine, mot, ch, 0), i, k, bon = 1; F f;
  if (!n) { printf("fenetre absente\n"); return 1; }
  for (i = 0; i < n; i++) { voir(ch[i], &f); if (f.x || f.y || f.l != LE || f.h != HE) bon = 0; }
  k = enfants(racine, &t);
  for (i = k - 1; i >= 0 && t[i] != ch[n - 1]; i--) if (!voir(t[i], &f) && f.visible && !f.entree && f.x < LE && f.y < HE && f.x + f.l > 0 && f.y + f.h > 0) bon = 0;
  if (k) free(t);
  if (bon) { printf("deja plein ecran\n"); return 0; }
  for (i = n - 1; i >= 0; i--) { if (!voir(ch[i], &f)) retenir(ch[i], &f); placer(ch[i], i == n - 1); }
  voir(ch[0], &f); printf("agrandie : %d,%d %dx%d (ecran %dx%d, niveaux %d)\n", f.x, f.y, f.l, f.h, LE, HE, n); return 0;
}
static int photo(const char *nomf) {
  FILE *s = fopen(nomf, "wb"); int y, pas = 20; if (!s) return 1;
  for (y = 0; y < HE; y += pas) {
    int h = HE - y < pas ? HE - y : pas; uint32_t q[5] = {0, racine, (uint32_t)y << 16, (uint32_t)LE | (uint32_t)h << 16, 0xffffffffu};
    ((uint8_t *)q)[0] = 73; ((uint8_t *)q)[1] = 2; ((uint16_t *)q)[1] = 5;
    if (demander(q, 20, 1)) { fclose(s); return 1; }
    if (!y) fprintf(s, "ECRAN %d %d prof %d ligne %u\n", LE, HE, prof, nplus / h);
    fwrite(plus, 1, nplus, s);
  }
  fclose(s); return 0;
}
int main(int c, char **v) {
  if (c < 2) return 3;
  if (relier()) return 2;
  if (!strcmp(v[1], "liste")) { printf("ecran %dx%d, profondeur %d\n", LE, HE, prof); lister(racine, 0); return 0; }
  if (!strcmp(v[1], "plein") && c > 2) { memoire = c > 3 ? v[3] : 0; return plein(v[2]); }
  if (!strcmp(v[1], "rendre") && c > 2) return rendre(v[2]);
  if (!strcmp(v[1], "photo") && c > 2) return photo(v[2]);
  return 3;
}
