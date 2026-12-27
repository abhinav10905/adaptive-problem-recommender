
export interface Topic {
  id: string
  name: string
  description: string
}

export interface MasteryRecord {
  id: string
  topic_id: string
  mastery_score: number
  mastery_level: string
  problems_attempted: number
  problems_solved: number
  accuracy_percentage: number
}

export interface DashboardTopic {
  id: string
  name: string
  progress: number
  level: string
  attempted: number
  solved: number
  color: string
}

export interface PlatformAccount {
  id: string
  platform: string
  platform_username: string
  external_user_id: string | null
  profile_url: string | null
  is_verified: boolean
  is_active: boolean
  last_synced_at: string | null
  created_at: string
}

// LeetCode statistics
export interface LeetCodeSnapshot {
  id?: string
  platform_account_id?: string
  total_solved: number
  easy_solved: number
  medium_solved: number
  hard_solved: number
  total_questions: number | null
  global_ranking: number | null
  contest_rating: number | null
  fetched_at: string
}

export interface LeetCodeProgress {
  account_id?: string
  total_snapshots: number
  first_snapshot?: LeetCodeSnapshot
  latest_snapshot: LeetCodeSnapshot | null
  changes?: {
    total_solved: number
    easy_solved: number
    medium_solved: number
    hard_solved: number
    global_ranking: number | null
    contest_rating: number | null
  }
  tracking_days?: number
  solved_trend: string
}

// Codeforces, CodeChef and HackerRank statistics
export interface PlatformSnapshot {
  id: string
  platform_account_id: string
  total_solved: number | null
  submissions_scanned: number | null
  accepted_submissions: number | null
  current_rating: number | null
  max_rating: number | null
  current_rank: string | null
  max_rank: string | null
  contest_count: number | null
  metrics: Record<string, unknown>
  fetched_at: string
}

export interface PlatformHistoryResponse {
  account_id: string
  platform: string
  platform_username: string
  snapshots: PlatformSnapshot[]
}

export interface LearningProblem {
  problem_id: string
  platform: string
  external_problem_id: string
  title: string
  problem_url: string
  difficulty: string
  recommendation_reason: string
  is_attempted: boolean
  is_completed: boolean
  is_preview: boolean
}

export interface LearningTopic {
  topic_id: string
  topic_name: string
  mastery_score: number
  accuracy_percentage: number
  priority: string
  recommended_difficulty: string
  prerequisites: string[]
  is_unlocked: boolean
  recommendation_reason: string
  problems: LearningProblem[]
  stage_number: number
  stage_total_problems: number
  stage_completed_problems: number
  stage_progress_percentage: number
  is_stage_completed: boolean
  is_topic_completed: boolean
  total_topic_problems: number
  total_completed_problems: number
  overall_progress_percentage: number
  total_recommended_problems: number
  completed_problems: number
  progress_percentage: number
}

export interface LearningPathResponse {
  total_topics: number
  completed_topics: number
  pending_topics: number
  learning_path: LearningTopic[]
  message: string
}

export interface DailyPlanProblem {
  problem_id: string
  platform: string
  external_problem_id: string
  title: string
  problem_url: string
  difficulty: string
  topic_id: string
  topic_name: string
  estimated_time_minutes: number
  recommendation_reason: string
}

export interface DailyPlanResponse {
  plan_date: string
  daily_goal_minutes: number
  total_estimated_minutes: number
  total_problems: number
  problems: DailyPlanProblem[]
  message: string
}

export interface RevisionProblem {
  problem_id: string
  platform: string
  external_problem_id: string
  title: string
  problem_url: string
  difficulty: string
  topic_names: string[]
  is_solved: boolean
  last_attempted_at: string
  days_since_last_attempt: number
  review_interval_days: number
  next_review_at: string
  is_due: boolean
  revision_reason: string
}

export interface RevisionResponse {
  plan_date: string
  total_revision_problems: number
  due_problems: number
  upcoming_problems: number
  problems: RevisionProblem[]
}
