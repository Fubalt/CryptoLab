import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import StrategiesCatalogPage from '@/app/strategies/page';
import StrategyComparisonPage from '@/app/strategies/compare/page';
import StrategySessionDetailPage from '@/app/strategies/sessions/[id]/page';
import { api } from '@/lib/api';

// Mock du router Next.js
vi.mock('next/navigation', () => ({
  useParams: () => ({ id: '1' }),
  useRouter: () => ({ push: vi.fn() }),
}));

// Mock de l'API Client
vi.mock('@/lib/api', () => ({
  api: {
    strategies: {
      getVariants: vi.fn(),
      compare: vi.fn(),
      getSession: vi.fn(),
    },
  },
}));

describe('Strategy Lab Pages Integration', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // 1. /strategies Catalog Page
  it('charge et affiche la liste des variantes sur la page catalogue', async () => {
    vi.mocked(api.strategies.getVariants).mockResolvedValue([
      {
        variant_id: 'baseline_momentum',
        family: 'baseline',
        name: 'Stratégie de Référence',
        description: 'Baseline officielle',
        warmup_days_required: 30,
        params: {},
      },
    ]);

    render(<StrategiesCatalogPage />);

    expect(screen.getByText(/Chargement du registre des variantes.../i)).toBeDefined();

    await waitFor(() => {
      expect(screen.getByText('Stratégie de Référence')).toBeDefined();
      expect(screen.getByText('Baseline officielle')).toBeDefined();
    });
  });

  // 2. /strategies/compare Comparison Page
  it('exécute la comparaison et affiche les résultats réels', async () => {
    vi.mocked(api.strategies.compare).mockResolvedValue({
      session_id: 1,
      evaluated_at_utc: '2026-08-20T12:00:00Z',
      data_source: 'sqlite_ohlcv_cache',
      synthetic_data_used: false,
      candles_used: 3575,
      symbols_used: ['BTC/USDT'],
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
      number_of_variants_tested: 1,
      number_of_parameter_configurations: 1,
      number_of_variants_selected: 0,
      selection_method: 'multi_criteria_validation_split',
      selected_on_split: 'validation',
      multiple_testing_warning: 'Avertissement tests multiples.',
      deflated_sharpe_available: false,
      deflated_sharpe_status: 'not_implemented',
      universe_mode: 'survivor_only',
      survivorship_warning: 'Biais survivant.',
      disclaimer: 'Étude éducative.',
      benchmark_btc_total: { net_return: 0.0126, max_drawdown: 0.20 },
      benchmark_btc_splits: {},
      variants: [
        {
          variant_id: 'baseline_momentum',
          family: 'baseline',
          name: 'Stratégie de Référence',
          is_baseline: true,
          warmup_days: 30,
          comparison_eligibility: true,
          evaluated_days_by_split: { train: 77, validation: 36, test: 36 },
          not_comparable_splits: [],
          params: {},
          metrics_total: { net_return: -0.0345, max_drawdown: 0.25 },
          metrics_splits: {
            train: {
              start_date: '2026-02-22',
              end_date: '2026-06-09',
              days: 107,
              net_return: 0.05,
              gross_return: 0.07,
              net_cagr: 0.10,
              gross_cagr: 0.14,
              volatility_ann: 0.30,
              sharpe: 0.8,
              sortino: 1.1,
              max_drawdown: 0.15,
              benchmark_btc_return: 0.02,
              cost_drag_usdt: 50.0,
              cost_drag_pct: 0.02,
              trade_count: 10,
            },
            validation: {
              start_date: '2026-06-10',
              end_date: '2026-07-15',
              days: 36,
              net_return: -0.02,
              gross_return: -0.01,
              net_cagr: -0.05,
              gross_cagr: -0.02,
              volatility_ann: 0.35,
              sharpe: -0.3,
              sortino: -0.4,
              max_drawdown: 0.12,
              benchmark_btc_return: 0.01,
              cost_drag_usdt: 30.0,
              cost_drag_pct: 0.015,
              trade_count: 5,
            },
            test: {
              start_date: '2026-07-16',
              end_date: '2026-08-19',
              days: 36,
              net_return: -0.01,
              gross_return: 0.0,
              net_cagr: -0.02,
              gross_cagr: 0.0,
              volatility_ann: 0.28,
              sharpe: -0.1,
              sortino: -0.1,
              max_drawdown: 0.08,
              benchmark_btc_return: 0.0,
              cost_drag_usdt: 20.0,
              cost_drag_pct: 0.01,
              trade_count: 4,
            },
          },
          turnover_annualized: 4.2,
          cost_drag_pct: 0.0466,
          outperformed_btc_train: true,
          outperformed_btc_val: false,
          outperformed_btc_test: false,
          multi_criteria_score: -1.13,
          multi_criteria_rank: 1,
          selection_verdict: 'rejected',
          failure_reasons: [],
        },
      ],
    });

    render(<StrategyComparisonPage />);

    const submitBtn = screen.getByRole('button', { name: /Lancer la Comparaison/i });
    const form = submitBtn.closest('form')!;
    fireEvent.submit(form);

    await waitFor(() => {
      expect(screen.getByText('Matrice Comparative des Variantes Quantitatives')).toBeDefined();
      expect(screen.getAllByText('Stratégie de Référence')[0]).toBeDefined();
    });
  });

  // 3. /strategies/sessions/[id] Detail Page
  it('gère lerreur 404 pour une session inexistante', async () => {
    vi.mocked(api.strategies.getSession).mockRejectedValue({
      status: 404,
      message: 'Session non trouvée',
    });

    render(<StrategySessionDetailPage />);

    await waitFor(() => {
      expect(screen.getByText('404')).toBeDefined();
      expect(screen.getByText('Session d\'Audit Introuvable')).toBeDefined();
    });
  });

  it('charge avec succès une session archivée existante', async () => {
    vi.mocked(api.strategies.getSession).mockResolvedValue({
      id: 1,
      created_at: '2026-08-20T12:00:00Z',
      start_date: '2026-02-22',
      end_date: '2026-08-19',
      universe_mode: 'survivor_only',
      results: [
        {
          variant_id: 'baseline_momentum',
          family: 'baseline',
          name: 'Stratégie de Référence',
          is_baseline: true,
          warmup_days: 30,
          comparison_eligibility: true,
          evaluated_days_by_split: { train: 77, validation: 36, test: 36 },
          not_comparable_splits: [],
          params: {},
          metrics_total: { net_return: -0.0345, max_drawdown: 0.25 },
          turnover_annualized: 4.2,
          cost_drag_pct: 0.0466,
          outperformed_btc_train: false,
          outperformed_btc_val: false,
          outperformed_btc_test: false,
          multi_criteria_score: -1.13,
          multi_criteria_rank: 1,
          selection_verdict: 'rejected',
          failure_reasons: [],
        },
      ],
    });

    render(<StrategySessionDetailPage />);

    await waitFor(() => {
      expect(screen.getByText(/Archive Session d'Audit #1/i)).toBeDefined();
      expect(screen.getByText('Stratégie de Référence')).toBeDefined();
    });
  });
});
