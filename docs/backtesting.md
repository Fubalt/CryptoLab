# Guide et Spécifications du Moteur de Backtesting Historique

⚠️ **Environnement éducatif et expérimental — Argent fictif uniquement — Aucun ordre réel — Aucune clé privée.**

---

## 1. Principes Fondamentaux et Philosophie

Le moteur de backtesting de **CryptoLab** a pour objectif d'évaluer la stratégie quantitative de sélection et d'allocation d'actifs sur des séries temporelles historiques réelles de Coinbase, en respectant une rigueur méthodologique absolue :
1. **Zéro Look-Ahead Bias** : Toute décision prise à l'instant $t$ n'a strictement accès qu'aux données antérieures ou égales à $t$.
2. **Exécution Décalée Anti-Biais** : Les signaux calculés à la clôture du jour $t$ ($\text{close}[t]$) sont **strictement exécutés à l'ouverture du jour suivant $t+1$** ($\text{open}[t+1]$).
3. **Frais & Slippage Réalistes** : Chaque transaction intègre les frais de plateforme (Taker $0.60\%$ par défaut) et un slippage directionnel ($0.20\%$).
4. **Transparence sur le Biais du Survivant** : Déclaration explicite du mode d'univers (`survivor_only` vs `point_in_time`).
5. **Aucun LLM / IA dans la décision** : Moteur algorithmique déterministe, reproductible et mathématiquement vérifiable.

---

## 2. Séquence Quotidienne Événementielle (Day-by-Day Loop)

