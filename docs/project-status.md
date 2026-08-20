# 📊 CryptoLab — État des Lieux du Projet & Rapport d'Étape

*Date de mise à jour : 20 Août 2026*  
*Mode global : SIMULATION / PAPER TRADING STRICT & OBSERVATION PURE (Aucun ordre réel, aucune clé privée)*

---

## 🚀 1. Étapes 1 à 11 Réalisées et Validées

| Étape | Domaine | Description & Réalisations | Statut |
|---|---|---|---|
| **Étape 1** | **Fondations & Architecture** | Architecture FastAPI + Next.js 16, SQLite/SQLAlchemy, Tailwind CSS, mode Paper Trading forcé. | ✅ Validée |
| **Étape 2** | **Données de Marché Publiques** | Adaptateur CCXT Coinbase Advanced public, synchronisation OHLCV 1d/1h, filtrage des stablecoins et tokens à levier. | ✅ Validée |
| **Étape 3** | **Indicateurs & Scoring** | Calcul déterministe (RSI, SMA, Rendements, Volatilité, Max Drawdown, Sharpe, Sortino, Corrélation BTC, Qualité des données), Score composite 0-100. | ✅ Validée |
| **Étape 4** | **Interface du Scanner** | Scanner frontend temps réel, tableaux triables, filtres de confiance, modales de décomposition du score. | ✅ Validée |
| **Étape 5** | **Moteur de Portefeuille Fictif** | Comptabilité stricte, gestion des allocations, slippage directionnel, frais taker/maker, stop-loss avec gap, conservation de l'audit trail lors du reset. | ✅ Validée |
| **Étape 6** | **Interface Portefeuille Frontend** | Dashboard de gestion de portefeuille virtuel (`/portfolio`, `/portfolio/trades`, `/portfolio/history`), métriques de P&L, modale de reset sécurisée. | ✅ Validée |
| **Étape 7** | **Moteur de Backtesting Historique** | Moteur événementiel pas-à-pas, timing anti-look-ahead strict ($\text{Signal à Close}[t] \to \text{Exécution à Open}[t+1]$), split Train/Validation/Test, benchmarks BTC et Equal-Weight, verrou HTTP 409. | ✅ Validée |
| **Étape 8** | **Interface Frontend de Backtesting** | Pages `/backtest`, `/backtest/runs`, `/backtest/runs/[id]`, formulaire de paramétrage avec conversions exactes, suivi asynchrone, graphiques multi-courbes SVG, journal des ordres et alertes. | ✅ Validée |
| **Étape 9** | **Mode Observation en Direct & Aide à la Décision** | Mode `OBSERVATION_PURE`, service isolé en lecture seule stricte sur le portefeuille, table dédiée `observation_snapshots` avec purge à 100 entrées, cooldown serveur 15s (HTTP 429), verrou concurrence (HTTP 409), page `/observation` avec signaux théoriques et décisions simulées. | ✅ Validée |
| **Étape 10** | **Strategy Lab & Recherche Quantitative** | 9 variantes déterministes, simulation pas-à-pas sur 3 575 bougies réelles SQLite Coinbase, parité parfaite Étape 7, sélection stricte sur Validation (Test scellé), traçabilité des frictions et Cost Drag, routes `/strategies`, `/strategies/compare`, `/strategies/sessions/[id]`. | ✅ Validée |
| **Étape 11** | **Paper Trading Automatisé en Direct** | Simulation en direct sur bougies UTC clôturées, boucle périodique contrôlée (`PaperScheduler`), machine à états 7 états, Kill Switch instantané prioritaire, double barrière d'idempotence, journal append-only `paper_execution_logs`, tableau de bord `/paper-trading`. | ✅ Validée |

---

## ⚡ 2. Paper Trading Automatisé en Direct (Étape 11 — Validée)

