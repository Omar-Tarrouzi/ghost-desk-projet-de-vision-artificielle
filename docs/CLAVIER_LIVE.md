# GhostDesk — Écrire sur une table et corriger une erreur de touche

Pour le lancement direct à deux index, le calibrage personnalisé et le bilan automatique, consulter le [guide de passation](PASSATION.md).

**Objectif de la vidéo.** Montrer comment une position dans l’image devient une lettre, puis comment la disposition AZERTY aide à retrouver le mot voulu. Le clavier apparaît dans le retour vidéo du PC. Aucun projecteur physique ni service d’IA distant n’est requis.

![Simulation du clavier avec la saisie salit et la proposition salut](clavier-simulation.png)

*Capture du mode sans caméra. Les lettres I et U sont voisines. La correction reste visible et attend une décision de l’utilisateur.*

## Reprendre la version publiée

Sur un clone existant, enregistrer les modifications en cours avant de changer de branche. Depuis la racine du dépôt, sous PowerShell, utiliser les commandes suivantes.

```powershell
git fetch origin
git switch feature/camera-preview
git pull --ff-only
cd demos\gesture-mouse
uv sync --locked --python 3.11
uv run --locked --python 3.11 python -m unittest discover -q
uv run --locked --python 3.11 python mouse_demo.py --desk-test
```

Pour un nouveau clone, la détection de caméra et les fichiers MediaPipe, suivre [l’installation complète](DEMARRAGE_ET_CLAVIER.md). Les modèles ne sont pas versionnés. Le mode sans caméra se lance aussi avec l’option 3 de `Presentation.cmd`. Cliquer S, A, L, I, T puis **1**. Vérifier que « salut » remplace le dernier mot et qu’une espace est ajoutée. Échap ferme cette simulation.

## Préparer la prise réelle

1. Fixer le téléphone ou la webcam au-dessus de la table, légèrement en biais. Garder les doigts et les bases de l’index et de l’auriculaire visibles. Placer quatre petits repères sur un rectangle large, proche du rapport 11/4. Éviter le contre-jour. Vérifier que la descente du doigt augmente sa coordonnée verticale dans l’image. Une vue parfaitement verticale peut masquer ce mouvement.
2. Depuis `demos/gesture-mouse`, lancer `uv run --locked --python 3.11 python mouse_demo.py --camera 0`. Adapter 0 à l’identifiant réel. Sur le PC d’Omar, 1401 désignait la webcam intégrée. Pour l’essai sur table, vérifier que l’image montre bien le bureau.
3. Appuyer sur **D**. Cliquer les coins dans l’ordre haut gauche → haut droit → bas droit → bas gauche. Refaire les quatre clics avec **R** si la caméra bouge. La vidéo du bureau conserve son orientation d’origine.
4. Montrer une seule main. Le point jaune matérialise l’index. La touche visée change de couleur. Commencer par tester A, P, W, N et SPACE sans inscrire de caractère.

| Commande dans D | Effet attendu |
|---|---|
| Espace physique | Dans le mode initial, valide la touche visée. Pour insérer une espace, viser la barre SPACE et valider. |
| T | Bascule entre validation manuelle et détection expérimentale. En mode expérimental, garder la paume stable, descendre l’index puis le relever sur la même touche. Observer l’amplitude affichée. |
| A | Calibrer et tester la frappe en 12 prises. À la fin, S enregistre les mesures, Entrée applique les paramètres et A annule. |
| P | Verrouiller la lettre visée puis confirmer avec la pince pouce–index. Rouvrir avant chaque nouvelle lettre. |
| U | Annuler la dernière modification, y compris une correction de mot. |
| 1, 2, 3 | Accepte une des propositions pour le mot en cours. Corriger avant de saisir une espace. |
| Retour arrière | Supprime le dernier caractère. |
| C | Remplace le contenu du presse-papiers Windows par le texte complet. Ouvrir le Bloc-notes et utiliser Ctrl+V. Aucun clic système ni envoi automatique de touches. |
| Échap | Revient à la souris. K, G et D partagent le texte pendant la session. Un retour dans D demande de recalibrer la table. |

## Ce que la prof peut observer

