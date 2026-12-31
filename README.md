# security-review.net

Site vitrine de [Security Review](https://github.com/sec-review/security-review), en anglais (`/`)
et en français (`/fr/`). Pages statiques, sans dépendance, sans cookie ni ressource externe.

```bash
python3 serve.py                            # aperçu sur http://127.0.0.1:8100/fr/, reconstruit à chaque changement
python3 build.py                            # construit dist/
python3 -m unittest discover -s tests -t .  # tests
```

Dans VS Code : **Exécuter et déboguer** → **Website: preview (port 8100)**.

| Pour changer | Modifiez |
|---|---|
| Un texte ou une page | `src/pages/*.html` : `[[English||Français]]`, les deux langues côte à côte |
| L'en-tête, le menu, le pied de page | `src/layout.html` |
| La version affichée et les nouveautés | `src/site.json` : écrivez les nouveautés avec `"version": "next"`, le reste est automatique (voir Publication) |
| Une intégration | `src/integrations.json` (`url` et `link` : lien d'installation facultatif) |
| Les liens vers les extensions VS Code et IntelliJ | `src/site.json` |
| Le style, les couleurs | `src/static/style.css` (identité Cobalt) |
| Le fichier `security.txt` (signalement d'une faille) | `security_txt` dans `build.py` ; valable un an, renouvelé à chaque publication |

Le site répond lui-même aux questions du visiteur : ne renvoyez vers la documentation que depuis le
pied de page et le guide de déploiement.

Le rapport PDF d'exemple (`src/static/files/`) et ses pages (`img/report-*.webp`) sont créés par le
code de l'application, avec des données fictives : refaites-les quand le rapport change.

L'adresse de contact n'est écrite en clair nulle part, dépôt compris : `src/static/script.js` la
décode au clic sur la page Contact. Le build échoue si une page contient une adresse ou un `mailto:`.

Les chiffres (règles, checklists, OWASP Benchmark) viennent de la documentation et de
`default_rules.toml` du dépôt principal : mettez-les à jour ensemble.

## Publication

`.github/workflows/site.yml` publie sur GitHub Pages à chaque push sur la branche par défaut.
À faire une fois : **Settings → Pages → Source : GitHub Actions**, domaine personnalisé
`security-review.net`, et les enregistrements DNS du domaine vers GitHub Pages.

`.github/workflows/announce.yml` annonce une version : l'application le lance quand elle est sur PyPI
et Docker. Il écrit la version dans `src/site.json` (`announce.py`), donne son numéro aux nouveautés
`next`, garde les deux plus récentes, commite sur `dev` et ouvre la pull request vers `main`, ou
commente celle qui est ouverte. Sa fusion publie le site. En cas d'échec, lancez-le depuis l'onglet
**Actions** avec le numéro de version.

À faire une fois :

1. Dépôt du site, **Settings → Actions → General** : cocher **Allow GitHub Actions to create and
   approve pull requests**.
2. Créer un jeton GitHub *fine-grained*, limité à ce dépôt, avec la seule permission **Actions :
   Read and write**.
3. Dépôt de l'application, **Settings → Secrets and variables → Actions** : l'enregistrer dans le
   secret `WEBSITE_TOKEN`, et le renouveler avant son expiration.

La structure s'inspire de home-assistant.io ; aucun contenu n'en est repris (licence CC BY-NC-SA).
Polices sous licence SIL OFL (`src/static/fonts/`). L'image du bouclier est
un rendu 3D fait pour ce site : `python3 art/scene.py` puis `art/post.py` (voir en tête de fichier).
