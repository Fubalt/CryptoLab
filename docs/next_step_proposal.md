# 🔮 Proposition d'Architecture — Étape 11 : Paper Trading Automatisé en Direct & Journal d'Exécution Simulé

---

## 📌 1. Numéro et Nom de l'Étape Proposée

**Étape 11 : Paper Trading Automatisé en Direct (Simulation Autonome & Journal d'Exécution)**

---

## 🎯 2. Objectif Principal

Automatiser la boucle complète de **simulation paper trading en direct** à intervalles réguliers configurables (ex: quotidien à 00:05 UTC ou horaire) :
1. Téléchargement automatique des dernières bougies OHLCV publiques clôturées sur Coinbase.
2. Calcul du scoring de l'univers et détection des signaux d'allocation de la stratégie sélectionnée (sans modifier la baseline).
3. Exécution simulée autonome des ordres d'achat / vente sur le portefeuille fictif (`portfolios`, `positions`, `trades`) avec prise en compte stricte des frictions (frais taker/maker, slippage, stop-loss).
4. Horodatage, archivage des logs d'exécution simulée et notifications locales dans l'interface sans intervention humaine requise à chaque étape.

---

## 📂 3. Fichiers Potentiellement Concernés

### Backend :
- `backend/app/services/paper_runner.py` *(Nouveau)* : Planificateur asynchrone (Scheduler / APScheduler ou boucle asyncio supervisée) pour exécuter la routine de simulation périodique.
- `backend/app/models/paper_execution_log.py` *(Nouveau)* : Table d'audit des cycles d'exécution automatique (statut, signaux détectés, ordres simulés exécutés, erreurs réseau).
- `backend/app/routers/paper_trading.py` *(Nouveau / Extension)* : Endpoints de contrôle du scheduler (démarrer, stopper, statut, logs d'exécution).
- `backend/app/config.py` : Paramètres de planification (`PAPER_TRADING_INTERVAL_HOURS`, `AUTO_EXECUTION_ENABLED`).
- `backend/tests/test_paper_runner.py` *(Nouveau)* : Tests unitaires et d'intégration du scheduler et de la comptabilité autonome.

### Frontend :
- `frontend/src/app/paper-trading/page.tsx` *(Nouveau)* : Tableau de bord de contrôle de l'automatisation simulée (statut actif/veille, compte à rebours avant prochain cycle, journal temps réel des ordres simulés).
- `frontend/src/components/paper/` *(Nouveaux composants)* : Widget de contrôle on/off, flux d'activité des exécutions simulées, indicateurs de santé.
- `frontend/src/types/paper.ts` *(Nouveau)* : Types TypeScript pour les logs et statuts du scheduler.

---

## 🔗 4. Dépendances avec les Étapes Précédentes

- **Étape 2 (Données de marché)** : Utilise `MarketDataService` pour synchroniser les bougies réelles.
- **Étape 3 & 4 (Scoring)** : Utilise `analyze_asset` et `compute_asset_score`.
- **Étape 5 & 6 (Portefeuille)** : Met à jour `Portfolio`, `Position`, `Trade` et `PortfolioSnapshot` via `simulate_buy_order` et `simulate_sell_order`.
- **Étape 7 & 10 (Moteur de stratégie)** : Utilise les règles déterministes d'allocation sélectionnées (timing strict $\text{Signal Close}[t] \to \text{Exécution Open}[t+1]$).
- **Étape 9 (Observation)** : Le mode `OBSERVATION_PURE` reste strictement isolé et passif, tandis que l'Étape 11 opère la mise à jour du portefeuille fictif.

---

## ⚠️ 5. Risques Identifiés

1. **Concurrence & Verrous DB** : Risque de conflit d'écriture SQLite si un rééquilibrage automatique s'exécute pendant qu'un utilisateur consulte ou réinitialise manuellement son portefeuille $\implies$ *Solution : Verrou global `asyncio.Lock` et transactions ACID courtes.*
2. **Interruptions & Gaps Réseau** : Panne d'API publique Coinbase ou perte de connexion lors d'un cycle $\implies$ *Solution : Mécanisme de retry exponentiel, passage en statut `DEGRADED`, zéro ordre inventé.*
3. **Dérive du Portefeuille Fictif** : Accumulation de petites erreurs d'arrondi sur les fractions d'actifs $\implies$ *Solution : Rapprochement périodique `total_value == cash + sum(qty * price)` avec assertion de cohérence.*

---

## 🧪 6. Tests Nécessaires

- `test_paper_runner_executes_cycle_deterministically` : Vérifie l'enchaînement complet d'un cycle (fetch $\to$ score $\to$ orders $\to$ portfolio update).
- `test_paper_runner_respects_lock_and_concurrency` : Vérifie l'étanchéité face aux accès concurrents.
- `test_paper_runner_network_failure_handling` : Simule une panne réseau et vérifie l'absence de transaction corrompue.
- `test_paper_runner_accounting_invariance` : Vérifie la stricte conservation du capital fictif (aucun cash créé ex-nihilo).
- `test_paper_scheduler_start_stop_status` : Teste les commandes de démarrage et d'arrêt de la boucle.

---

## 🚫 7. Éléments Strictement Hors Périmètre

- ❌ **Aucun ordre réel** : Aucun appel vers les endpoints privés de Coinbase (`create_order`, `withdraw`, etc.).
- ❌ **Aucune clé API privée** : L'application n'utilise que des flux de données publics.
- ❌ **Aucun transfert de fonds** : Simulation 100 % fictive en paper trading.
- ❌ **Aucun LLM dans la boucle de décision** : Les allocations restent 100 % déterministes et mathématiques.
- ❌ **Aucun effet de levier / marge** : Uniquement des positions Spot longues.
