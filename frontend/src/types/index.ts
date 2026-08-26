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
  | 'RECURRING_PROJECTION';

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
  created_at: string;
}

export interface InsightListResponse {
  insights: InsightItem[];
  has_sufficient_data: boolean;
  guidance_message?: string;
  total_insights: number;
}

export interface APIResponse<T> {
  success: boolean;
  message: string;
  data: T;
  errors?: any;
  timestamp: string;
  request_id?: string;
}


