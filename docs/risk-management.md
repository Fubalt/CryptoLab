# Gestion du Risque & Modélisation des Ordres — CryptoLab

> [!IMPORTANT]
> **Avertissement Pédagogique** :
> CryptoLab est une plateforme de simulation et d'apprentissage (Paper Trading). Toutes les opérations utilisent de l'argent fictif. Aucun ordre réel n'est passé et aucune garantie de gain ou de protection intégrale contre les pertes ne peut être offerte.

---

## 1. Principes Fondamentaux de Sécurité

1. **Marché Spot Uniquement** : Aucun effet de levier (leverage = 1.0x), aucune vente à découvert (Short interdit).
2. **Absence de Solde Négatif** : Le solde en cash liquide ne peut jamais devenir négatif ($\text{Cash} \ge 0$). Tout ordre d'achat dont le montant total (coût + frais) dépasse le cash disponible est rejeté.
3. **Absence de Vente Excédentaire** : Une position ne peut être vendue qu'à hauteur de la quantité effectivement détenue en portefeuille ($\text{Qty}_{\text{sell}} \le \text{Qty}_{\text{position}}$).

---

## 2. Modélisation des Frais & Slippage

### 2.1. Frais de Transaction (Trading Fees)
Afin de refléter les coûts de transaction réels rencontrés sur les plateformes de trading spot de premier rang (ex: Coinbase Advanced, Kraken), CryptoLab intègre un modèle de frais transparent :

- **Taker Fee (Par défaut)** : **`0.60%`** ($0.0060$). Utilisé par défaut dans les simulations pour adopter une posture conservatrice réaliste pour un investisseur de détail (Retail Tier).
- **Maker Fee** : **`0.40%`** ($0.0040$). Configurable si l'on simule des ordres passés au carnet d'ordres sans prise immédiate de liquidité.
- **Mode Actif** : `execution_fee_mode` (`"taker"` ou `"maker"`).

> [!NOTE]
> **Variation selon les plateformes et volumes** : Les frais réels dépendent du palier de volume mensuel de l'utilisateur, des paires de devises négociées et des programmes promotionnels de chaque exchange.

### 2.2. Modélisation Directionnelle du Slippage
Le slippage représente l'écart entre le prix de référence du marché ($P_{\text{ref}}$) et le prix d'exécution moyen effectif ($P_{\text{exec}}$) dû à la profondeur du carnet d'ordres :

- **À l'Achat** : L'impact de prix augmente le coût d'acquisition :
  $$P_{\text{exec}} = P_{\text{ref}} \times (1 + \text{slippage\_pct})$$
- **À la Vente** : L'impact de prix diminue les revenus de cession :
  $$P_{\text{exec}} = P_{\text{ref}} \times (1 - \text{slippage\_pct})$$
- **Coût de Slippage en USDT** :
  $$\text{Slippage}_{\text{USDT}} = |P_{\text{exec}} - P_{\text{ref}}| \times \text{Quantité}$$

Le slippage est calculé et journalisé séparément des frais pour garantir l'absence de double-comptage.

---

## 3. Invariance Comptable & Formules d'Exécution

### 3.1. Ordre d'Achat (Buy)
1. **Prix de référence** : $P_{\text{ref}} = P_{\text{close}}$ (dernière clôture journalière validée)
2. **Prix exécuté** : $P_{\text{exec}} = P_{\text{ref}} \times (1 + \text{slippage\_pct})$
3. **Coût brut** : $\text{GrossCost} = \text{Quantity} \times P_{\text{exec}}$
4. **Frais** : $\text{Fee}_{\text{USDT}} = \text{GrossCost} \times \text{active\_fee\_pct}$
5. **Débit net du Cash** : $\text{TotalDebit} = \text{GrossCost} + \text{Fee}_{\text{USDT}}$

### 3.2. Ordre de Vente (Sell)
1. **Prix de référence** : $P_{\text{ref}} = P_{\text{close}}$
2. **Prix exécuté** : $P_{\text{exec}} = P_{\text{ref}} \times (1 - \text{slippage\_pct})$
3. **Recette brute** : $\text{GrossProceeds} = \text{Quantity} \times P_{\text{exec}}$
4. **Frais** : $\text{Fee}_{\text{USDT}} = \text{GrossProceeds} \times \text{active\_fee\_pct}$
5. **Crédit net du Cash** : $\text{TotalCredit} = \text{GrossProceeds} - \text{Fee}_{\text{USDT}}$

### 3.3. Invariance de Valorisation
$$\text{Valeur Totale}_t = \text{Cash}_t + \sum_{i=1}^n (\text{Quantité}_{i,t} \times P_{i,\text{close}})$$

---

## 4. Règles de Contrôle du Risque

### 4.1. Réserve de Liquidités (Cash Reserve)
- Un minimum de **$10\%$** de la valeur totale du portefeuille est conservé en liquidités USDT non investies à tout moment pour absorber les variations de marché et les frais de rééquilibrage.

### 4.2. Plafond de Concentration par Actif
- Aucune position individuelle ne peut excéder **$25\%$** de la valeur du portefeuille lors de l'allocation initiale ou du rééquilibrage.
- Le capital restant après saturation des plafonds est conservé en cash disponible.

### 4.3. Mécanisme de Stop-Loss Quotidien
- **Seuil par défaut** : **$-15\%$** de perte latente par rapport au prix moyen d'entrée ($\text{avg\_entry\_price}$).
- **Évaluation** : Effectuée uniquement sur les bougies journalières clôturées afin d'éviter les bruits intra-journaliers.
- **Exécution en cas de Gap Baissier** : Si une cryptomonnaie chute de $-25\%$ en une journée (ouverture/clôture bien en dessous du seuil de $-15\%$), l'ordre simulé de vente d'urgence est exécuté au **prix de clôture réel constaté** (avec slippage de vente). Le stop-loss ne constitue jamais une garantie d'exécution à un prix exact.
- **Raison d'audit** : Libellé enregistré dans l'historique : `"stop_loss"`.

---

## 5. Diversification et Gestion de la Corrélation

- Le système calcule la corrélation de Pearson ($\rho$) sur les rendements journaliers des 30 derniers jours.
- Si deux actifs candidats à l'achat présentent une corrélation forte ($\rho \ge 0.85$), le moteur sélectionne l'actif possédant le meilleur ratio rendement/risque ajusté (score, liquidité et niveau de confiance) et écarte le second en enregistrant la raison d'exclusion dans le journal d'audit (`metadata_json`).

---

## 6. Règles Spécifiques au Backtesting Historique

1. **Timing Anti-Look-Ahead** : Tout signal calculé à la clôture du jour $t$ est **exécuté au cours d'ouverture du jour suivant $t+1$ ($\text{open}[t+1]$)**. Le prix de référence de l'exécution est donc $\text{open}[t+1]$ majoré/minoré du slippage directionnel.
2. **Stop-Loss sur Données EOD** : Si le $\text{low}[t]$ franchit le niveau de stop ($P_{\text{stop}} = P_{\text{entry}} \times (1 - \text{stop\_loss\_pct})$) :
   - Si $\text{open}[t] \le P_{\text{stop}}$ (gap baissier d'ouverture), exécution à $\text{open}[t] \times (1 - \text{slippage})$.
   - Sinon, exécution conservatrice à $P_{\text{stop}} \times (1 - \text{slippage})$.
   - En aucun cas le cours de clôture $\text{close}[t]$ n'est supposé être le prix d'arrêt intrajournalier exact.
