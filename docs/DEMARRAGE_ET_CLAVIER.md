# GhostDesk — Prise en main et développement du clavier sur bureau

La branche de départ est `feature/camera-preview`. La souris et le clavier par groupes fonctionnent dans une fenêtre de démonstration. Deux expériences complémentaires permettent déjà de projeter un AZERTY dans la vidéo et d’étudier les frappes. **Le survol d’une touche ne prouve pas que le doigt a touché la table.** L’objectif du prochain développement est de combiner ces deux expériences.

## 1. Installer et vérifier le projet

Sous Windows, installer Git et [uv](https://docs.astral.sh/uv/getting-started/installation/). Ouvrir PowerShell dans le dossier qui accueillera le projet.

```powershell
git clone --branch feature/camera-preview https://github.com/Omar-Tarrouzi/ghost-desk-projet-de-vision-artificielle.git
cd ghost-desk-projet-de-vision-artificielle
uv python install 3.11
uv sync --locked --python 3.11
$env:PYTHONPATH = Join-Path $PWD.Path 'src'
uv run --locked --python 3.11 python -m unittest discover -s tests -q
uv run --locked --python 3.11 python -m ghostdesk list-cameras
```

Pour un dépôt déjà cloné, sauvegarder le travail en cours puis utiliser `git fetch origin`, `git switch feature/camera-preview` et `git pull --ff-only` à la place du clonage. Redéfinir PYTHONPATH depuis la racine à chaque nouvelle session pour les commandes du module ghostdesk.

Remplacer 0 par l’identifiant de la webcam physique affiché sur ce PC. Si deux entrées portent le même nom, tester l’autre en cas d’image noire. Fermer les autres aperçus. Les démonstrateurs ont leur propre environnement uv pour isoler les dépendances OpenCV.

```powershell
$cam = 0
uv run --locked --python 3.11 python -m ghostdesk check-camera --camera $cam
cd demos\gesture-mouse
uv sync --locked --python 3.11
uv run --locked --python 3.11 python -m unittest discover -q
uv run --locked --python 3.11 python mouse_demo.py --replay
```

Le replay fonctionne sans webcam ni fichiers de modèles. Vérifier le clic, le dépôt, le défilement puis la sélection de quatre fichiers. Échap ferme la fenêtre.

## 2. Essayer la webcam

Toujours dans `demos\gesture-mouse`, télécharger une fois les modèles officiels. Le second est nécessaire uniquement pour le regard. Les modèles, les profils et les résultats locaux sont exclus de Git.

```powershell
Invoke-WebRequest 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile hand_landmarker.task
Invoke-WebRequest 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task' -OutFile face_landmarker.task
uv run --locked --python 3.11 python tap_pilot.py --smoke-test
uv run --locked --python 3.11 python mouse_demo.py --camera $cam
```

| Essai | Action et vérification |
|---|---|
| Souris | Ouvrir la main, viser avec l’index et pincer pouce–index. Les touches 1 à 4 changent d’exercice. Pour défiler, maintenir le V pendant 300 ms puis descendre la main. |
| Apprentissage | A lance quatre prises d’entraînement et quatre de test. Appuyer brièvement sur Espace à chaque pose. M active le SVM. S sauvegarde les mesures localement. Le score évalue des postures, pas les contacts sur la table. |
| Prévision | P affiche la position prévue dans 120 ms. Comparer un mouvement régulier et un arrêt brusque. |
| Clavier flottant | K pour viser à l’index, G pour calibrer le regard. Sélectionner QSDFG puis S par pince ou Espace. 1 à 3 complètent le mot. Échap revient à la souris. |

Voir le [guide détaillé des variantes](../demos/gesture-mouse/README.md) et la [fiche du cours](../GhostDesk_Sujet_1.md). Pour améliorer le clavier flottant, travailler dans `group_keyboard.py` et `pinch_typing.py`. Mesurer les erreurs de sélection et le temps de saisie sur les mêmes mots avant et après chaque modification. Pour le regard, conserver les neuf cibles de test hors calibrage.

## 3. Reproduire les deux expériences sur bureau

Fixer la caméra avec une vue oblique de la table et des doigts. Marquer les quatre coins et un point de frappe. Conserver la même position de caméra pendant la session. Lancer chaque programme séparément et quitter avec Échap avant de passer au suivant.

```powershell
uv run --locked --python 3.11 python overlay_preview.py --camera $cam
```

Cliquer en haut à gauche, en haut à droite, en bas à droite puis en bas à gauche. **R** recommence l’alignement. Dans [overlay_preview.py](../demos/gesture-mouse/overlay_preview.py), la matrice d’homographie place les touches dans l’image. Son inverse permet à `Keyboard.hovered` de déterminer les touches sous les doigts. Vérifier le centre et les coins. Le clavier est dessiné dans la vidéo, sans projection lumineuse sur la table.

```powershell
uv run --locked --python 3.11 python tap_pilot.py --camera $cam
```

Dans [tap_pilot.py](../demos/gesture-mouse/tap_pilot.py), démarrer avec Espace. Sur **TAP**, toucher le repère puis relever l’index. Sur **HOVER**, approcher le doigt sans contact puis le relever. Les 8 premiers essais servent au réglage et les 16 suivants à l’évaluation. Examiner la console et le CSV dans `results/`. Un essai interrompu peut produire un CSV partiel. Compter séparément les pertes de suivi et les faux déclenchements.

## 4. Implémenter la frappe physique par étapes

Créer une branche personnelle à partir de la version récupérée. Exemple pour une nouvelle branche depuis la racine du dépôt.

```powershell
git switch -c feature/desk-keyboard
```

1. **Localiser une touche.** Réutiliser la géométrie de l’overlay dans un nouveau démonstrateur `desk_keyboard.py`. Commencer avec une seule main et le point 8 de l’index. Conserver le même repère image pour les clics de calibration et le suivi. Passer les coordonnées en pixels à la projection inverse. Afficher la touche visée sans écrire de texte. Tester une table en perspective, les intervalles et les points hors clavier.
2. **Détecter un contact.** Utiliser `motion_score` comme référence. Constituer une courte fenêtre temporelle par doigt avec horodatage, position du bout du doigt, taille apparente de la main et trajectoire. Comparer amplitude, vitesse de descente et remontée, flexion et profondeur relative. La coordonnée z de MediaPipe ne mesure pas la distance à la table. Pour entraîner un SVM frappe/survol, enrichir la collecte avec les séries temporelles et un identifiant de session. Les CSV actuels ne conservent pas toutes ces caractéristiques. Réserver des sessions entières au test.
3. **Émettre une seule lettre.** Concevoir les états survol → descente → contact confirmé → attente du relèvement. Mémoriser la touche au moment du contact. Un maintien ne doit jamais répéter le caractère. En cas de perte du doigt, de changement de mode ou de recalibrage, annuler la frappe en cours. Afficher le texte dans la fenêtre uniquement.
4. **Intégrer au projet.** Créer un détecteur dans `src/ghostdesk/keyboard/` conforme à [Detector](../src/ghostdesk/core/interfaces.py). Convertir les points en [HandObservation](../src/ghostdesk/core/events.py) avec dimensions et temps en secondes. Appeler `process(hands)` par image et `reset()` après interruption. Exemple de sortie proposé, à valider ensemble pour le contenu du payload.

```python
InteractionEvent(kind=EventType.KEY_PRESS, timestamp_s=hand.timestamp_s,
                 payload={"key": "A", "finger": 8})
```

5. **Valider avant le multifinger.** Automatiser les cas survol seul → zéro caractère, contact maintenu → un caractère, deux frappes séparées → deux caractères, perte de suivi → aucune frappe fantôme. Tester ensuite plusieurs positions et vitesses. Rapporter les frappes manquées, les faux positifs sur survol, les mauvaises touches et les pertes de suivi. Ajouter les autres doigts seulement après avoir validé l’index.

Pour proposer les changements, relancer les deux suites de tests, vérifier `git status --short`, ajouter uniquement le code, les tests et les documents concernés, puis publier la branche avec `git push -u origin feature/desk-keyboard` après le commit. Ouvrir une pull request vers `feature/camera-preview` avec les conditions d’essai, les résultats et les limites observées.
