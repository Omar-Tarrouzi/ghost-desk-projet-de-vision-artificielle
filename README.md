# GhostDesk

GhostDesk est un projet de vision artificielle pour Windows. Il vise à transformer une surface de travail en clavier virtuel et à permettre le contrôle de la souris par gestes à l’aide d’une webcam.

Cette version fournit un aperçu webcam et les types Python qui représentent les points d’une main et les événements de clavier ou de souris. Le suivi des mains, le clavier virtuel et les gestes souris font partie de la démonstration prévue.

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

La [démo de souris gestuelle](demos/gesture-mouse/README.md) permet d'essayer les clics, le glisser-déposer, le défilement et la sélection dans une fenêtre d'entraînement.
