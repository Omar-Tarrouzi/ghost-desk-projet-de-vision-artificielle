# GhostDesk

GhostDesk est un projet de vision artificielle pour Windows. Il vise à transformer une surface de travail en clavier virtuel et à permettre le contrôle de la souris par gestes à l’aide d’une webcam.

La version actuelle fournit les types Python qui représentent les points d’une main et les événements de clavier ou de souris. La webcam, le suivi des mains, le clavier virtuel et les gestes souris font partie de la démonstration prévue.

## Lancer les tests

Installez uv et Python 3.11, puis ouvrez PowerShell à la racine du dépôt cloné.

```powershell
$env:PYTHONPATH = Join-Path $PWD.Path 'src'
uv run --python 3.11 python -m unittest discover -s tests -v
```

Les tests utilisent des données simulées et s’exécutent sans webcam. Ils vérifient notamment la représentation des 21 points d’une main et la création d’un événement de frappe.