L'Étape 11 a été développée et validée selon 4 phases étanches :
- **Phase 1 — Fondations & Machine à États** : Modèle SQL `PaperExecutionLog`, contrainte unique d'idempotence `uq_paper_execution_cycle`, session d'audit isolée pour les rollbacks, machine à états formelle (`stopped`, `starting`, `running`, `stopping`, `emergency_stopped`, `degraded`, `error`), endpoints de contrôle `/status`, `/start`, `/stop`, `/emergency-stop`, `/run-once`, `/logs`.
- **Phase 2 — PaperCycleExecutor Manuel Déterministe** : Exécution atomique sous verrou exclusif, validation stricte des bougies clôturées en UTC (`ts + 86400000 <= now_ts_ms`), règle $\text{Close}[t] \to \text{Open}[t+1]$, stop-loss sur $\text{Low}[t]$ avec gestion de gap, contrôles d'invariance comptable réelle $\left|\text{Cash} + \sum \text{Positions} - \text{Total Value}\right| < 10^{-3}\text{ USDT}$, capture d'erreur d'intégrité SQL convertie en `already_processed`.
- **Phase 3A — PaperScheduler Backend Contrôlé** : Orchestrateur asynchrone singleton (`PaperScheduler`) avec tâche `asyncio.Task` unique, arrêt par défaut au reboot, intervalle borné (1h-168h), timeout par cycle borné (60s max), politique de retries limitée (3 max) avec bascule en `DEGRADED`, arrêt gracieux ordonné et Kill Switch immédiat.
- **Phase 3B — Interface Frontend `/paper-trading`** : Page Next.js 16 avec bannière permanente `SIMULATION FICTIVE — AUCUN ORDRE RÉEL`, modales de confirmation distinctes pour `Start` et `Run-Once`, Kill Switch permanent en rouge vif prioritaire, polling propre avec timer unique actif uniquement en `running`/`degraded` et détruit au démontage, journal d'audit append-only avec modale de détails.

---

## 🔬 3. Strategy Lab & Comparaison des Stratégies Quantitatives (Étape 10)

Le Strategy Lab fournit un banc d'essai scientifique complet pour tester et comparer des variantes déterministes sans modifier silencieusement la stratégie de référence.

### A. Caractéristiques & Rigueur Scientifique
- **Données 100 % Réelles** : Utilise exclusivement les 3 575 bougies journalières réelles en base (`sqlite_ohlcv_cache`). Zéro génération synthétique (`synthetic_data_used = false`).
- **Moteur Partagé & Parité Parfaite** : Moteur événementiel `cryptolab_event_driven_v1` partagé avec l'Étape 7 (écart nul `0.00 USDT` sur les 179 points d'equity et 31 trades de la baseline).
- **Séparation Temporelle Stricte** : Train (60 %) / Validation (20 %) / Test (20 % scellé pour out-of-sample unique).
- **Régime de Warm-up Obligatoire** : Les variantes nécessitant plus de données que l'historique disponible sont isolées et déclarées `NOT_COMPARABLE` sans score artificiel.
- **Archivage Transparent du Benchmark** : La table `strategy_comparison_sessions` stocke le benchmark BTC réel et le sert sous `benchmark_btc: BacktestMetricsResponse | null` (zéro valeur codée en dur).

---

## 🛡️ 4. Mode Observation en Direct (`OBSERVATION_PURE` — Étape 9)

- **Isolation du service** : `ObservationService` n'importe aucun module d'exécution ni de modification du portefeuille.
- **Invariance du portefeuille** : Les tables `portfolios`, `positions`, `trades` et `portfolio_snapshots` sont lues en lecture seule stricte.
- **Table dédiée `observation_snapshots`** : Seule cette table fait l'objet d'écritures avec purge automatique bornée à 100 entrées.
- **Cooldown serveur (15 secondes)** : Retourne `HTTP 429 Too Many Requests` avec `retry_after_seconds`.
- **Verrou de concurrence (HTTP 409)** : Protégé par `asyncio.Lock`.

---

## 🔒 5. Absence Totale de Trading Réel & Sécurité Maximale

- Le système ne stocke, ne sollicite et ne manipule **aucune clé API privée**, aucun secret d'authentification, ni aucune phrase de récupération (seed phrase).
- **Aucun appel à `create_order()` réel, `withdraw()` ou transfert de fonds** n'existe dans le codebase.
- Aucun effet de levier et aucune position short ne sont autorisés.
- Aucun modèle de langage (LLM) n'intervient dans les calculs mathématiques de scoring, de backtest ou de rééquilibrage.
- Mode de fonctionnement 100 % éducatif avec argent fictif.

---

## 🧪 6. Métriques de Couverture de Tests

- **Pytest Backend** : `190 / 190 tests passés` (100 %)
  - 145 tests existants (Étapes 1 à 10)
  - 15 tests Phase 1 (Fondations & machine à états)
  - 10 tests Phase 2 (PaperCycleExecutor manuel & intégrité)
  - 20 tests Phase 3A (PaperScheduler & orchestration asynchrone)
- **Vitest Frontend** : `118 / 118 tests passés` (19 suites de tests, 100 %)
- **Next.js 16 Build** : Compilé avec succès en mode production (0 erreur TypeScript, 0 warning)
- **Ruff Linter** : 0 erreur, 0 avertissement
