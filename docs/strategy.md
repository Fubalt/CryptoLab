# CryptoLab — Stratégie Quantitative et Scoring Explicable

> ⚠️ **Document de référence théorique et méthodologique.**  
> CryptoLab est un outil éducatif de paper trading. Aucune décision d'investissement réelle ne doit être prise sur la base de ces résultats.

---

## 1. Principes Fondamentaux

1. **Déterminisme absolu** : Aucun grand modèle de langage (LLM) ni boîte noire n'intervient dans le calcul des métriques ou des scores.
2. **Explicabilité totale** : Chaque note globale ($0 \to 100$) est décomposée en un dictionnaire exhaustif de récompenses (+) et de pénalités (-).
3. **Absence de look-ahead bias** : Seules les bougies journalières (`1d`) **clôturées** sont utilisées pour le calcul. La bougie en cours est systématiquement tronquée.
4. **Continuité crypto** : Les marchés crypto étant ouverts $24/7$, l'annualisation de la volatilité et des ratios utilise le facteur standard $\sqrt{365}$.

---

## 2. Formules Mathématiques des Métriques

### 2.1. Rendements Simples Discrets

Pour une période $k \in \{7, 30, 90, 180\}$ jours :
$$R_k = \frac{P_t - P_{t-k}}{P_{t-k}}$$
où $P_t$ est le dernier cours de clôture disponible et $P_{t-k}$ le cours de clôture $k$ jours auparavant.

### 2.2. Rendements Journaliers

$$r_i = \frac{P_i - P_{i-1}}{P_{i-1}} \quad \text{pour } i = 1, \dots, N$$

### 2.3. Volatilité Annualisée

L'écart-type d'échantillon des rendements journaliers sur une fenêtre de $N=30$ jours est donné par :
$$\sigma_{\text{daily}} = \sqrt{\frac{1}{N-1} \sum_{i=1}^N (r_i - \bar{r})^2}$$
La volatilité annualisée est :
$$\sigma_{\text{annualized}} = \sigma_{\text{daily}} \times \sqrt{365}$$

### 2.4. Ratio de Sharpe Annualisé

Avec un taux sans risque annuel $R_f = 0.0$ (standard pour les comparatifs crypto) et $r_f = R_f / 365 = 0.0$ :
$$\text{Sharpe} = \begin{cases} \frac{\bar{r} - r_f}{\sigma_{\text{daily}}} \times \sqrt{365} & \text{si } \sigma_{\text{daily}} > 10^{-8} \\ 0.0 & \text{si } \sigma_{\text{daily}} \le 10^{-8} \end{cases}$$

### 2.5. Ratio de Sortino Annualisé

Le ratio de Sortino pénalise uniquement la volatilité à la baisse (downside deviation) :
$$\delta_i = \min(0, r_i - r_f)$$
$$\sigma_{\text{downside}} = \sqrt{\frac{1}{N} \sum_{i=1}^N \delta_i^2}$$
$$\text{Sortino} = \begin{cases} \frac{\bar{r} - r_f}{\sigma_{\text{downside}}} \times \sqrt{365} & \text{si } \sigma_{\text{downside}} > 10^{-8} \\ 10.0 & \text{si } \sigma_{\text{downside}} \le 10^{-8} \text{ et } \bar{r} > 0 \\ 0.0 & \text{sinon} \end{cases}$$

### 2.6. Maximum Drawdown (MDD)

Le drawdown maximal représente la plus forte perte depuis un pic historique sur la série de prix :
$$\text{Peak}_t = \max_{0 \le s \le t} (P_s)$$
$$\text{DD}_t = \frac{\text{Peak}_t - P_t}{\text{Peak}_t} \ge 0$$
$$\text{MaxDrawdown} = \max_{0 \le t \le T} (\text{DD}_t) \in [0.0, 1.0]$$

### 2.7. Corrélation avec le Bitcoin