Pour chaque jour $t$ de la simulation (du jour $T_0$ à $T_{\text{end}}$) :

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 1. DÉBUT DE JOURNÉE (t) : EXÉCUTION DES ORDRES PLANIFIÉS LA VEILLE (t-1)     │
│    • Prix de référence = open[t]                                            │
│    • Achat : P_exec = open[t] × (1 + slippage) | Débit Cash = Brut + Frais   │
│    • Vente : P_exec = open[t] × (1 - slippage) | Crédit Cash = Brut - Frais  │
│    • Horodatage : signal_timestamp = t-1, execution_timestamp = t           │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 2. INTRAJOURNALIER (t) : CONTRÔLE CONSERVATEUR DU STOP-LOSS                 │
│    • Déclencheur : Si low[t] ≤ P_entry × (1 - stop_loss_pct)                │
│    • Exécution conservatrice :                                              │
│      - Si open[t] ≤ P_stop (gap d'ouverture) : P_exec = open[t] × (1 - slip) │
│      - Sinon (franchissement intrajournalier) : P_exec = P_stop × (1 - slip)│
│    • Liquidation immédiate de la position (is_closed = True, reason="stop") │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 3. CLÔTURE DU JOUR (t) : VALORISATION DU PORTEFEUILLE (MARK PRICE)           │
│    • Invariance comptable : TotalValue_t = Cash_t + Σ (Qty_i × close_i[t])  │
│    • Enregistrement du snapshot quotidien dans BacktestDailyEquity           │
│    • Calcul du rendement journalier : R_t = (TotalValue_t / TotalValue_t-1)-1│
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 4. GÉNÉRATION DES SIGNAUX QUANTITATIFS (t)                                   │
│    • Données disponibles : Séries clôturées sur la fenêtre [t - 180d, t]     │
│    • Calcul des 12 métriques clôturées et du score composite explicable     │
│    • Sélection des N ≤ max_positions meilleurs actifs admissibles           │
│    • Filtre anti-corrélation par paires (ρ ≥ 0.85)                           │
│    • Calcul des poids cibles (redistribution itérative plafonnée à 25%)      │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 5. PLANIFICATION DES ORDRES POUR LE LENDEMAIN (t+1)                          │
│    • Calcul des deltas d'allocation vs positions actuelles                   │
│    • Vente des actifs exclus / Achat ou allègement si dérive ≥ seuil         │
│    • Les ordres sont mis en file d'attente pour exécution à open[t+1]        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Stop-Loss et Limites des Données EOD

### 3.1. Limite Documentée des Bougies Journalières
Une bougie quotidienne standard fournit 4 valeurs $(\text{Open}, \text{High}, \text{Low}, \text{Close})$ mais **ne documente pas l'ordre chronologique intrajournalier** (ex: le High a-t-il précédé le Low ?).

### 3.2. Ordre Temporel Strict des Événements & Stop-Loss
1. **Positions Préexistantes** : Une position déjà détenue avant le début de la bougie $t$ peut déclencher un stop avec $\text{low}[t]$.
2. **Positions Ouvertes le Jour Même** : Une position créée à l'ouverture de $t$ ($\text{open}[t]$) ne peut pas déclencher un stop avec un $\text{low}[t]$ antérieur à son exécution. Elle ne sera soumise au stop qu'à partir de la bougie suivante $t+1$ (ou si $\text{low}[t]$ est vérifié après l'exécution d'ouverture).
3. **Traçabilité Obligatoire des Trades** : Chaque trade enregistré dans le journal d'audit contient obligatoirement :
   - `signal_timestamp` : Clôture $t$ où le signal a été généré
   - `signal_price` : Cours $\text{close}[t]$
   - `execution_timestamp` : Date $t+1$ où l'ordre a été exécuté
   - `execution_reference_price` : Cours de référence $\text{open}[t+1]$
   - `execution_price` : Cours exécuté avec slippage $\text{open}[t+1] \times (1 \pm \text{slippage})$
   - `position_open_timestamp` : Date d'ouverture initiale de la position

### 3.3. Convention Conservatrice de Prix de Sortie
Pour éviter toute complaisance ou résultat irréaliste :
1. Si $\text{Low}[t]$ franchit le stop ($P_{\text{stop}} = P_{\text{entry}} \times (1 - \text{stop\_loss\_pct})$) pour une position active :
   - Si $\text{Open}[t] \le P_{\text{stop}}$ (gap baissier dès l'ouverture) : le prix d'exécution est $\text{Open}[t] \times (1 - \text{slippage})$ (aucun cours magique garanti).
   - Sinon : le prix d'exécution est le niveau théorique $P_{\text{stop}} \times (1 - \text{slippage})$.
2. Une position liquidée sur stop-loss est immédiatement fermée et ne peut plus générer d'autres pertes sur la journée.

---

## 4. Transparence et Biais du Survivant (Survivorship Bias)

- **Avertissement Systématique** : Si l'univers de backtest repose sur les marchés actuellement disponibles sur Coinbase sans historique des tokens délistés, le rapport indique obligatoirement :
  > `universe_mode: "survivor_only"`  
  > `survivorship_warning: "Attention : Ce backtest a été exécuté sur des actifs cotés aujourd'hui sur l'exchange. Les actifs radiés ou défaillants dans le passé ne sont pas inclus, ce qui constitue un biais du survivant à prendre en compte."`
- **Gestion des Actifs Délistés en cours de route** : Si un actif cesse de coter pendant la simulation, sa position est liquidée au dernier cours de clôture disponible avec le motif `"delisted_liquidation"`.

---

## 5. Découpage Temporel d'Évaluation (Train / Dev / Test)

Le moteur permet d'évaluer la stratégie sur 3 sous-périodes chronologiques étanches :
- **In-Sample (Train)** : Période historique de référence (ex: 60%).
- **Validation (Dev)** : Période intermédiaire pour évaluer la stabilité des paramètres (ex: 20%).
- **Out-of-Sample (Test)** : Période récente aveugle pour observer le comportement hors-échantillon (ex: 20%).
- **Contrainte** : Aucun réajustement ou optimisation automatique n'est toléré sur la période Test.

---

## 6. Métriques de Performance et Ratios Financiers

| Métrique | Formule / Définition | Traitement des cas limites |
|---|---|---|
| **Rendement Total** | $(\text{Total}_{\text{final}} / \text{Total}_{\text{initial}}) - 1$ | Borné à $-100\%$ en cas de ruine |
| **CAGR** | $(1 + R_{\text{total}})^{365 / D} - 1$ | $-100\%$ si capital final $\le 0$ |
| **Volatilité Annualisée** | $\sigma(R_{\text{daily}}) \times \sqrt{365}$ | $0.0$ si rendements constants |
| **Max Drawdown (MDD)** | $\max_t [(\text{Peak}_t - \text{Total}_t) / \text{Peak}_t]$ | $0.0$ si portefeuille toujours croissant |
| **Sharpe Ratio** | $\text{CAGR} / \sigma_{\text{ann}}$ ($R_f = 0\%$) | $0.0$ si $\sigma_{\text{ann}} = 0$ |
| **Sortino Ratio** | $\text{CAGR} / (\sigma_{\text{downside}} \times \sqrt{365})$ | $0.0$ si $\sigma_{\text{downside}} = 0$ |
| **Calmar Ratio** | $\text{CAGR} / \text{MDD}$ | $0.0$ si $\text{MDD} = 0$ |
| **Win Rate** | Nb trades gagnants / Nb total trades clôturés | $0.0$ si aucun trade fermé |
| **Profit Factor** | $\sum \text{Gains} / \sum |\text{Pertes}|$ | $\infty$ (affiché $99.9$) si aucune perte |

---

## 7. Benchmarks de Comparaison

Chaque simulation compare la stratégie à deux étalons soumis aux mêmes contraintes :
1. **Buy & Hold BTC** : Achat $100\%$ BTC à $\text{open}[T_0]$ (avec frais et slippage), conservé jusqu'à $T_{\text{end}}$.
2. **Equal-Weight 1/N** : Répartition équipondérée entre tous les actifs admissibles à chaque date de rééquilibrage, exécutée à $\text{open}[t+1]$ avec frais et slippage.
