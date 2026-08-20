/**
 * Types communs réutilisables dans tout le frontend.
 */

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface TaskResponse {
  task_id: string;
  name: string;
  status: TaskStatus;
  progress: number;        // 0.0–1.0
  message: string;
  error: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export type TaskStatus =
  | "pending"
  | "running"
  | "completed"
  | "failed"
  | "cancelled";

export interface ApiError {
  error: string;
  detail: string | null;
  code: string | null;
}

export interface HealthResponse {
  status: string;
  version: string;
  mode: string;
  exchange_id: string;
  database: string;
  timestamp: string;
}
