# GhostDesk

[Préparer la démo, tester les modes et reprendre le développement](docs/PASSATION.md)

[Rapport académique LaTeX](docs/Rapport_GhostDesk.tex)

[Installation, tests et développement du clavier sur bureau](docs/DEMARRAGE_ET_CLAVIER.md)

**D** ouvre le clavier sur bureau dans la démo webcam. [Guide du prototype, notions du cours et tournage](docs/CLAVIER_LIVE.md). Pour essayer la correction sans caméra, exécutez `uv run --locked --python 3.11 python mouse_demo.py --desk-test` depuis `demos/gesture-mouse`.

GhostDesk transforme les mouvements d’une main filmée par une webcam en actions de souris. Dans un bureau simulé, l’utilisateur peut cliquer, déplacer une carte, faire défiler des documents et sélectionner plusieurs fichiers. Les actions restent dans la fenêtre par défaut. Un mode Windows distinct, lancé explicitement avec `--windows-mouse`, permet de piloter le pointeur réel en maintenant F8.

## Démarrage rapide sous Windows

Avec uv installé, depuis la racine du dépôt dans PowerShell, préparer les modèles et les tests puis choisir une démonstration.

```powershell
.\Preparer.ps1 -AvecRegard
.\Presentation.cmd
```

Les options **4** et **5** ouvrent le clavier de bureau avec un ou deux index. **P** confirme par pincement, **A** calibre la frappe et **T** active la détection expérimentale du mouvement. La [procédure manuelle](docs/DEMARRAGE_ET_CLAVIER.md) reste disponible si les scripts PowerShell sont désactivés.

L’option **6** ouvre le clavier Windows. Préparer le texte dans GhostDesk, activer l’application cible, puis appuyer sur **F7** pour la choisir et **F9** pour envoyer le brouillon.

## Essayer la souris gestuelle

Avec Python 3.11 et uv, depuis la racine du dépôt sous PowerShell, lancez une simulation sans caméra.

```powershell
cd demos\gesture-mouse
uv run --locked --python 3.11 python mouse_demo.py --replay
```

Pour passer à la webcam, fermez la simulation avec Échap puis exécutez ces commandes dans le même dossier. Adaptez le numéro de caméra au PC.

```powershell
Invoke-WebRequest 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile hand_landmarker.task
uv run --locked --python 3.11 python mouse_demo.py --camera 0
```

Présentez une main ouverte. **1 à 4** changent d’exercice, **A** lance l’apprentissage personnalisé, **M** bascule entre règles et SVM après entraînement, **P** affiche une prévision du curseur à 120 ms. Consultez le [guide de la démo](demos/gesture-mouse/README.md) et la [fiche du sujet 1](GhostDesk_Sujet_1.md).

**K** ouvre le clavier par groupes de lettres. **G** calibre le regard pour viser les groupes et les lettres, avec validation par pincement ou Espace. Le mode regard nécessite le [modèle de visage](demos/gesture-mouse/README.md#test-du-regard). Échap revient à la souris.

## Utilitaires de diagnostic

Installez uv et Python 3.11, puis ouvrez PowerShell à la racine du dépôt cloné.

```powershell
$env:PYTHONPATH = Join-Path $PWD.Path 'src'
```

## Afficher la webcam

```powershell
uv run --python 3.11 python -m ghostdesk preview --camera 0
```

Utilisez Échap dans la fenêtre pour quitter. L’aperçu n’enregistre aucune image.

### Choisir un téléphone connecté en USB

Branchez le téléphone avec un câble de données. Si le téléphone propose « Webcam » dans ses options USB, activez ce mode. Si vous utilisez une application de webcam USB, attendez que son aperçu Windows affiche l’image du téléphone.

```powershell
uv run --python 3.11 python -m ghostdesk list-cameras
```

Repérez le nom du téléphone ou de son application. Pour une caméra nommée « Camo Camera », utilisez son nom ou un fragment unique pour tester une image, puis ouvrir l’aperçu.

```powershell
uv run --python 3.11 python -m ghostdesk check-camera --camera Camo
uv run --python 3.11 python -m ghostdesk preview --camera Camo
```

Windows peut proposer deux entrées pour une même caméra, via Media Foundation et DirectShow. La sélection par nom privilégie Media Foundation. Si une entrée ne fournit aucune image, passez le numéro de l’autre ligne du même appareil à `--camera`. Relancez la liste après une reconnexion. La commande `camera-id Camo` affiche le numéro à utiliser avec d’autres outils OpenCV, par exemple le pilote expérimental de frappe.

## Vérifier CUDA

```powershell
uv run --python 3.11 python -m ghostdesk check-cuda
```

Le diagnostic affiche les GPU NVIDIA vus par le pilote, la version maximale de CUDA indiquée par ce pilote et le nombre de GPU CUDA utilisables par OpenCV. Le paquet OpenCV fourni utilise le CPU, y compris sur un PC équipé d’un GPU NVIDIA.

## Lancer les tests

```powershell
uv run --python 3.11 python -m unittest discover -s tests -v
```

Les tests utilisent des données simulées et s’exécutent sans webcam. Le notebook `notebooks/00_capture.ipynb` montre les canaux de couleur et le comportement en cas d’image manquante. Pour l’ouvrir, utilisez un noyau Jupyter avec OpenCV et NumPy disponibles.

Les essais de [clavier AZERTY](demos/gesture-mouse/README.md#clavier-azerty-par-trajectoire) et de [suivi du regard](demos/gesture-mouse/README.md#test-du-regard) sont des expériences séparées.
