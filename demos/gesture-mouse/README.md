# Démonstration de souris gestuelle

Ouvrez PowerShell dans ce dossier. Avec Python 3.11 et uv, téléchargez le modèle officiel de suivi des mains, puis démarrez la caméra intégrée.

```powershell
Invoke-WebRequest 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile hand_landmarker.task
uv run --locked --python 3.11 python mouse_demo.py --camera 0
```

Pour choisir une autre webcam, utilisez le numéro indiqué par `list-cameras` dans le projet principal.

- **1 — Clics.** Visez avec l’index. Pincez puis relâchez le pouce et l’index pour un clic gauche. Faites deux pincements au même endroit pour un double-clic. Pour un clic droit, pincez pouce et majeur avec l’index écarté.
- **2 — Glisser.** Pincez la carte, déplacez la main, puis relâchez dans le cadre.
- **3 — Défiler.** Formez un V avec l’index et le majeur tendus et les autres doigts repliés. Gardez le pouce à l’écart, puis montez ou descendez la main.
- **4 — Sélection.** Pincez dans le fond vide et étirez le rectangle pour sélectionner les fichiers simulés.

Espace met la démo en pause. R réinitialise l’exercice. Échap ferme la fenêtre. Les gestes agissent sur les exercices de la fenêtre de démonstration. Les seuils de reconnaissance restent à évaluer sur de vraies sessions.

```powershell
uv run --locked --python 3.11 python -m unittest discover -v
```
