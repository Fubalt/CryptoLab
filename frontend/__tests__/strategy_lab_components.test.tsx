import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MetricValue } from '@/components/strategies/MetricValue';
import { StrategyVerdictBadge } from '@/components/strategies/StrategyVerdictBadge';
import { StrategyCatalogCard } from '@/components/strategies/StrategyCatalogCard';
import { StrategyComparisonForm } from '@/components/strategies/StrategyComparisonForm';
import { StrategyComparisonTable } from '@/components/strategies/StrategyComparisonTable';
import { StrategyMethodologyAlerts } from '@/components/strategies/StrategyMethodologyAlerts';
import { StrategyVariantInfo, StrategyComparisonItem, StrategyComparisonResponse } from '@/types/strategy_lab';

describe('Strategy Lab Frontend Components', () => {
  // 1. MetricValue Component
  describe('MetricValue', () => {
    it('formate correctement un pourcentage décimal en affichage français', () => {
      render(<MetricValue value={0.006} type="percent" digits={2} />);
      expect(screen.getByText('0,60 %')).toBeDefined();
    });

    it('gère explicitement les valeurs null, undefined et NaN avec un tiret —', () => {
      const { rerender } = render(<MetricValue value={null} />);
      expect(screen.getByText('—')).toBeDefined();

      rerender(<MetricValue value={undefined} />);
      expect(screen.getByText('—')).toBeDefined();

      rerender(<MetricValue value={NaN} />);
      expect(screen.getByText('—')).toBeDefined();
    });

    it('affiche le signe positif avec showSign', () => {
      render(<MetricValue value={0.05} type="percent" showSign digits={1} />);
      expect(screen.getByText('+5,0 %')).toBeDefined();
    });
  });

  // 2. StrategyVerdictBadge Component
  describe('StrategyVerdictBadge', () => {
    it('rend correctement les statuts scientifiques', () => {
      const { rerender } = render(<StrategyVerdictBadge verdict="not_comparable" />);
      expect(screen.getByText('NOT COMPARABLE')).toBeDefined();

      rerender(<StrategyVerdictBadge verdict="rejected" />);
      expect(screen.getByText('REJECTED')).toBeDefined();

      rerender(<StrategyVerdictBadge verdict="promising_on_validation" />);
      expect(screen.getByText('PROMISING (VALIDATION)')).toBeDefined();

      rerender(<StrategyVerdictBadge verdict="robust_candidate" />);
      expect(screen.getByText('ROBUST CANDIDATE')).toBeDefined();
    });
  });

  // 3. StrategyCatalogCard Component
  describe('StrategyCatalogCard', () => {
    const mockVariant: StrategyVariantInfo = {
      variant_id: 'regime_sma50_100_cash',
      family: 'btc_regime_filter',
      name: 'Régime BTC SMA 50 (100% Cash)',
      description: 'Bascule à 100% cash sous la SMA 50.',
      warmup_days_required: 50,
      params: { sma_period: 50, fallback: '100_cash' },
    };

    it('affiche le nom, la description, les paramètres et le warm-up', () => {
      render(<StrategyCatalogCard variant={mockVariant} />);
      expect(screen.getByText('Régime BTC SMA 50 (100% Cash)')).toBeDefined();
      expect(screen.getByText('Bascule à 100% cash sous la SMA 50.')).toBeDefined();
      expect(screen.getByText('50 j')).toBeDefined();
      expect(screen.getByText('sma_period:')).toBeDefined();
    });
  });

  // 4. StrategyComparisonForm Component
  describe('StrategyComparisonForm', () => {
    it('convertit les pourcentages affichés en décimaux API et empêche la double soumission', () => {
      const handleSubmit = vi.fn();
      render(<StrategyComparisonForm onSubmit={handleSubmit} isLoading={false} />);

      const submitBtn = screen.getByRole('button', { name: /Lancer la Comparaison/i });
      fireEvent.click(submitBtn);

      expect(handleSubmit).toHaveBeenCalledTimes(1);
      const payload = handleSubmit.mock.calls[0][0];

      // Vérification des conversions : 0.60% -> 0.006, 0.40% -> 0.004, 0.20% -> 0.002
      expect(payload.taker_fee_pct).toBeCloseTo(0.006, 4);
      expect(payload.maker_fee_pct).toBeCloseTo(0.004, 4);
      expect(payload.slippage_pct).toBeCloseTo(0.002, 4);
      expect(payload.train_split_pct).toBeCloseTo(0.60, 2);
      expect(payload.val_split_pct).toBeCloseTo(0.20, 2);
    });

    it('désactive le bouton et affiche le spinner pendant le chargement', () => {
      const handleSubmit = vi.fn();
      render(<StrategyComparisonForm onSubmit={handleSubmit} isLoading={true} />);

      const btn = screen.getByRole('button');
      expect(btn).toHaveProperty('disabled', true);
      expect(screen.getByText(/Simulation en cours.../i)).toBeDefined();
    });
  });

  // 5. StrategyComparisonTable Component
  describe('StrategyComparisonTable', () => {
    const mockVariants: StrategyComparisonItem[] = [
      {
        variant_id: 'baseline_momentum',
        family: 'baseline',
        name: 'Stratégie de Référence (Baseline)',
        is_baseline: true,
        warmup_days: 30,
        comparison_eligibility: true,
        evaluated_days_by_split: { train: 77, validation: 35, test: 37 },
        not_comparable_splits: [],
        params: {},
        metrics_total: {
          net_return: -0.0345,
          gross_return: 0.012,
          max_drawdown: 0.2534,
        },
        turnover_annualized: 4.2,
        cost_drag_pct: 0.0466,
        outperformed_btc_train: false,
        outperformed_btc_val: false,
        outperformed_btc_test: false,
        multi_criteria_score: -1.13,
        multi_criteria_rank: 2,
        selection_verdict: 'rejected',
        failure_reasons: [],
      },
      {
        variant_id: 'regime_sma200_100_cash',
        family: 'btc_regime_filter',
        name: 'Régime BTC SMA 200',
        is_baseline: false,
        warmup_days: 200,
        comparison_eligibility: false,
        not_comparable_reason: 'Warm-up insuffisant',
        evaluated_days_by_split: { train: 0, validation: 0, test: 0 },
        not_comparable_splits: ['train', 'validation', 'test'],
        params: {},
        metrics_total: null,
        turnover_annualized: 0,
        cost_drag_pct: 0,
        outperformed_btc_train: false,
        outperformed_btc_val: false,
        outperformed_btc_test: false,
        multi_criteria_score: null,
        multi_criteria_rank: null,
        selection_verdict: 'not_comparable',
        failure_reasons: ['Warm-up insuffisant'],
      },
    ];

    it('identifie clairement la baseline et isole la variante not_comparable en fin de classement', () => {
      render(
        <StrategyComparisonTable
          variants={mockVariants}
          benchmarkBtc={{ net_return: 0.0126, max_drawdown: 0.20 }}
        />
      );

      expect(screen.getByText('BASELINE')).toBeDefined();
      expect(screen.getByText('Benchmark BTC Buy & Hold')).toBeDefined();
      expect(screen.getByText('NOT COMPARABLE')).toBeDefined();
      expect(screen.getByText('Exclue')).toBeDefined();
    });

    it('gère l absence de benchmark archivé sans valeur en dur', () => {
      render(<StrategyComparisonTable variants={mockVariants} benchmarkBtc={null} />);
      expect(screen.getByText('NON ARCHIVÉ')).toBeDefined();
    });

    it('neutralise les scores, rangs et verdicts si syntheticDataUsed est true', () => {
      render(
        <StrategyComparisonTable
          variants={mockVariants}
          benchmarkBtc={{ net_return: 0.0126 }}
          syntheticDataUsed={true}
        />
      );

      expect(screen.getAllByText('NON EXPLOITABLE (SYNTHÉTIQUE)')[0]).toBeDefined();
    });
  });

  // 6. StrategyMethodologyAlerts Component
  describe('StrategyMethodologyAlerts', () => {
    const mockResponse: StrategyComparisonResponse = {
      session_id: 1,
      evaluated_at_utc: '2026-08-20T12:00:00Z',
      data_source: 'sqlite_ohlcv_cache',
      synthetic_data_used: false,
      candles_used: 3575,
      symbols_used: ['BTC/USDT', 'ETH/USDT'],
      data_start: '2026-02-22',
      data_end: '2026-08-19',
      execution_engine_id: 'cryptolab_event_driven_v1',
      dataset_period: { start: '2026-02-22', end: '2026-08-19' },
      split_dates: {
        train: { start: '2026-02-22', end: '2026-06-09', days: 107 },
        validation: { start: '2026-06-10', end: '2026-07-15', days: 36 },
        test: { start: '2026-07-16', end: '2026-08-19', days: 36 },
      },
      total_candles_in_dataset: 179,
      number_of_variants_tested: 9,
      number_of_parameter_configurations: 14,
      number_of_variants_selected: 0,
      selection_method: 'multi_criteria_validation_split',
      selected_on_split: 'validation',
      multiple_testing_warning: 'Avertissement de tests multiples.',
      deflated_sharpe_available: false,
      deflated_sharpe_status: 'not_implemented',
      universe_mode: 'survivor_only',
      survivorship_warning: 'Biais du survivant actif.',
      disclaimer: 'Étude éducative sans recommandation.',
      benchmark_btc_total: { net_return: 0.0126 },
      benchmark_btc_splits: {},
      variants: [],
    };

    it('affiche les métadonnées réelles et les avertissements scientifiques', () => {
      render(<StrategyMethodologyAlerts response={mockResponse} />);

      expect(screen.getByText(/sqlite_ohlcv_cache/i)).toBeDefined();
      expect(screen.getByText(/3\s?575/)).toBeDefined();
      expect(screen.getAllByText(/Biais du Survivant/i)[0]).toBeDefined();
      expect(screen.getByText(/Deflated Sharpe Ratio/i)).toBeDefined();
    });

    it('affiche une alerte critique explicite si synthetic_data_used est true', () => {
      const syntheticResp: StrategyComparisonResponse = {
        ...mockResponse,
        synthetic_data_used: true,
      };
      render(<StrategyMethodologyAlerts response={syntheticResp} />);
      expect(screen.getByText(/ALERTE CRITIQUE : DONNÉES SYNTHÉTIQUES DÉTECTÉES/i)).toBeDefined();
      expect(screen.getByText(/inutilisables pour une comparaison historique réelle/i)).toBeDefined();
    });
  });
});
