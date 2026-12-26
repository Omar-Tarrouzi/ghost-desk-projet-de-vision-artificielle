# GhostDesk — Une souris gestuelle avec une webcam

**Vision artificielle · Omar et Reda · Sujet 1 — Hand Gesture Recognition (Image / Vidéo)**

> Comment distinguer un clic, un déplacement et un défilement à partir des images d’une seule webcam, sans déclencher une action à chaque mouvement de la main ?

GhostDesk permet de manipuler des documents dans un bureau simulé. L’utilisateur vise avec l’index, pince pour saisir un objet et ouvre la main pour le déposer. Une même posture prend un sens différent selon la durée du geste, le déplacement et la position du curseur.

**Question expérimentale.** Sur les mêmes quatre postures, un classifieur personnalisé peut-il mieux distinguer les gestes d’un utilisateur que des seuils géométriques fixes ? Le prototype permet de changer de méthode pendant la démonstration. La comparaison sur plusieurs utilisateurs reste à réaliser.

## 1. Ce que nous montrons

| Besoin | Geste | Résultat observable |
|---|---|---|
| Viser et cliquer | Montrer une main ouverte, viser la cible et joindre brièvement pouce et index | Le pointeur suit l’index. Le compteur augmente au relâchement. Deux clics proches peuvent former un double-clic. |
| Ouvrir un menu | Joindre pouce et majeur, index écarté | Un menu contextuel apparaît sur la cible. |
| Déplacer un objet | Pincer la carte et déplacer la main en maintenant la pince | La carte suit la paume. Un dépôt est réussi si la carte est entièrement dans le cadre vert. |
| Parcourir une liste | Tendre index et majeur en V, replier annulaire et auriculaire, écarter le pouce | Après maintien du V, le mouvement vertical de la paume fait défiler les documents. |
| Sélectionner plusieurs fichiers | Pincer dans le fond vide et étirer un rectangle | Les fichiers dont le centre appartient au rectangle sont sélectionnés. |

![Simulation de la sélection des fichiers 1, 2, 4 et 5 à partir de points de main synthétiques](docs/selection-simulation.png)

*Exemple de simulation. La vignette montre les points fournis au moteur de règles. Le rectangle vert donne un aperçu de la sélection avant le relâchement.*

