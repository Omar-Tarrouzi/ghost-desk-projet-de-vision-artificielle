# GhostDesk — Guide de reprise pour Reda

**Objectif de la soutenance.** Montrer le chemin qui mène d’une image à une action, puis expliquer comment on mesure les erreurs. Commencer par la souris, qui correspond au sujet 1. Présenter la frappe sur table comme l’expérience qui teste les limites d’une caméra RGB.

## Première exécution sur le PC de tournage

Sous Windows, avec Git et uv installés, ouvrir PowerShell à la racine du clone. Enregistrer les changements locaux avant de changer de branche. Pour une première installation, voir aussi le [clonage et le choix de la caméra](DEMARRAGE_ET_CLAVIER.md).

```powershell
git fetch origin
git switch feature/camera-preview
git pull --ff-only
.\Preparer.ps1 -AvecRegard
.\Presentation.cmd
```

`Preparer.ps1` installe l’environnement de démo verrouillé avec Python 3.11. Il vérifie les fichiers de modèles déjà présents et télécharge ceux qui manquent. Sans `-AvecRegard`, seul le modèle de main est requis. Il lance ensuite une inférence de contrôle et les tests de la démo. Si les scripts sont désactivés, utiliser la procédure manuelle du [guide d’installation](DEMARRAGE_ET_CLAVIER.md).

| Menu | Démonstration | Matériel |
|---|---|---|
| 1 | Souris, apprentissage, regard et clavier par groupes. D ouvre aussi le bureau à un index. | Webcam |
| 2 | Séquence synthétique des quatre exercices de souris | Aucun |
| 3 | AZERTY cliquable. Taper « salit », choisir « salut », puis U pour annuler. | Souris physique |
| 4 | Bureau à un index, démarrage direct | Caméra fixe orientée vers la table |
| 5 | Bureau à deux index en alternance | Les deux paumes doivent rester visibles |

Pour les modes vidéo, le second menu propose la caméra 0 ou 1401. Pour un autre identifiant, utiliser les commandes suivantes à la racine. Fermer une fenêtre de caméra avant de lancer la suivante.

```powershell
$env:PYTHONPATH = Join-Path $PWD.Path 'src'
uv run --locked --python 3.11 python -m ghostdesk list-cameras
uv run --locked --python 3.11 python -m unittest discover -s tests -q
$cam = 0  # remplacer par l'identifiant de la caméra physique
cd demos\gesture-mouse
uv run --locked --python 3.11 python mouse_demo.py --desk-two --camera $cam
```

## Essai de frappe en trois étapes

**1. Vérifier la géométrie.** Incliner la caméra légèrement et marquer un rectangle large sur la table. Cliquer haut gauche, haut droit, bas droit, bas gauche. Viser les quatre coins et le centre. Utiliser Espace pour confirmer la lettre surlignée. Si la mauvaise lettre est déjà surlignée, corriger le cadrage et refaire les coins avec R. R efface aussi les réglages de frappe. Le clavier est dessiné dans la vidéo.

**2. Vérifier la validation volontaire.** P active le pincement. Viser avec le pouce écarté, refermer la pince pendant au moins 70 ms puis rouvrir. La cible est verrouillée au début de la fermeture. Un maintien n’ajoute pas de deuxième lettre. En mode deux index, garder une paume dans chaque moitié et éviter le milieu. Les positions ambiguës et deux validations dans la même image sont rejetées. P revient à Espace. Le mode manuel exige une seule touche visée.

**3. Mesurer la frappe.** Placer une seule main dans le champ, viser une touche centrale puis appuyer sur A. Pour chaque prise, lire la consigne et presser brièvement Espace. Attendre quelques images au-dessus de la touche, exécuter le mouvement une fois puis revenir au repos avant la fin des 1,6 s. Pour « survoler », approcher le doigt sans toucher. Garder l’index dans la grille. Refaire toute prise interrompue.

Les huit premières prises règlent le détecteur. Les quatre suivantes le testent sans modifier ses paramètres. Le bilan donne le nombre d’essais avec le bon nombre d’émissions, en comparaison du seuil initial. **Appuyer sur S avant de quitter le bilan** pour sauvegarder les mesures. Entrée applique le réglage et active la frappe. A quitte sans l’appliquer. T bascule ensuite entre frappe et validation par Espace. Les réglages sont propres au cadrage en cours.

