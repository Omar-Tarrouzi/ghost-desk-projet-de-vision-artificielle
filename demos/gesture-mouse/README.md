# Démonstration de souris gestuelle

Le [guide de passation](../../docs/PASSATION.md) explique les raccourcis selon le mode, les mesures et les limites. Dans cette fenêtre, **D** ouvre le clavier sur bureau. Les commandes suivantes ouvrent directement les variantes du clavier, à exécuter séparément.

```powershell
uv run --locked --python 3.11 python mouse_demo.py --desk --camera 0
uv run --locked --python 3.11 python mouse_demo.py --desk-two --camera 0
uv run --locked --python 3.11 python mouse_demo.py --desk-test
```

Le mode Windows facultatif est séparé de ces exercices. Voir les [consignes de contrôle réel](../../docs/PASSATION.md#souris-windows).

Ouvrez PowerShell dans ce dossier. Avec Python 3.11 et uv, téléchargez une fois le modèle officiel de suivi des mains, puis démarrez la caméra de votre choix.

```powershell
Invoke-WebRequest 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile hand_landmarker.task
uv run --locked --python 3.11 python mouse_demo.py --camera 0
```

Pour choisir une autre webcam, utilisez le numéro indiqué par `list-cameras` dans le projet principal.

- **1 — Clics.** Visez avec l’index. Pincez puis relâchez le pouce et l’index pour un clic gauche. Faites deux pincements au même endroit pour un double-clic. Pour un clic droit, pincez pouce et majeur avec l’index écarté.
- **2 — Glisser.** Pincez la carte, déplacez la main, puis relâchez dans le cadre.
- **3 — Défiler.** Formez un V avec l’index et le majeur tendus et les autres doigts repliés. Gardez le pouce à l’écart, puis montez ou descendez la main.
- **4 — Sélection.** Pincez dans le fond vide et étirez le rectangle pour sélectionner les fichiers simulés.

Espace met les commandes en pause. R remet à zéro les exercices et les mesures de prévision. Échap ferme la fenêtre. Les gestes agissent uniquement dans la démo. Les seuils de reconnaissance restent à évaluer sur de vraies sessions.

## Apprendre et tester les gestes

La démo démarre avec les règles géométriques. La vignette montre les 21 points et les écarts du pouce à l’index et au majeur, divisés par la largeur de la paume.

1. Appuyez sur **A**. Gardez la même main, face à la caméra, et attendez la fin du chargement.
2. Prenez la pose indiquée et appuyez brièvement sur **Espace**. Tenez la pose jusqu’au changement de consigne. Si le suivi est interrompu, reprenez la prise en cours. **A** annule la session.
3. Réalisez quatre prises d’entraînement puis quatre de test, dans l’ordre affiché. Le SVM apprend sur les quatre premières. Le score sur quatre et la matrice de confusion dans le terminal portent sur les quatre dernières.
4. Le libellé sous la vignette indique la prédiction du SVM. **M** change la méthode qui commande les exercices. Le bandeau supérieur indique la méthode active. **S** enregistre ou remplace le profil dans `results/gestures.npz` (mesures numériques, aucune image). Au prochain démarrage, ce fichier sert à reconstruire le classifieur. Le contrôle démarre toujours en mode règles.
5. **P** affiche la position prévue dans 120 ms par une croix jaune. Comparez l’erreur moyenne à celle d’un curseur supposé immobile. Faites une translation régulière puis un arrêt brusque.

La [fiche pédagogique](../../GhostDesk_Sujet_1.md) explique le protocole et ses limites.

## Clavier intégré à la souris

En mode webcam, **K** ouvre le clavier à pointage manuel. **G** lance le regard avec validation manuelle. Téléchargez au préalable le modèle de visage indiqué dans la section « Test du regard » pour utiliser G.

1. En mode regard, appuyez sur Espace et suivez les points jaunes sans bouger la fenêtre. Le score sur neuf reste visible pendant la saisie. **R** recommence le calibrage.
2. Visez un groupe puis une lettre. À chaque étape, pincez le pouce et l’index, puis séparez-les. Espace valide aussi la case surlignée. Pour écrire « salut », choisissez QSDFG puis S et appuyez sur **1** si « salut » est proposé en premier.
3. **1–3** complètent le mot, **Retour arrière** annule le groupe ou supprime une lettre. **K** et **G** changent de mode sans effacer le texte. **Échap** revient à la souris. Les mesures de calibrage restent en mémoire pendant cette session.

## Simulation et tests

Si la caméra est indisponible, utilisez une séquence de points artificiels en boucle. Elle passe par les règles et les quatre exercices, sans exécuter MediaPipe ni le SVM. Espace suspend la simulation.

```powershell
uv run --locked --python 3.11 python mouse_demo.py --replay
```

Pour exécuter les tests sans caméra, utilisez la commande suivante.

```powershell
uv run --locked --python 3.11 python -m unittest discover -v
```

## Clavier AZERTY par trajectoire

Depuis ce dossier, lancez d’abord l’essai à la souris. Ce mode démarre sans caméra ni modèle.

```powershell
uv run --locked --python 3.11 python swipe_keyboard.py
```

Maintenez le bouton gauche et traversez les centres des touches d’un mot, par exemple **S → A → L → U → T**. Relâchez pour afficher trois propositions. Cliquez sur une proposition ou utilisez **1**, **2** ou **3** pour l’insérer dans la ligne de texte. Un clic sur une seule touche saisit une lettre. Retour arrière efface un caractère et Échap ferme le clavier.

Pour reproduire le même essai avec la webcam, téléchargez d’abord le modèle si nécessaire avec la commande en haut de cette page. Sélectionnez l’identifiant indiqué par `list-cameras`.

```powershell
uv run --locked --python 3.11 python swipe_keyboard.py --camera 0
```

Pointez avec l’index et appuyez sur **Espace** pour commencer la trace. Déplacez la main ouverte, puis appuyez de nouveau sur Espace pour terminer. Vous pouvez aussi pincer pouce et index sur la première touche, déplacer la main en gardant le pincement, puis relâcher sur la dernière touche. Une perte de suivi annule la trace. Pour comparer les modes, essayez **salut**, **bonjour**, **merci** et **café**. Tracez les lettres non accentuées pour les mots accentués.

Tracez un mot à la fois. Pour **je suis**, tracez **J → E**, validez, puis tracez **S → U → I → S**. **Entrée** accepte le premier candidat. **Autodidacte** figure aussi dans le lexique.

Le lexique de départ est dans `words_fr.txt`. Le décodeur compare la forme de la trace et ses extrémités aux trajectoires du lexique, avec un peu de souplesse autour des virages. Le bandeau propose jusqu’à trois mots suffisamment proches. Si aucune proposition ne correspond, retracez le mot ou saisissez-le lettre par lettre.

## Saisie directe à deux mains

```powershell
uv run --locked --python 3.11 python swipe_keyboard.py --camera 0 --two-hands
```

Dans l’image miroir, gardez la main qui pointe à droite et la main qui valide à gauche. Utilisez `--point-left` pour inverser les rôles. Visez avec l’index. Quand la touche est surlignée, rapprochez brièvement le pouce, l’index et le majeur de l’autre main, puis rouvrez-la. La fermeture inscrit un caractère et le maintien ne le répète pas. Évitez de croiser les mains. Le prototype permet notamment de saisir **j’espère dragon**, avec des boutons pour l’apostrophe, é, è, l’espace et l’effacement.

En cas de perte de suivi, présentez de nouveau les deux mains et rouvrez la main de validation. Mesurez la vitesse et les erreurs en essayant d’abord quelques lettres, puis des mots entiers.

## Saisie directe à une main

```powershell
uv run --locked --python 3.11 python swipe_keyboard.py --camera 0 --pinch-keys
```

Visez avec l’index et pincez avec le pouce pour valider la touche surlignée. Le curseur reste dans le rectangle du clavier. Il se fige dès que les deux doigts se rapprochent, puis suit de nouveau l’index quand ils se séparent. Un pincement maintenu saisit un seul caractère. Vous pouvez saisir des lettres, une apostrophe, é, è, une espace, ou effacer un caractère.

## Test du regard

```powershell
Invoke-WebRequest 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task' -OutFile face_landmarker.task
uv run --locked --python 3.11 python gaze_pilot.py --camera 0
```

Avec le visage bien éclairé et la tête stable, cliquez dans la fenêtre ou appuyez sur Espace, puis suivez les points jaunes avec les yeux. Ne déplacez pas la fenêtre pendant le test. Les 17 premiers points calibrent le regard, en couvrant les bords et les coins. Trois points de recentrage permettent ensuite de corriger un décalage commun. Les neuf points d’évaluation restent indépendants. Les scores Brut et Corrigé comparent les mêmes mesures avant et après recentrage. La grille finale utilise la correction. Le programme affiche le nombre de bonnes cases, les numéros manqués et l’erreur de pointage en pixels de la fenêtre (médiane et 90ᵉ percentile). Dans la grille finale, regardez le chiffre au centre d’une case et appuyez sur Espace pour la choisir. R recommence et Échap quitte.

L’estimation est ajustée à la position du visage pendant le calibrage. Répétez la mesure si vous changez de posture ou de caméra. Le score porte sur des cases larges et ne suffit pas pour conclure sur la saisie de lettres AZERTY.