Pour les séries alignées des rendements journaliers de l'actif $r_A$ et du Bitcoin $r_{\text{BTC}}$ sur les 30 derniers jours communs :
$$\rho(A, \text{BTC}) = \frac{\text{Cov}(r_A, r_{\text{BTC}})}{\sigma_A \sigma_{\text{BTC}}} \in [-1.0, 1.0]$$
*(Si l'actif est le Bitcoin lui-même, $\rho = 1.0$).*

### 2.8. Score de Qualité des Données ($S_{\text{quality}} \in [0.0, 1.0]$)

$$S_{\text{quality}} = 0.4 \times S_{\text{length}} + 0.3 \times S_{\text{coherence}} + 0.3 \times S_{\text{gaps}}$$
- $S_{\text{length}} = \min(1.0, N / 30)$ (facteur de longueur d'historique).
- $S_{\text{coherence}}$ : proportion de bougies respectant strictement $O,H,L,C > 0, H \ge \max(O,C), L \le \min(O,C)$.
- $S_{\text{gaps}}$ : proportion d'intervalles journaliers réguliers (sans jours manquants).

---

## 3. Formule de Scoring Explicable ($0 \to 100$)

### 3.1. Justification du Score Neutre de 50.0

Le choix d'une base initiale de **50.0 points** (au lieu de 0) est un choix d'ingénierie financière délibéré pour les raisons suivantes :
1. **Symétrie Récompense / Risque** : Un score sur 100 débutant à 50 permet d'exprimer équitablement les récompenses de performance positive (jusqu'à $+50$ pts) et les pénalités de risque baissier ou de volatilité excessive (jusqu'à $-50$ pts).
2. **Interprétation Pédagogique Claire** :
   - **Score = 50.0** : Actif neutre, performance moyenne alignée sur le taux sans risque, volatilité standard, aucune pénalité ni surperformance notable.
   - **Score > 50.0** : Actif créateur de valeur ajustée du risque (Sharpe positif, Sortino robuste, liquidité solide).
   - **Score < 50.0** : Actif destructeur de valeur ou profil à risque excessif (fort drawdown, volatilité extrême, qualité de données médiocre).
3. **Démarcation nette avec les actifs exclus** : Un actif non éligible (moins de 7 jours d'historique) reçoit la note de **0.0**, ce qui le distingue immédiatement d'un actif neutre éligible (50.0).

$$\text{RawScore} = 50.0 + \sum \text{Récompenses} + \sum \text{Pénalités}$$
$$\text{FinalScore} = \text{round}(\text{clamp}(\text{RawScore}, 0.0, 100.0), 2)$$

### Tableau des Récompenses (+)

| Facteur | Formule | Maximum |
|---|---|---|
| **Ratio de Sharpe** | $\text{clamp}(\text{Sharpe} \times 10.0, 0, 25)$ | **+25 pts** |
| **Ratio de Sortino** | $\text{clamp}(\text{Sortino} \times 5.0, 0, 15)$ | **+15 pts** |
| **Momentum 30d** | $\text{clamp}(R_{30d} \times 50.0, 0, 10)$ | **+10 pts** |
| **Liquidité / Volume** | Palier volume quotidien moyen (100k $\to$ 2.5, 500k $\to$ 5.0, 1M $\to$ 7.5, 10M+ $\to$ 10.0) | **+10 pts** |

### Tableau des Pénalités (-)

| Facteur | Formule | Impact maximal |
|---|---|---|
| **Max Drawdown** | $-\text{clamp}(\text{MaxDrawdown} \times 50.0, 0, 25)$ | **-25 pts** |
| **Volatilité excessive** | $-\text{clamp}((\sigma_{\text{ann}} - 0.60) \times 20.0, 0, 15)$ si $\sigma_{\text{ann}} > 60\%$ | **-15 pts** |
| **Qualité des données** | $-\text{clamp}((1.0 - S_{\text{quality}}) \times 15.0, 0, 10)$ | **-10 pts** |
| **Corrélation BTC élevée** | $-\text{clamp}((\rho - 0.85) \times 30.0, 0, 5)$ si $\rho > 0.85$ et non-BTC | **-5 pts** |

---

## 4. Traitement des Cas Limites et Données Manquantes

1. **Historique $< 7$ jours** : Actif marqué `is_eligible = False`, métriques à `None`, score fixé à `0.0`.
2. **Volatilité nulle ($\sigma_{\text{daily}} = 0$)** : Sharpe et Sortino retournent `0.0` sans provoquer de `ZeroDivisionError`.
3. **Absence de rendements négatifs** : Le ratio de Sortino retourne une valeur plafonnée à `10.0` si le rendement moyen est positif.
4. **Pas de bougies synthétisées** : Les calculs s'effectuent strictement sur les données historiques réelles sans extrapolation artificielle.

---

## 5. Architecture de Persistance et Gestion de l'Historique

- **Table `asset_metrics`** : Maintient le dernier instantané calculé pour chaque paire `(symbol, exchange_id)` via une contrainte d'unicité et une opération `ON CONFLICT DO UPDATE` (upsert). Le champ `computed_at` horodate chaque mise à jour.
- **Historisation pour le Backtesting** : L'historique complet n'est pas dupliqué dans `asset_metrics`, mais est reconstruit à la volée de façon déterministe à partir de la table `ohlcv_cache` (qui stocke l'historique complet des bougies journalières datées). Cela garantit l'idempotence, la légèreté de la base SQLite et la cohérence mathématique temporelle.

---

## 6. Niveau de Confiance du Score (`score_confidence`) et Avertissements

Afin de garantir une transparence totale envers les utilisateurs et éviter les faux signaux sur des actifs récemment listés ou à données dégradées, chaque score est qualifié par un niveau de confiance déterministe :

| Niveau | Critères d'Attribution | Signification & Affichage UI |
|---|---|---|
| **`low`** | Historique $< 30$ jours **OU** $S_{\text{quality}} < 0.80$ | ⚠️ **Confiance Faible** : L'actif reste visible dans le classement, mais un badge d'alerte visible indique que les métriques sont partielles et qu'il ne s'agit pas d'une opportunité statistiquement fiable. |
| **`medium`** | Historique $\ge 30$ jours et $S_{\text{quality}} \ge 0.80$, mais $< 180$ jours (ou $S_{\text{quality}} < 0.95$) | ℹ️ **Confiance Modérée** : Historique suffisant pour les métriques de base (Sharpe 30d), mais partiel sur le long terme. |
| **`high`** | Historique $\ge 180$ jours **ET** $S_{\text{quality}} \ge 0.95$ | ✅ **Confiance Élevée** : Données complètes, continues et cohérentes sur l'ensemble des horizons temporels (7d à 180d). |

---

## 7. Stratégie de Sélection et Algorithme d'Allocation de Portefeuille

### 7.1. Critères Déterministes de Sélection
1. **Éligibilité stricte** : $\text{is\_eligible} == \text{True}$ (au moins 7 jours de chandeliers réels).
2. **Filtrage par niveau de confiance** : Seuls les actifs avec un niveau `medium` ou `high` sont éligibles à l'achat par défaut. Les actifs `low confidence` sont exclus de toute nouvelle allocation.
3. **Seuil de Score Minimal** : $\text{Score} \ge 60.0 / 100$.
4. **Filtre Anti-Corrélation par Paires** : Si deux candidats affichent une corrélation de Pearson $\rho \ge 0.85$, seul celui doté du meilleur score composite de qualité/risque est retenu.
5. **Nombre maximal de positions** : Limité à $N = 5$ actifs (configurable de 1 à 10).

### 7.2. Algorithme de Redistribution Itérative des Poids
Le portefeuille alloue un budget maximal de $90\%$ de sa valeur totale, conservant au moins $10\%$ en réserve de liquidités ($\text{CashReservePct} = 0.10$). Le plafond par actif est fixé à $25\%$ ($\text{MaxWeightPct} = 0.25$).

1. **Calcul du poids brut initial** proportionnel à la surperformance au-dessus de la note neutre (50) :
   $$w_i^{(0)} = \frac{\text{Score}_i - 50}{\sum_{j=1}^k (\text{Score}_j - 50)} \times (1 - \text{CashReservePct})$$
2. **Plafonnement et Redistribution Itérative** :
   - Tout actif dont $w_i > 25\%$ est plafonné à $25\%$.
   - L'excédent de poids est redistribué proportionnellement parmi les actifs non encore plafonnés ($w_j < 25\%$).
   - Le processus est réitéré jusqu'à ce qu'aucun actif ne dépasse $25\%$.
3. **Conservation du solde non alloué** :
   - Si le nombre d'actifs sélectionnés est faible (ex: 2 actifs à $25\% = 50\%$), le reste ($50\%$) reste **intégralement sous forme de cash liquide** sans dépasser le plafond de $25\%$.
