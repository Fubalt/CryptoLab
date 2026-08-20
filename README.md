# 🧪 CryptoLab — Laboratoire Quantitatif & Simulation de Trading Fictif

> ⚠️ **APPLICATION STRICTEMENT ÉDUCATIVE ET EXPÉRIMENTALE (PAPER TRADING EXCLUSIF)**  
> **Aucun ordre réel. Aucune clé API privée. Aucun compte réel connecté. 100 % Argent fictif.**

CryptoLab est une plateforme quantitative complète d'analyse de marché, de modélisation mathématique du risque/rendement, de backtesting historique rigoureux, d'observation en direct et de paper trading automatisé déterministe.

---

## 🛠️ 1. Stack Technologique

| Couche | Technologies & Librairies |
|---|---|
| **Frontend** | Next.js 16 (App Router, Turbopack), React 19, TypeScript, Tailwind CSS, shadcn/ui, Vitest |
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.0 (Async), Pydantic v2, Ruff Linter, Pytest |
| **Base de Données** | SQLite locale (`cryptolab.db` avec tables d'audit immuables) |
| **Données de Marché** | CCXT — Adaptateur public Coinbase Advanced (Marché Spot USDT, données publiques uniquement) |
| **Analyse Quantitative** | Pandas, NumPy, SciPy (Scoring multi-critères déterministe) |

---

## 📦 2. Fonctionnalités Livrées (Étapes 1 à 11 Validées)

1. **Scanner de Marché** : Sélection d'univers d'actifs (spot USDT), calcul de métriques (RSI, SMA, Rendements, Volatilité, Max Drawdown, Sharpe, Sortino, Corrélation BTC), détection de qualité de données et score composite 0-100.
2. **Gestion de Portefeuille Fictif** : Modélisation des allocations basées sur le score et l'anti-corrélation, calcul réaliste des frais taker/maker et du slippage, gestion des ordres de stop-loss avec gaps baissiers.
3. **Moteur de Backtesting Historique** : Simulation pas-à-pas événementielle sans fuite d'information future ($\text{Signal à Close}[t] \to \text{Exécution à Open}[t+1]$), découpage Train / Validation / Test scellé, benchmarks BTC Buy & Hold et 1/N.
4. **Mode Observation en Direct (`OBSERVATION_PURE`)** : Radar de marché en lecture seule stricte, sans aucune écriture sur le portefeuille virtuel, avec cooldown serveur 15s (HTTP 429) et audit d'invariance financière.
5. **Strategy Lab & Recherche Quantitative** : Banc d'essai comparatif de 9 variantes déterministes sur bougies réelles, sélection sur jeu de Validation scellé, traçabilité du Cost Drag et du Turnover.
6. **Paper Trading Automatisé en Direct** : Boucle de simulation sur bougies journalières clôturées en UTC, exécution manuelle ou récurrente, double barrière d'idempotence et journal d'audit immuable (`append-only`).

---

## 🗺️ 3. Routes de l'Application Frontend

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

## ⚡ 4. Paper Trading en Direct (Spécifications & Sécurité)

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

## 🔍 5. Procédure de Test Manuel Prudent

1. **Démarrer les serveurs** :
   ```bash
   # Terminal 1 — Backend FastAPI
   cd backend && uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
   
   # Terminal 2 — Frontend Next.js
   cd frontend && npm run dev
   ```
2. **Ouvrir la page** : Naviguer vers `http://localhost:3000/paper-trading`.
3. **Vérifier l'état initial** :
   - Confirmer la présence de la bannière permanente `SIMULATION FICTIVE — AUCUN ORDRE RÉEL`.
   - Confirmer que l'état affiché est **`ARRÊTÉ`** (`STOPPED`).
   - Vérifier que les métriques affichent `—` tant que le portefeuille n'est pas chargé.
4. **Tester l'Exécution Manuelle (Run-Once)** :
   - Cliquer sur `Cycle Fictif Unique (Run-Once)`.
   - Valider la modale de confirmation explicite.
   - Observer le statut retourné (`success`, `skipped`, `degraded`, `error` ou `already_processed`).
   - Cliquer une seconde fois sur Run-Once : vérifier que le statut retourné est **`already_processed`** (idempotence).
5. **Tester l'Arrêt d'Urgence (Kill Switch)** :
   - Cliquer sur le bouton rouge `ARRÊT D'URGENCE`.
   - Confirmer le passage immédiat à `ARRÊT D'URGENCE (KILL SWITCH)`.
   - Vérifier que toute nouvelle tentative d'exécution est bloquée (HTTP 409).
   - Cliquer sur `Réinitialiser vers Arrêté` pour restaurer l'état nominal `STOPPED`.
6. **Règle absolue** : Ne jamais saisir de clés d'API privées ni de clés secrètes.

---

## 🧪 6. Commandes de Test & Validation

```bash
# Tests Backend Pytest (190 tests)
cd backend && uv run pytest -v

# Linter Backend Ruff
cd backend && uv run ruff check .

# Tests Frontend Vitest (118 tests)
cd frontend && npm test

# Build Frontend Next.js 16 (Production)
cd frontend && npm run build
```

### Résultats de Référence Validés
- ✅ **190 / 190 tests backend passés** (100 %)
- ✅ **118 / 118 tests frontend passés** (19 suites, 100 %)
- ✅ **Build Next.js 16 réussi** (0 erreur TypeScript, 0 avertissement)
- ✅ **Ruff sans erreur** (0 violation)

---

## ⚠️ 7. Limites Méthodologiques & Avertissements

- **Données Publiques Uniquement** : Basé exclusivement sur les flux de marché publics Coinbase REST.
- **Biais du Survivant (*survivor_only*)** : L'univers d'actifs testé reflète les paires actives au moment de l'analyse.
- **Nature Purement Expérimentale** : Les performances passées ou simulées ne préjugent en rien des résultats futurs.
- **Aucune Garantie Financière** : CryptoLab est un laboratoire de recherche algorithmique et ne constitue en aucun cas un conseil en investissement.
- **Aucune Exécution Réelle** : Aucune interaction avec des fonds réels n'est supportée par conception.

---

## 📁 8. Structure Détaillée du Projet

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