| Notion | Implémentation et preuve à l’écran |
|---|---|
| Image et géométrie, TP1 et TP3 | Redimensionnement proportionnel et conversion BGR → RGB. Dans [overlay_preview.py](../demos/gesture-mouse/overlay_preview.py), quatre correspondances déterminent l’homographie. Son inverse ramène le doigt dans le repère des touches. Montrer un clavier en perspective. |
| Extraction de primitives, lien avec TD4 | Le modèle donne 21 points. Dans [observe](../demos/gesture-mouse/desk_keyboard.py), le point 8 localise l’index. Les points 5 et 17 donnent une référence de position et d’échelle. Montrer la touche surlignée avant validation. |
| Filtrage et seuillage, adaptation des TP2 et TP4 | Le signal est la hauteur image de l’index relativement au milieu des points 5 et 17, divisée par leur distance en pixels. Médiane sur trois images. Par défaut, descente de 0,12 largeur de paume puis remontée de 0,08 en 550 ms à partir du début du geste. Attente de 180 ms après émission. Le calibrage adapte les seuils et le sens. La perte de suivi, une sortie de la grille ou un intervalle supérieur à 250 ms réinitialise la mesure. |
| Apprentissage, TP5 | Revenir à la souris. **A** collecte quatre poses puis quatre nouvelles prises. **M** active le SVM. Montrer le score et la matrice de confusion en console. Ce SVM reconnaît les postures de la souris. Le clavier D utilise encore des seuils. |
| Prédiction temporelle | **P** dans la souris affiche une extrapolation à 120 ms et sa comparaison avec une position fixe. Filmer un déplacement régulier puis un arrêt. |
| Décision lexicale, extension | [suggest](../demos/gesture-mouse/desk_keyboard.py) utilise un petit lexique local. Le coût d’une substitution voisine vaut 0,55 pour deux centres espacés de 1,35 touche au maximum. Une autre substitution, insertion ou suppression coûte 1. Les préfixes sont aussi complétés. Trois candidats au maximum, sans analyse du contexte de phrase. |

## Plan de tournage proposé pour Reda

| Durée | Plan | Commentaire à faire |
|---|---|---|
| 0–20 s | Filmer le montage puis les quatre clics de calibration dans D. | Expliquer la correspondance entre le rectangle réel et le clavier. |
| 20–40 s | Filmer l’index au-dessus de deux lettres. Valider avec Espace, touche physique visible. | Distinguer localisation et confirmation. |
| 40–65 s | Afficher le mode T. Faire deux essais de survol puis deux descentes avec relèvement, sans couper le plan. | Lire les amplitudes et compter les faux déclenchements. Si le test échoue, montrer le retour en mode manuel. |
| 65–90 s | Saisir « salit », accepter « salut », copier avec C et coller dans le Bloc-notes. | Expliquer le coût réduit de la confusion I/U. Indiquer si la séquence utilise Espace ou la simulation. |
| 90–125 s | Replacer la caméra face à la main. Montrer un geste SVM puis P. | Séparer classification de posture et prédiction de trajectoire. |
| 125–145 s | K pour les groupes, puis un extrait du calibrage G et son score réel. | Garder le visage face à la caméra. Présenter le regard comme expérimental. |

Si le temps manque, conserver les quatre premiers plans. Pour une annexe, filmer `swipe_keyboard.py` à la souris puis avec `--camera 0`, et comparer `--pinch-keys` et `--two-hands`. Le [guide des variantes](../demos/gesture-mouse/README.md) précise les gestes. Ne pas présenter un replay comme une capture réelle.

## Suite du développement

Créer une branche depuis la version mise à jour avec `git switch -c feature/desk-keyboard`. Conserver le mode Espace comme référence. Le premier objectif est de mesurer séparément **la bonne touche**, **le bon instant** et **le bon mot**.

1. **Caractériser le montage.** Lancer `tap_pilot.py --camera 0` pour une première comparaison frappe/survol. Ses seuils sont indépendants de D. Dans D, faire ensuite dix frappes et dix survols pour chacune des cinq touches A, P, W, N et SPACE. Noter caméra, angle, lumière, position, essai, consigne, caractère obtenu, pertes de suivi et doublons. La consigne seule reste une approximation du contact. Pour vérifier, filmer les essais de profil ou les annoter manuellement.
2. **Apprendre le contact.** Utiliser les séries horodatées exportées avec S dans le bilan de frappe. Calculer amplitude, vitesses descendante et ascendante et durée. Enrichir la collecte pour l’angle de l’index. Comparer les seuils et un SVM entraîné sur les mêmes essais. Séparer les sessions avant l’entraînement. Rapporter précision, rappel, F1, erreurs de touche et pertes de suivi. Ne pas réutiliser le profil SVM de la souris.
3. **Étendre le suivi à deux mains.** La variante `--desk-two` sépare les index par moitié d’image et rejette les situations ambiguës. Tester le croisement, les occultations et les frappes simultanées avant de remplacer cette règle par une association temporelle des mains. La frappe à dix doigts reste à démontrer.
4. **Intégrer au PC.** Faire émettre un événement [KEY_PRESS](../src/ghostdesk/core/events.py) par contact confirmé via [Detector](../src/ghostdesk/core/interfaces.py). Brancher d’abord un éditeur de test. La [souris Windows](PASSATION.md#souris-windows) dispose de sa propre commande maintenue. Ne jamais utiliser la prédiction P pour déclencher seule une action.
5. **Mesurer la correction.** Comparer une liste fixe de phrases françaises avant et après correction. Conserver la sortie brute, compter les corrections utiles et les mots initialement corrects dégradés. Tester aussi des mots absents du lexique. Un mot proposé n’est pas une preuve de frappe détectée.

Avant la pull request, exécuter les deux suites indiquées dans le guide d’installation et joindre un tableau des résultats réels. Garder les vidéos, les profils et les CSV hors du dépôt. Les [tests du clavier](../demos/gesture-mouse/test_desk_keyboard.py) utilisent des gestes synthétiques et une caméra simulée.
