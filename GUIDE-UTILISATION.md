# NAHNAH Outil PDF : guide d'utilisation

Un outil qui tourne **sur ton ordinateur** (tes PDF ne sont envoyés nulle part). Il lit tes PDF (devis, factures, relevés de mesures, plans), **recalcule** les totaux, les taxes, les quantités et les mesures avec du code exact (pas avec une IA), te dit si les chiffres sont cohérents, puis **copie** chaque fichier dans le bon dossier. Tu relis toujours avant d'enregistrer.

**Ce qu'il ne fait jamais** : supprimer, déplacer ou écraser un fichier, envoyer quoi que ce soit sur Internet, ou ranger sans ta validation. Tes fichiers d'origine restent intacts.

## 1. Installation (Windows, 5 minutes)
1. Installe **Python 3.11 ou plus** sur https://www.python.org/downloads/ (coche « Add Python to PATH »).
2. Décompresse le zip dans un dossier, par exemple `C:\NAHNAH-Outil-PDF`.
3. Double-clique sur **`installer.bat`**. Il crée un environnement isolé et installe les bibliothèques (connexion Internet nécessaire une seule fois).
4. *Facultatif, pour les PDF scannés (images)* : installe **Tesseract OCR** (page officielle : https://github.com/tesseract-ocr/tesseract, version Windows dans la rubrique « Installation ») avec la langue française, et ajoute-le au PATH. Sans Tesseract, l'outil te prévient pour chaque PDF scanné et lit tous les autres PDF normalement.

## 2. Première utilisation
1. Glisse un PDF, ou un dossier de PDF, sur **`analyser.bat`**. Essaie d'abord avec le dossier `exemples-pdf` fourni (5 PDF, dont une facture avec une erreur volontaire).
2. Le **rapport de relecture** s'ouvre dans ton navigateur (`sorties\rapport.html`). Pour chaque document : le type reconnu, les champs lus (numéro, date, client, montants), les lignes du tableau, les contrôles (✔ cohérent / ✖ à vérifier) et le dossier de rangement proposé.
3. Si une valeur te semble fausse, corrige-la dans `sorties\rapport.json` (champs `client`, `date`, `type_id`…) : le dossier de rangement est recalculé à partir de ce fichier.
4. Double-clique sur **`ranger.bat`** : pour chaque fichier, l'outil te propose la copie (`o` = oui, `n` = non, `q` = quitter). Les fichiers sont **copiés** dans `Classement\<type>\<année>\<client>\`, et la liste est ajoutée à `Classement\registre.csv` (ouvrable dans Excel).

En ligne de commande : `.venv\Scripts\python.exe -m nahnah_pdf ranger sorties\rapport.json --oui-coherents` copie sans demander uniquement les documents « cohérents » ; les autres sont toujours demandés.

## 3. Ce que l'outil vérifie
- chaque ligne : **quantité × prix unitaire = total de la ligne** ;
- la **somme des lignes = total HT** ;
- la **TVA = total HT × un taux accepté** (20 %, 10 %, 5,5 %, 2,1 %, 0 % par défaut) ;
- **TTC = HT + TVA** ;
- vos propres règles : surfaces (longueur × largeur), sommes de quantités, etc.

Les arrondis se font au centime, à la manière commerciale (8,195 devient 8,20). Un écart d'1 centime est accepté (réglable). Le statut « à vérifier » apparaît dès qu'un contrôle échoue, qu'un champ obligatoire manque ou qu'un PDF est lu par OCR.

## 4. Adapter l'outil à tes documents : `config.toml`
Tout se règle dans `config.toml` (créé à l'installation depuis `config-exemple.toml`, lisible avec le Bloc-notes). Pour chaque type de document (`[[types]]`) :
- `mots_cles` / `mots_exclus` : comment reconnaître le document ;
- `[types.champs]` : un **motif** par champ à lire. Exemple : `client = 'Client\s*:\s*(.+)'` lit ce qui suit « Client : ». Ce qui est entre parenthèses est la valeur lue ;
- `[types.en_tetes]` : les mots qui repèrent chaque colonne du tableau (ex. `total = ["total", "montant"]`) ; tu peux ajouter tes propres colonnes (ex. `longueur`, `surface`) ;
- `taux_tva`, `obligatoires`, `controles` : règles de vérification ;
- `[[types.produits]]` : « A × B doit donner C » ligne par ligne (surface, volume…) ;
- `[[types.sommes]]` : « la somme de la colonne X doit donner le champ Y » ;
- `rangement` : modèle de dossier, avec `{type}`, `{annee}`, `{mois}`, `{client}`, `{numero}`.

Le fichier `config-exemple.toml` contient un **devis**, une **facture** et un **relevé de mesures** à copier et adapter. Pour un nouveau modèle de document : copie un bloc `[[types]]`, change l'`id` et les motifs, relance `analyser.bat`, regarde le rapport.

## 5. Limites à connaître
- Un PDF scanné est lu par OCR : l'OCR peut se tromper sur un chiffre, d'où le statut « à vérifier » et la relecture obligatoire.
- Les motifs de lecture dépendent de la mise en page de tes documents : un nouveau modèle de facture demande parfois d'ajuster `config.toml`.
- Un seul taux de TVA par document est vérifié. Un document à plusieurs taux sera signalé « à vérifier ».
- L'outil aide à contrôler et ranger ; il ne remplace ni ton comptable ni ta propre relecture. Aucun résultat financier n'est garanti.

## 6. En cas de souci
- *« Python n'est pas installé »* : refais l'étape 1.
- *Aucune ligne lue* : ouvre le PDF, regarde les mots de l'en-tête du tableau et ajoute-les dans `en_tetes`.
- *Type non reconnu* : ajoute un mot présent dans le document à `mots_cles`.
- *Accents mal affichés dans la console* : ouvre plutôt le rapport HTML.

Licence : MIT (voir `LICENSE`). Sources et licences des briques utilisées : `CREDITS.md`.
