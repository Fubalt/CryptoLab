# 🧪 CryptoLab — Laboratoire Quantitatif & Simulation de Trading Fictif

> ⚠️ **APPLICATION STRICTEMENT ÉDUCATIVE ET EXPÉRIMENTALE (PAPER TRADING EXCLUSIF)**  
> **Aucun ordre réel. Aucune clé API privée. Aucun compte réel connecté. 100 % Argent fictif.**

CryptoLab est une plateforme quantitative complète d'analyse de marché, de modélisation mathématique du risque/rendement, de backtesting historique rigoureux, d'observation en direct et de paper trading automatisé déterministe.

---

# 🚀 Instructions — Installer et lancer CryptoLab sur son ordinateur

Ce guide pas à pas détaille la procédure complète pour installer, configurer, lancer et tester CryptoLab en local sur votre machine.

---

## 1. Prérequis

Avant de commencer, assurez-vous de disposer d'un environnement compatible :
- **Système d'exploitation** : macOS, Linux, ou Windows (avec [WSL2](https://learn.microsoft.com/fr-fr/windows/wsl/install)) ;
- **Git** ;
- **Python 3.11** ou supérieur ;
- **uv** (gestionnaire de paquets et d'environnements virtuels Python ultra-rapide) ;
- **Node.js 18** ou supérieur ;
- **npm** (inclus avec Node.js) ;
- **Ports réseau 8000 et 3000 libres** sur votre machine locale (`127.0.0.1`) ;
- **Aucune clé API privée nécessaire** (toutes les données de marché exploitées sont publiques).

### Commandes de vérification des prérequis

Exécutez ces commandes dans votre terminal pour vérifier la présence des outils requis :

```bash
git --version
python3 --version
uv --version
node --version
npm --version
```

> 💡 **Si `uv` n'est pas encore installé** :
> ```bash
> # macOS / Linux
> curl -LsSf https://astral.sh/uv/install.sh | sh
> 
> # Windows (PowerShell)
> powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
> ```

---

## 2. Cloner le dépôt

Clonez le dépôt public depuis GitHub et placez-vous dans le dossier racine du projet :

```bash
git clone https://github.com/Fubalt/CryptoLab.git
cd CryptoLab
```

---

## 3. Configurer l’environnement

CryptoLab fournit des fichiers modèles d'environnement avec des valeurs par défaut prêtes pour le développement local :

```bash
# Configuration à la racine du projet
cp .env.example .env

# Configuration spécifique du frontend
cp frontend/.env.local.example frontend/.env.local
```

Si vous souhaitez travailler de manière isolée dans le sous-dossier `backend/`, un fichier `backend/.env.example` est également disponible :
```bash
cp backend/.env.example backend/.env
```

### 🔒 Règles de sécurité pour les fichiers d'environnement
- **Ne jamais committer de fichiers `.env` ou `.env.local`** : ils sont automatiquement ignorés par `.gitignore`.
- **Aucune clé d'API privée Coinbase requise** : CryptoLab interroge uniquement les endpoints publics de cotation spot (CCXT Coinbase REST public).

---

## 4. Installer et lancer le backend

Ouvrez un **premier terminal** à la racine du projet `CryptoLab` :

```bash
cd backend
uv sync
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### Informations Backend :
- **Point d'entrée API** : [http://localhost:8000](http://localhost:8000)
- **Documentation interactive Swagger** : [http://localhost:8000/docs](http://localhost:8000/docs)
- **Documentation alternative ReDoc** : [http://localhost:8000/redoc](http://localhost:8000/redoc)
- 🔴 **Laissez ce terminal ouvert** pendant l'utilisation de l'application.

---

## 5. Installer et lancer le frontend

Ouvrez un **second terminal**, rendez-vous dans le dossier `frontend` et lancez le serveur de développement Next.js :

```bash
cd CryptoLab/frontend
npm install
npm run dev
```

### Informations Frontend :
- **Application Web** : [http://localhost:3000](http://localhost:3000)
- 🔴 **Laissez ce second terminal ouvert**.

---

## 6. Première vérification

Une fois les deux serveurs démarrés, ouvrez votre navigateur et parcourez les différentes pages de l'application :

| Route | Page | Description & Contrôle |
|---|---|---|
| `/scanner` | Scanner de Marché | Analyse des actifs spot USDT et scores composites |
| `/portfolio` | Portefeuille Fictif | Valorisation simulée, allocation par score, historique |
| `/backtest` | Backtesting Historique | Moteur événementiel pas-à-pas sans fuite future |
| `/observation` | Mode Observation | Radar de marché en lecture seule (`OBSERVATION_PURE`) |
| `/strategies` | Strategy Lab | Catalogue des 9 variantes stratégiques |
| `/strategies/compare` | Comparateur de Stratégies | Matrice de décision et robustesse scellée Train/Val/Test |
| `/paper-trading` | Paper Trading en Direct | Boucle d'exécution simulée déterministe |

> 🛡️ **État par défaut du Paper Trading** :  
> Le mode est **strictement fictif** et le scheduler est **`STOPPED`** par défaut à chaque démarrage. Aucun cycle ni passage d'ordre simulé ne démarre sans action explicite de votre part.

---

## 7. Synchroniser les données publiques

Pour alimenter le scanner et les modules avec les données de marché en direct :
1. Rendez-vous sur la page `/scanner` ou `/portfolio`.
2. Le backend interroge automatiquement l'API publique Coinbase via la librairie CCXT.
3. **Important** :
   - Seules les **données publiques** (cours OHLCV, volume, carnets) sont récupérées.
   - **Aucun compte Coinbase** ni **aucune clé API privée** n'est nécessaire.
   - Au tout premier lancement, la base locale SQLite `cryptolab.db` est initialisée.
   - Si l'historique récupéré est insuffisant pour certaines paires, le scanner ou le paper trading peut marquer certains actifs comme `skipped` ou passer en mode `degraded`.

---

## 8. Tester le Paper Trading prudemment

Pour expérimenter la simulation de paper trading en direct en toute sécurité :

1. Ouvrez la page `/paper-trading` ([http://localhost:3000/paper-trading](http://localhost:3000/paper-trading)).
2. **Vérifiez l'état initial** : le badge affiche **`ARRÊTÉ`** (`STOPPED`).
3. **Vérifiez le bandeau d'avertissement** : `SIMULATION FICTIVE — AUCUN ORDRE RÉEL` est visible en permanence.
4. *(Recommandé)* Sauvegardez votre fichier de base locale SQLite (`cryptolab.db`) si vous souhaitez conserver l'état antérieur de vos simulations.
5. **Tester l'exécution unitaire (`Run Once`)** :
   - Cliquez sur le bouton `Cycle Fictif Unique (Run-Once)`.
   - Une modale de confirmation s'affiche : confirmez l'exécution.
   - Le cycle s'exécute sur la dernière bougie journalière UTC clôturée.
6. **Vérifier le statut du cycle** : observez le journal d'audit (`success`, `skipped`, `degraded` ou `error`).
7. **Tester la barrière d'idempotence** :
   - Cliquez immédiatement une seconde fois sur `Cycle Fictif Unique (Run-Once)` et confirmez.
   - Vérifiez que le statut retourné est **`already_processed`** (la contrainte d'unicité empêche tout double traitement d'une même bougie).
8. **Tester l'Arrêt d'Urgence (Kill Switch)** :
   - Cliquez sur le bouton rouge `ARRÊT D'URGENCE`.
   - Le système passe instantanément en état **`EMERGENCY_STOPPED`** et bloque toute nouvelle action.
9. **Réinitialiser** :
   - Cliquez sur `Réinitialiser vers Arrêté` pour repasser à l'état nominal `STOPPED`.

> ⚠️ **Impact d'un cycle Run-Once** :  
> L'exécution d'un cycle `Run Once` modifie le portefeuille fictif local (recalcul des soldes virtuels, enregistrement de positions, de trades simulés et de snapshots d'equity). Aucun argent réel n'est engagé.

---

## 9. Lancer les tests

Pour valider l'intégrité complète de la plateforme (100 % de réussite attendue) :

### Tests & Linter Backend :
```bash
cd backend
uv run ruff check .
uv run pytest -v
```

### Tests & Build Frontend :
```bash
cd frontend
npm test
npm run build
```

### Résultats de référence validés :
- ✅ **190 tests backend Pytest** (100 % passés)
- ✅ **118 tests frontend Vitest** (19 suites, 100 % passées)
- ✅ **0 erreur de linter Ruff**
- ✅ **Build de production Next.js réussi** (0 erreur TypeScript, 0 avertissement)

---

## 10. Résolution des problèmes courants

| Problème / Message | Cause probable | Solution |
|---|---|---|
| `Address already in use` (Port 8000) | Une autre instance du backend ou un service occupe le port 8000 | Libérez le port (`lsof -i :8000` puis `kill <PID>`) ou modifiez `BACKEND_PORT` dans `.env`. |
| `Port 3000 is in use` (Port 3000) | Une autre application Next.js/Node occupe le port 3000 | Libérez le port (`lsof -i :3000` puis `kill <PID>`) ou Next.js utilisera automatiquement le port 3001. |
| `command not found: uv` | `uv` n'est pas installé ou n'est pas dans le `PATH` | Installez `uv` via `curl -LsSf https://astral.sh/uv/install.sh \| sh` et redémarrez votre terminal. |
| `command not found: node` ou `npm` | Node.js n'est pas installé | Téléchargez et installez Node.js LTS (>= 18) depuis [nodejs.org](https://nodejs.org/). |
| Erreur CORS (`Cross-Origin Request Blocked`) | Le frontend tente de joindre une URL API backend non autorisée | Vérifiez que `NEXT_PUBLIC_API_URL` dans `frontend/.env.local` correspond bien à `http://localhost:8000`. |
| Aucune donnée affichée / tableau vide | Le backend n'a pas encore téléchargé les données publiques | Rendez-vous sur `/scanner` pour déclencher la synchronisation initiale avec l'API publique Coinbase. |
| Base SQLite verrouillée (`database is locked`) | Accès concurrents anormaux sur SQLite | Le backend gère les transactions asynchrones. Arrêtez les processus orphelins et relancez le backend. |
| Erreur `HTTP 409 Conflict` en Paper Trading | Un cycle d'exécution est déjà en cours ou état bloqué | Attendez la fin du cycle en cours ou réinitialisez l'état depuis l'interface si nécessaire. |
| Erreur `HTTP 429 Too Many Requests` | Cooldown actif sur le Mode Observation (15s) | Attendez l'expiration du délai de cooldown de 15 secondes avant de rafraîchir l'observation. |
| État `EMERGENCY_STOPPED` bloqué | L'arrêt d'urgence a été déclenché | Cliquez sur le bouton `Réinitialiser vers Arrêté` sur `/paper-trading` pour débloquer le système. |
| Arrêter proprement les serveurs | Processus en cours d'exécution dans le terminal | Appuyez sur **`Ctrl + C`** dans chaque terminal (backend et frontend) pour stopper les services. |

---

## 11. Sécurité & Bonnes Pratiques

- 🚫 **Ne jamais renseigner de clés d'API privées** dans les fichiers `.env`, `.env.example` ou dans le code source.
- 🚫 **Ne jamais publier de fichier `.env` réel** sur un dépôt Git public ou partagé.
- 🚫 **Aucune connexion avec des fonds réels** : CryptoLab ne supporte aucune clé privée de trading, aucun ordre réel et aucun transfert de devises.
- 🎓 **Projet éducatif & expérimental** : ce logiciel est conçu à des fins exclusives de recherche quantitative et d'apprentissage algorithmique.
- 📉 **Aucune garantie financière** : les résultats issus des simulations, backtests ou observations ne constituent en aucun cas des incitations à l'investissement financier réel.

---

## 🛠️ 12. Stack Technologique

| Couche | Technologies & Librairies |
|---|---|
| **Frontend** | Next.js 16 (App Router, Turbopack), React 19, TypeScript, Tailwind CSS, shadcn/ui, Vitest |
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.0 (Async), Pydantic v2, Ruff Linter, Pytest |
| **Base de Données** | SQLite locale (`cryptolab.db` avec tables d'audit immuables) |
| **Données de Marché** | CCXT — Adaptateur public Coinbase Advanced (Marché Spot USDT, données publiques uniquement) |
| **Analyse Quantitative** | Pandas, NumPy, SciPy (Scoring multi-critères déterministe) |

---

## 📦 13. Fonctionnalités Livrées (Étapes 1 à 11 Validées)

1. **Scanner de Marché** : Sélection d'univers d'actifs (spot USDT), calcul de métriques (RSI, SMA, Rendements, Volatilité, Max Drawdown, Sharpe, Sortino, Corrélation BTC), détection de qualité de données et score composite 0-100.
2. **Gestion de Portefeuille Fictif** : Modélisation des allocations basées sur le score et l'anti-corrélation, calcul réaliste des frais taker/maker et du slippage, gestion des ordres de stop-loss avec gaps baissiers.
3. **Moteur de Backtesting Historique** : Simulation pas-à-pas événementielle sans fuite d'information future ($\text{Signal à Close}[t] \to \text{Exécution à Open}[t+1]$), découpage Train / Validation / Test scellé, benchmarks BTC Buy & Hold et 1/N.
4. **Mode Observation en Direct (`OBSERVATION_PURE`)** : Radar de marché en lecture seule stricte, sans aucune écriture sur le portefeuille virtuel, avec cooldown serveur 15s (HTTP 429) et audit d'invariance financière.
5. **Strategy Lab & Recherche Quantitative** : Banc d'essai comparatif de 9 variantes déterministes sur bougies réelles, sélection sur jeu de Validation scellé, traçabilité du Cost Drag et du Turnover.
6. **Paper Trading Automatisé en Direct** : Boucle de simulation sur bougies journalières clôturées en UTC, exécution manuelle ou récurrente, double barrière d'idempotence et journal d'audit immuable (`append-only`).

---

## 🗺️ 14. Routes de l'Application Frontend

| Route | Rôle & Description |
|---|---|
| `/` | Tableau de bord synthétique d'accueil |
| `/scanner` | Scanner d'actifs de marché et décomposition détaillée des scores |
| `/portfolio` | Gestion du portefeuille fictif (soldes, allocations, configuration) |
| `/portfolio/trades` | Journal d'audit des ordres simulés |
| `/portfolio/history` | Historique des snapshots de valorisation virtuelle |
| `/backtest` | Formulaire de paramétrage de backtest historique |
| `/backtest/runs` | Historique des exécutions de backtests |
| `/backtest/runs/[id]` | Analyse approfondie d'un run (equity curves, métriques, trades) |
| `/observation` | Mode Observation en direct et signaux théoriques (`OBSERVATION_PURE`) |
| `/strategies` | Bibliothèque des variantes du Strategy Lab |
| `/strategies/compare` | Lancement d'une session d'évaluation comparative |
| `/strategies/sessions/[id]` | Matrice comparative et analyse détaillée d'une session de recherche |
| `/paper-trading` | **Tableau de bord de Paper Trading en Direct** (contrôles, logs d'audit, métriques) |

---

## ⚡ 15. Paper Trading en Direct (Spécifications & Sécurité)

Le module de Paper Trading (`/paper-trading`) applique des règles de sécurité formelles :
- **Désactivé par défaut** : Lors de tout démarrage ou redémarrage du backend, l'état initial est **`STOPPED`**. Aucun cycle automatique n'est exécuté sans action utilisateur.
- **Machine à 7 États** : `stopped`, `starting`, `running`, `stopping`, `emergency_stopped`, `degraded`, `error`.
- **Démarrage Contrôlé (`POST /start`)** : Requiert une confirmation explicite (`{ confirmation: true }`) pour activer la boucle récurrente.
- **Exécution Manuelle (`POST /run-once`)** : Exécute immédiatement un cycle unique sur la dernière bougie clôturée avec confirmation distincte.
- **Arrêt Gracieux (`POST /stop`)** : Interrompt l'attente et attend la fin atomique du cycle en cours avant le passage à `STOPPED`.
- **Arrêt d'Urgence / Kill Switch (`POST /emergency-stop`)** : Bouton rouge visible en permanence sur l'interface, prioritaire inconditionnel, annulant les attentes et verrouillant l'état en `EMERGENCY_STOPPED`.
- **Règle Temporelle Stricte** : Évaluation sur bougies UTC clôturées uniquement ($\text{ts} + 86400000 \le \text{now}$). Signal à $\text{Close}[t] \to$ Exécution simulée à $\text{Open}[t+1]$.
- **Double Barrière d'Idempotence** : Vérification applicative pré-cycle + contrainte SQL unique `uq_paper_execution_cycle` convertissant les collisions en `already_processed` sans doublon ni crash.
- **Journal d'Audit Immuable** : Table `paper_execution_logs` en mode append-only strict (lecture seule sur l'interface).

---

## ⚠️ 16. Limites Méthodologiques & Avertissements

- **Données Publiques Uniquement** : Basé exclusivement sur les flux de marché publics Coinbase REST.
- **Biais du Survivant (*survivor_only*)** : L'univers d'actifs testé reflète les paires actives au moment de l'analyse.
- **Nature Purement Expérimentale** : Les performances passées ou simulées ne préjugent en rien des résultats futurs.
- **Aucune Garantie Financière** : CryptoLab est un laboratoire de recherche algorithmique et ne constitue en aucun cas un conseil en investissement.
- **Aucune Exécution Réelle** : Aucune interaction avec des fonds réels n'est supportée par conception.

---

## 📁 17. Structure Détaillée du Projet

```
cryptolab/
├── README.md                           # Documentation générale & guide d'utilisation
├── docs/                               # Documentation technique et rapports d'étape
│   ├── architecture.md                 # Architecture système globale
│   ├── strategy.md                     # Règles de scoring & d'allocation
│   ├── risk-management.md              # Gestion des risques, stops et sizing
│   ├── backtesting.md                  # Méthodologie du backtesting événementiel
│   ├── limitations.md                  # Avertissements et limites méthodologiques
│   ├── project-status.md               # État d'avancement des Étapes 1 à 11
│   └── step11_final_report.md          # Rapport de clôture formel de l'Étape 11
├── backend/                            # API FastAPI & Moteurs Quantitatifs
│   ├── main.py                         # Point d'entrée de l'application FastAPI
│   ├── app/
│   │   ├── core/                       # Configuration, logging, sécurité
│   │   ├── database.py                 # Configuration SQLAlchemy Async & Sessions
│   │   ├── models/                     # Modèles SQL (Portfolio, Trade, PaperExecutionLog, etc.)
│   │   ├── schemas/                    # Schémas Pydantic v2 & validation
│   │   ├── routers/                    # Endpoints REST (scanner, portfolio, backtest, observation, strategies, paper_trading)
│   │   └── services/                   # Moteurs (PortfolioManager, BacktestEngine, StrategyLab, PaperCycleExecutor, PaperScheduler)
│   └── tests/                          # 190 tests Pytest (unitaires, concurrence, comptabilité)
└── frontend/                           # Application Next.js 16 (App Router)
    ├── src/
    │   ├── app/                        # Pages & Routes (/scanner, /portfolio, /backtest, /observation, /strategies, /paper-trading)
    │   ├── components/                 # Composants d'interface (scanner, portfolio, backtest, observation, strategies, paper)
    │   ├── lib/                        # Client API centralisé (api.ts) et formatters
    │   └── types/                      # Définitions TypeScript (asset, portfolio, backtest, observation, strategy_lab, paperTrading)
    └── __tests__/                      # 118 tests Vitest (composants, pages, intégration)
```

