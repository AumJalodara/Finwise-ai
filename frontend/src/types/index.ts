export type UserRole = 'USER' | 'ADMIN';

export interface UserPreferences {
  notification_email: boolean;
  notification_budget_alerts: boolean;
  notification_monthly_summary: boolean;
  theme: string;
  currency: string;
  currency_symbol: string;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  phone_number?: string;
  avatar_url?: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  preferences?: UserPreferences;
}

export type CategoryType = 'INCOME' | 'EXPENSE';

export interface Category {
  id: string;
  user_id?: string;
  name: string;
  type: CategoryType;
  icon: string;
  color: string;
  is_system: boolean;
  created_at: string;
}

export type PaymentMethod = 
  | 'UPI' 
  | 'PhonePe' 
  | 'Google Pay' 
  | 'Paytm' 
  | 'Net Banking' 
  | 'Credit Card' 
  | 'Debit Card' 
  | 'Cash' 
  | 'Other';

export interface Transaction {
  id: string;
  user_id: string;
  category_id?: string;
  category?: Category;
  type: CategoryType;
  amount: number;
  merchant?: string;
  payment_method: PaymentMethod;
  date: string;
  notes?: string;
  location?: string;
  tags?: string;
  is_recurring: boolean;
  recurring_id?: string;
  created_at: string;
  updated_at: string;
}

export type RecurringFrequency = 'DAILY' | 'WEEKLY' | 'MONTHLY' | 'YEARLY';


export interface RecurringTransaction {
  id: string;
  user_id: string;
  category_id?: string;
  category?: Category;
  title: string;
  type: CategoryType;
  amount: number;
  merchant?: string;
  payment_method: PaymentMethod;
  frequency: RecurringFrequency;
  start_date: string;
  end_date?: string;
  last_processed?: string;
  next_due_date: string;
  is_active: boolean;
  notes?: string;
  created_at: string;
}


export interface TransactionListResponse {
  items: Transaction[];
  total: number;
  page: number;
  limit: number;
  pages: number;
  total_income: number;
  total_expense: number;
}

export interface Budget {
  id: string;
  user_id: string;
  category_id?: string;
  category?: Category;
  amount_limit: number;
  spent_amount: number;
  remaining_amount: number;
  percentage_used: number;
  is_over_budget: boolean;
  month: number;
  year: number;
  alert_threshold: number;
  created_at: string;
}

export interface BudgetSuggestion {
  category_id: string;
  category_name: string;
  suggested_limit: number;
  average_past_spending: number;
  reason: string;
}

export type GoalStatus = 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED';

export interface GoalContribution {
  id: string;
  goal_id: string;
  amount: number;
  note?: string;
  date: string;
  created_at: string;
}

export interface Goal {
  id: string;
  user_id: string;
  title: string;
  target_amount: number;
  current_amount: number;
  target_date: string;
  category: string;
  color: string;
  icon: string;
  status: GoalStatus;
  notes?: string;
  completion_percentage: number;
  remaining_amount: number;
  monthly_recommended_savings: number;
  created_at: string;
  updated_at: string;
  contributions: GoalContribution[];
}

export type NotificationType = 'BUDGET_ALERT' | 'GOAL_REMINDER' | 'MONTHLY_SUMMARY' | 'SYSTEM';

export interface Notification {
  id: string;
  user_id: string;
  title: string;
  message: string;
  type: NotificationType;
  is_read: boolean;
  created_at: string;
}

export interface DashboardSummary {
  total_income: number;
  total_expense: number;
  monthly_savings: number;
  savings_rate: number;
  net_worth: number;
  total_budget_limit: number;
  budget_percentage: number;
  top_categories: Array<{
    name: string;
    color: string;
    icon: string;
    amount: number;
    percentage: number;
  }>;
  recent_transactions: Transaction[];
  monthly_summary: Array<{
    month: string;
    year: number;
    income: number;
    expense: number;
    savings: number;
  }>;
}

export interface MonthlyReportCategoryBreakdown {
  category_name: string;
  color: string;
  total_amount: number;
  percentage: number;
}

export interface MonthlyReportResponse {
  month: number;
  year: number;
  total_income: number;
  total_expense: number;
  net_savings: number;
  savings_rate: number;
  category_breakdown: MonthlyReportCategoryBreakdown[];
}

export type InsightType =
  | 'SPENDING_ANOMALY'
  | 'CATEGORY_TREND'
  | 'BUDGET_RISK'
  | 'SAVINGS_RATE'
  | 'SPENDING_FORECAST'
  | 'RECURRING_PROJECTION'
  | 'TOP_CATEGORY'
  | 'GOAL_PROGRESS';

export type InsightSeverity = 'INFO' | 'SUCCESS' | 'WARNING' | 'CRITICAL';

export interface InsightItem {
  id: string;
  type: InsightType;
  severity: InsightSeverity;
  title: string;
  message: string;
  metric?: string;
  metric_label?: string;
  category?: string;
  amount?: number;
  percentage?: number;
  actionable?: string;
  created_at: string;
}

export interface InsightListResponse {
  insights: InsightItem[];
  has_sufficient_data: boolean;
  guidance_message?: string;
  total_insights: number;
}

export interface InsightSummaryResponse {
  total_insights: number;
  critical_count: number;
  warning_count: number;
  positive_count: number;
  top_priority_message?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  intent?: string;
  data?: any;
  suggested_questions?: string[];
}

export interface FinancialChatResponse {
  message: string;
  intent: string;
  answer: string;
  data?: any;
  suggested_questions?: string[];
}

export interface MonthlyFinancialTrend {
  month: string;
  income: number;
  expenses: number;
  savings: number;
  savings_rate: number;
}

export interface ExpenseForecast {
  predicted_expenses: number;
  historical_average: number;
  forecast_method: string;
  confidence_level: 'low' | 'medium' | 'high';
  historical_months_used: number;
  disclaimer: string;
}

export interface CategoryAnalytics {
  category_id?: string;
  category_name: string;
  category_type: CategoryType;
  current_spending: number;
  previous_spending: number;
  percentage_change: number;
  average_monthly_spending: number;
  trend: 'increasing' | 'decreasing' | 'stable';
}

export interface CashFlowAnalytics {
  current_month_cash_flow: number;
  previous_month_cash_flow: number;
  cash_flow_trend: 'improving' | 'declining' | 'stable';
  financial_stability_indicator: 'positive' | 'neutral' | 'negative';
}

export interface SavingsAnalytics {
  average_savings: number;
  best_savings_month?: string;
  worst_savings_month?: string;
  savings_trend: 'improving' | 'declining' | 'stable';
}

export interface GoalProjection {
  goal_id: string;
  goal_name: string;
  current_amount: number;
  target_amount: number;
  remaining_amount: number;
  average_monthly_contribution: number;
  estimated_months_remaining?: number;
  projection_status: 'on_track' | 'stagnant' | 'insufficient_history' | 'completed';
}

export interface FinancialRiskIndicator {
  risk_type: string;
  title: string;
  description: string;
  severity: 'warning' | 'critical';
  suggested_action: string;
}

export interface FinancialAnalyticsResponse {
  trends: MonthlyFinancialTrend[];
  forecast: ExpenseForecast;
  category_analytics: CategoryAnalytics[];
  cash_flow: CashFlowAnalytics;
  savings: SavingsAnalytics;
  goal_projections: GoalProjection[];
  risks: FinancialRiskIndicator[];
  has_sufficient_data: boolean;
}