En mode T, le graphique retrace deux secondes d’amplitude. Le trait jaune indique le seuil. Le signal vert correspond au premier index et le bleu au second. Un franchissement doit être suivi d’une remontée pour produire une lettre. Si les deux méthodes confondent survol et contact, filmer cette limite et utiliser P pour la suite.

![Exemple synthétique de franchissement de seuil et de correction](signal-frappe.png)

*Illustration sur données synthétiques. Le pic représente une descente suivie d’une remontée. Seul un essai réel permettra de vérifier s’il correspond à un contact.*

**Écrire et corriger.** Les trois suggestions se choisissent par clic ou avec 1 à 3. Essayer « salit » pour une touche voisine et « sault » pour une inversion. U annule la dernière modification, y compris le remplacement d’un mot. Retour arrière enlève un caractère. C remplace le presse-papiers Windows. Passer au Bloc-notes puis coller avec Ctrl+V. Le texte reste dans la session, sans envoi automatique à la fenêtre active.

## Bilan expérimental

Depuis `demos/gesture-mouse`, après avoir exporté au moins une session complète avec S dans le bilan de frappe, exécuter les commandes suivantes.

```powershell
uv run --locked --python 3.11 python desk_report.py
Get-Content -Encoding utf8 results\bilan-frappes.md
```

Par défaut, le bilan regroupe les fichiers `results/desk-*.csv`. Pour comparer des montages, passer explicitement les chemins des sessions d’un seul montage à la fois et conserver une copie du bilan avant de relancer la commande. Les CSV contiennent le signal relatif horodaté, les changements de touche, la consigne et les résultats. Ils excluent les images et le texte saisi.

| Mesure | Lecture |
|---|---|
| Comptes exacts | Une émission pour une frappe, zéro pour un survol. |
| Précision | Parmi les prises ayant déclenché une émission, proportion de frappes demandées. |
| Rappel | Parmi les frappes demandées, proportion ayant déclenché au moins une émission. |
| F1 | Moyenne harmonique de la précision et du rappel. Une métrique sans dénominateur est marquée n.d. |
| Doublons et interruptions | Émissions supplémentaires et prises interrompues. Les interruptions incluent les deux phases et sont indiquées séparément des scores. |

Une prise correspond à une décision binaire, même si elle contient plusieurs dizaines d’images. La consigne sert de référence. Le score ne dit pas si le doigt a réellement touché le bureau, ni si la lettre était correcte. Filmer de profil quelques essais et noter séparément les touches visées et obtenues.

## Souris Windows

La souris d’entraînement reste confinée à sa fenêtre. Pour le contrôle réel, utiliser uniquement cette commande depuis le dossier de démo, après avoir essayé les gestes en simulation.

```powershell
uv run --locked --python 3.11 python mouse_demo.py --windows-mouse --camera $cam
```

Ouvrir un document de test sans enjeu sur l’écran principal. **Maintenir F8 et présenter une main ouverte pendant 0,4 s** pour activer la commande. Relâcher F8 pour suspendre. Échap ferme le mode. Ces touches peuvent aussi être reçues par l’application au premier plan. Le programme vérifie leur état pendant cette session.

- Index pour pointer, pince pouce–index pour le clic gauche et pouce–majeur pour le clic droit. Le clic intervient au relâchement. Une pince de plus de 0,8 s ou un déplacement supérieur à 18 pixels dans le repère de la démo annule le clic.
- V maintenu puis montée ou descente pour défiler. Dans l’exercice 3 de la fenêtre d’entraînement, le bandeau indique quel doigt corriger et la barre montre les 300 ms de maintien.
- La perte de suivi suspend les commandes. Ce mode emploie les règles géométriques. Aucun bouton système n’est maintenu. Le glisser-déposer et la sélection rectangulaire restent dans la simulation.

## Clavier Windows en direct

Pour la démo actuelle, composer le texte dans le clavier GhostDesk, appuyer sur **C**, puis coller avec **Ctrl+V** dans le Bloc-notes. Pour ajouter la saisie directe, partir de `desk_keyboard.py` et suivre ce parcours.