La démonstration par défaut agit dans sa propre fenêtre. Le [mode Windows facultatif](docs/PASSATION.md#souris-windows) utilise une commande maintenue pour autoriser les déplacements, les clics et le défilement sur le PC. La saisie de texte est une extension expérimentale de la même interface.

### Extension — écrire en combinant regard et main

La touche **K** ouvre un clavier AZERTY en groupes. L’index vise une grande case et une pince pouce–index la confirme. Pour écrire **S**, choisir **QSDFG**, rouvrir la main puis sélectionner **S**. Les touches physiques **1 à 3** complètent le mot par préfixe dans un lexique français. Le clavier utilise sa propre mesure du pincement, indépendante du SVM.

La touche **G** remplace le pointage manuel par le regard. MediaPipe Face Landmarker fournit les positions des iris et des coins des yeux. Une régression régularisée, linéaire ou quadratique, apprend à relier ces mesures à 17 positions connues. Trois points servent au recentrage et neuf autres à l’évaluation. On valide la case surlignée avec la main ou Espace. Cette séparation entre visée et validation évite qu’un simple regard écrive une lettre.

Le précédent essai sur la grille numérique donnait **3 cases sur 9** avant comme après recentrage. Le clavier utilise donc de grandes cases et conserve le pointage manuel comme solution de repli. La précision de la saisie combinée reste à mesurer. **Échap** revient à la souris.

### Extension — clavier sur le plan de la table

La touche **D** ouvre un [prototype de frappe sur bureau](docs/CLAVIER_LIVE.md). Une homographie associe l’index à une touche. Une médiane temporelle et deux seuils permettent d’expérimenter une frappe par descente et remontée. La correction lexicale favorise les substitutions entre touches voisines. La validation manuelle par Espace reste disponible. **C** copie le texte dans le presse-papiers Windows sur demande.

Dans le clavier, **A** compare 14 couples de paramètres sur huit prises, puis mesure le réglage retenu et la référence fixe sur quatre nouvelles prises. **P** utilise le pincement comme confirmation volontaire. Une variante à deux index suit chaque moitié de l’image séparément. Le [rapport de frappe](demos/gesture-mouse/desk_report.py) calcule précision, rappel et F1 sur les essais de test terminés. Il distingue aussi les répétitions et les interruptions. La mesure du contact réel nécessite encore des essais filmés.

## 2. Correspondance avec le cahier des charges

Référence utilisée — *Cahiers des Charges Corrigés, Vision par Ordinateur & Audio (Pipelines Complets)*, sujet 1, étapes 1 à 4.

| Étape demandée | Réalisation dans GhostDesk | Comment la vérifier |
|---|---|---|
| 1. Prétraitement | OpenCV lit les images, applique un miroir horizontal et convertit BGR en RGB. Le redimensionnement sert à l’aperçu. L’entrée de MediaPipe reste en couleur. | Lever la main et observer l’aperçu miroir. [Acquisition](demos/gesture-mouse/mouse_demo.py) |
| 2. Extraction de caractéristiques | MediaPipe Hand Landmarker localise 21 repères. NumPy produit 42 coordonnées normalisées et deux rapports de distances. | Observer le squelette et les valeurs « Index » et « Majeur ». [Descripteur](demos/gesture-mouse/gesture_learning.py) |
| 3. Apprentissage supervisé | Un SVM de scikit-learn apprend quatre classes sur des prises étiquetées par consigne. La webcam fournit un petit jeu personnalisé adapté aux deux pinces. Le jeu Kaggle est une suggestion du sujet. | **A** lance la collecte. Comparer les deux séries de prises et lire le score sur quatre. [Apprentissage](demos/gesture-mouse/gesture_learning.py) |
| 4. Inférence sur CPU | Après entraînement, le SVM prédit la posture courante à chaque image exploitable. Le moteur temporel transforme la suite des postures en événements. | Lire le nom de la classe sous la vignette. **M** bascule la commande entre règles et SVM. [Décision](demos/gesture-mouse/mouse_gestures.py) et [interface](demos/gesture-mouse/mouse_scene.py) |

MediaPipe est un modèle préentraîné de localisation. **Le modèle que nous entraînons est le SVM**, chargé de distinguer main ouverte, pince pouce–index, pince pouce–majeur et V. Le sujet demande de reconnaître la posture présente. La prévision de la position future du curseur est une extension mesurée séparément.

## 3. Des travaux pratiques au prototype

| Support de cours | Procédé repris ou adapté |
|---|---|
| TP1, symétrie et canaux | Une image est une matrice de pixels. On échange l’ordre des canaux BGR et RGB avant l’inférence. |
| TP3, transformations géométriques | Le miroir rend le déplacement intuitif. La réduction de la vignette conserve les proportions de l’image. |
| TD4, primitives | Une description compacte remplace les pixels bruts. Ici les primitives sont des points anatomiques localisés par MediaPipe. Aucun filtre de Sobel n’intervient dans cette chaîne. |
| TP2, filtrage | Le principe de réduction du bruit est appliqué au temps. Une moyenne exponentielle lisse les positions successives du curseur avec une constante de temps de 60 ms. |
| TP4, seuillage | Le seuil porte ici sur une distance normalisée. Deux seuils distincts de fermeture et d’ouverture limitent les changements d’état dus aux tremblements. |
| TP5, partie 5, classification par LBP et SVM | On conserve l’enchaînement descripteur → apprentissage → prédiction → matrice de confusion. Le vecteur géométrique de la main remplace l’histogramme de texture LBP. |

### Exemple concret — de 21 points à un clic

Pour une image de largeur W et de hauteur H, on corrige les proportions des coordonnées MediaPipe avec `pᵢ = (xᵢ × W/H, yᵢ)`. On prend le poignet (0) comme origine et la distance entre les bases de l’index (5) et de l’auriculaire (17) comme largeur de référence.

```text
largeur = distance(p₅, p₁₇)
qᵢ      = (pᵢ − p₀) / largeur
index   = distance(q₄, q₈)
majeur  = distance(q₄, q₁₂)
vecteur = [q₀.x, q₀.y, …, q₂₀.x, q₂₀.y, index, majeur]
```

Les **44 valeurs** dépendent moins de la position de la main et de sa taille apparente. Une forte rotation de la paume peut encore modifier ces mesures.

- **Règles.** Une fois la main ouverte, un rapport pouce–index inférieur à 0,30 pendant au moins 100 ms amorce le clic. Le passage au-dessus de 0,50 termine la pince. Le V est détecté par l’extension des doigts et doit durer 300 ms.
- **SVM.** Un noyau radial RBF, avec `C=10` et `gamma="scale"`, sépare les quatre postures à partir du vecteur. La classe prédite pilote les transitions lorsque le mode SVM est actif. Une pose inconnue peut être affectée à l’une des quatre classes.
- **États temporels.** Les deux méthodes partagent les délais de confirmation. Une pince tenue sur une carte déplace l’objet avec la paume. Une perte de suivi ou un intervalle supérieur à 300 ms annule le geste. La main doit se rouvrir pour réarmer la commande.

## 4. Apprentissage et évaluation

1. **Entraînement.** L’utilisateur suit quatre consignes. Chaque pression brève sur Espace lance la collecte de 12 images valides d’une même posture, soit 48 vecteurs. Une interruption de suivi invalide la prise en cours.
2. **Test.** L’utilisateur refait les quatre gestes dans un autre ordre. Ces 48 nouveaux vecteurs sont réservés au test. Ce découpage par prise évite de répartir les images voisines d’une même prise entre entraînement et test.
3. **Mesure.** Pour chaque prise de test, la classe la plus fréquente parmi les 12 prédictions donne une décision. Le bandeau affiche le nombre de prises correctement classées sur quatre. La console affiche la matrice de confusion, avec les consignes en lignes et les prédictions en colonnes, dans l’ordre main ouverte, pince index, pince majeur, V.

### Première session sur webcam intégrée

Le classifieur a associé **4 prises sur 4** à la consigne attendue. Voici la matrice de confusion affichée par le programme lors de cette session. Chaque ligne correspond à une seule prise de test.

| Consigne ↓ / Prédiction → | Main ouverte | Pince index | Pince majeur | V |
|---|---:|---:|---:|---:|
| Main ouverte | 1 | 0 | 0 | 0 |
| Pince index | 0 | 1 | 0 | 0 |
| Pince majeur | 0 | 0 | 1 | 0 |
| V | 0 | 0 | 0 | 1 |

**Limite.** Une seule prise de test par classe chez une même personne constitue un contrôle fonctionnel. Ce résultat de 4/4 ne démontre pas la généralisation. Le score mesure la posture tenue. La réussite d’un dépôt dépend aussi du pointage, du déplacement et du relâchement.

**Prochaine évaluation proposée.** Pour chaque personne, entraîner le SVM puis refaire dix fois chaque geste avec chacune des deux méthodes, en alternant l’ordre. Relever le taux de réussite par tâche, le temps médian, les pertes de suivi et les activations involontaires pendant une minute de pointage libre. Conserver les essais ratés dans le dénominateur.

## 5. Extension — où sera le curseur dans 120 ms ?

La touche **P** active une croix jaune. Le [prédicteur](demos/gesture-mouse/pointer_forecast.py) estime une vitesse par régression linéaire sur les positions récentes du curseur lissé, sur environ 150 ms. Il projette ensuite la position 120 ms en avant et la limite à la fenêtre. La croix est uniquement visuelle.

Une fois le délai écoulé, le programme interpole la position observée entre les deux images qui encadrent l’échéance. Il mesure la distance en pixels entre cette position et la prévision. Il compare cette erreur à celle obtenue en supposant le curseur immobile. Le bandeau affiche les deux moyennes et le nombre de comparaisons.

| Essai synthétique | Erreur avec extrapolation | Erreur en supposant le curseur immobile |
|---|---:|---:|
| Mouvement uniforme à 50 pixels/s | 0 px | 6 px |
| Arrêt brusque après un déplacement à 100 pixels/s | 12 px | 0 px |
| Séquence complète simulée des quatre exercices, 832 comparaisons | 2,78 px | 8,15 px |

Ces résultats illustrent pourquoi une extrapolation aide lors d’un mouvement régulier et peut dépasser la cible lors d’un arrêt. Ils ne mesurent ni le gain de latence de la webcam ni la précision sur une main réelle.

## 6. État vérifié et démonstration

- **90 tests automatisés réussis** au total, dont 15 dans le projet principal et 75 dans le dossier des démonstrateurs. Les tests de frappe utilisent des entrées synthétiques. Les tests du mode Windows utilisent une sortie simulée. Ils ne mesurent pas la précision réelle du clavier.
- **Webcam intégrée.** Acquisition, localisation de la main sur CPU, entraînement et évaluation du SVM vérifiés sur la session ci-dessus. La fiabilité des actions complètes reste à mesurer.
- **Simulation reproductible.** Un clic, un dépôt réussi, neuf pas de défilement dans les deux sens et quatre fichiers sélectionnés (1, 2, 4 et 5). Les points sont générés artificiellement et traversent le moteur de règles. La simulation ne teste ni la caméra, ni MediaPipe, ni le SVM.

### Déroulé de présentation en trois minutes

| Temps indicatif | Démonstration |
|---|---|
| 0 à 30 s | Présenter la main ouverte puis rapprocher le pouce de l’index. Montrer les repères et la diminution de la distance. Réaliser un clic dans l’exercice 1. |
| 30 à 90 s | Appuyer sur **A**. Réaliser les huit prises avec **Espace**. Lire le score obtenu et expliquer la séparation des séries. |
| 90 à 140 s | Appuyer sur **M** pour activer le SVM. Montrer le nom de la pose. Dans l’exercice **4**, partir d’une zone vide et sélectionner plusieurs fichiers. Revenir aux règles avec **M** si nécessaire. |
| 140 à 180 s | Appuyer sur **P**, déplacer la main à vitesse régulière puis l’arrêter. Expliquer la différence entre classe actuelle, action et position future. |

Sur le PC de présentation, ouvrir [Presentation.cmd](Presentation.cmd) et choisir **1** puis **2** pour la caméra 1401. Dès le premier menu, **2** simule la souris et **3** le clavier. **Échap** quitte le mode courant. Sur un autre PC, suivre le [guide d’installation et d’utilisation](demos/gesture-mouse/README.md). Le modèle MediaPipe doit être présent pour utiliser la caméra.