1. Ajouter un mode Windows à activation explicite. Choisir une fenêtre cible, afficher son titre et maintenir **F8** pour autoriser la saisie. Au relâchement, suspendre les envois et annuler toute frappe en cours. Si la fenêtre active change, suspendre et demander de sélectionner à nouveau la cible. Échap ferme le mode.
2. Utiliser la lettre confirmée par Espace, par le pincement ou par le détecteur temporel pour produire un seul événement `KEY_PRESS`. Brancher une sortie Windows distincte qui utilise `SendInput` en mode Unicode. Vérifier la fenêtre active juste avant chaque envoi. Garder le widget de saisie actuel pour la simulation et comme aperçu.
3. Commencer avec les lettres, l’espace et Retour arrière. Pour les suggestions, ajouter un mode « envoyer le mot validé » dans lequel GhostDesk conserve le mot en cours jusqu’à sa confirmation. Le mot corrigé est envoyé une seule fois. Cette méthode permet de corriger les lettres sans modifier un texte que l’utilisateur a déjà édité dans l’application cible.
4. Tester dans un Bloc-notes vierge avec « je suis prêt », deux lettres identiques et une correction « salit → salut ». Vérifier aussi l’absence d’envoi lors d’un survol, d’une perte de la main, d’un relâchement de F8 ou d’un changement de fenêtre. Tester le détecteur avec une sortie simulée, puis répéter sur Windows pour mesurer les omissions et les doublons.

## Ce que le cours apporte à la vidéo

| Notion | Démonstration courte et fichier à expliquer |
|---|---|
| TP1 et TP3, images et géométrie | Comparer le miroir de la souris et la perspective du bureau. Dans `overlay_preview.py`, quatre correspondances donnent une homographie, dont l’inverse localise la touche. |
| TD4, primitives | Montrer les 21 points, puis la distance entre les repères 5 et 17 qui sert d’unité de longueur. Les points proviennent d’un modèle préentraîné. |
| TP2 et TP4, filtrage et décision | Dans `desk_signals.py`, médiane sur trois images et seuils distincts de descente et de retour. La fenêtre de 550 ms démarre au mouvement. Le réglage compare sept amplitudes et deux orientations du signal. |
| TP5, apprentissage supervisé | Dans la souris, A apprend quatre postures et M change de méthode. Dans `gesture_learning.py`, 44 valeurs alimentent un SVM. Montrer la matrice de confusion et distinguer ce modèle du réglage de seuils du clavier. |
| Prévision temporelle | Dans la souris, P montre la position à 120 ms. Comparer une translation puis un arrêt. La croix ne commande aucune action. |
| Décision lexicale | Dans `desk_keyboard.py`, une substitution entre touches proches coûte 0,55, une permutation adjacente 0,70 et une suppression 1. Une proposition acceptée ne compte pas comme une frappe réussie. |

## Travaux à reprendre et à filmer

Créer une branche avec `git switch -c feature/desk-keyboard` après avoir récupéré la version publiée. Si elle existe déjà, utiliser `git switch feature/desk-keyboard` puis intégrer les nouveautés de `origin/feature/camera-preview`. Conserver les vidéos, CSV et profils hors de Git. Partager les mesures agrégées avec la configuration de prise de vue.

| Priorité | Travail restant | Critère de vérification |
|---|---|---|
| 1 | **Mesures réelles.** Comparer caméra intégrée et téléphone si disponible. Faire trois sessions par configuration, sans écarter les mauvais résultats. | Joindre le tableau seuil fixe contre réglage, les interruptions, le nombre de bonnes lettres et un extrait vidéo en continu. |
| 2 | **Évaluer la souris et les deux index.** Essayer les clics dans un document vierge et saisir la même phrase en modes Espace, P et T. | Vérifier la suspension par F8, la perte de suivi et Échap. Relever erreurs par caractère, temps, doublons et tentatives rejetées. |
| 3 | **Améliorer le contact.** Extraire vitesse, décélération, angle de l’index et profondeur relative. Comparer un classifieur aux seuils actuels. | Séparer des sessions entières pour le test. Conserver le modèle seulement si le rappel progresse sans hausse injustifiée des faux positifs. |
| 4 | **Suivre les mains lors des croisements.** Remplacer les deux zones fixes par une association temporelle des paumes puis suivre les autres doigts séparément. | Tests de changement d’ordre, croisement, occultation et frappe simultanée. Aucune attribution à la mauvaise main après une perte. |
| 5 | **Intégration et regard.** Adapter les événements à `Detector.process` et `KEY_PRESS`. Répéter l’évaluation du regard sur neuf cases avant de réduire la taille des groupes. | Une émission par confirmation, aucune après annulation. Présenter les scores des différentes sessions et les cases manquées. |

Pour filmer, suivre le [découpage proposé](CLAVIER_LIVE.md). Réserver le premier plan à une réussite simple, conserver au moins un essai de survol et présenter les limites à la fin. Afficher explicitement « simulation » pour toute séquence sans caméra.
