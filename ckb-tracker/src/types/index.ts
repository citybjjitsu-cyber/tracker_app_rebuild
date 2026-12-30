export type Rank = 'White' | 'Blue' | 'Purple' | 'Brown' | 'Black' | 'Coral' | 'Red';

export type AttendanceStatus = 'pending' | 'confirmed';

export type FeedbackRating = 'positive' | 'negative' | 'thumbs_up' | 'thumbs_down';

export interface RankTier {
  id: number;
  rank: Rank;
  degree: number;
  display_name: string;
  target_points: number | null;
  sort_order: number;
  created_at: string;
}

export interface PointsAdjustment {
  id: number;
  user_uuid: string;
  amount: number;
  reason: string;
  reference_rank_tier_id: number | null;
  previous_rank_tier_id: number | null;
  new_rank_tier_id: number | null;
  notes: string | null;
  adjusted_by_uuid: string;
  adjustment_date: string;
  created_at: string;
}

export interface UserProgress {
  total_earned: number;
  total_adjustments: number;
  current_progress: number;
  current_rank_tier: RankTier | null;
  current_target: number | null;
  next_rank_tier: RankTier | null;
  percentage: number | null;
}

export interface User {
  user_uuid: string;
  first_name: string;
  last_name: string;
  email: string;
  has_password?: boolean;
  rank?: Rank;
  rank_tier_id?: number;
  rank_tier?: RankTier;
  last_graded_date?: string;
  comments?: string;
  nicknames?: string;
  profile_image_url?: string;
  image_offset_x?: number;
  image_offset_y?: number;
  is_current: boolean;
  effective_date: string;
  end_date?: string;
  created_date: string;
  updated_date: string;
}

export interface Role {
  id: number;
  name: string;
  description?: string;
}

export interface UserRole {
  id: number;
  user_uuid: string;
  role_id: number;
  is_current: boolean;
  effective_date: string;
  end_date?: string;
  created_date: string;
  updated_date: string;
  role?: Role;
}

export interface ClassSchedule {
  id: number;
  class_uuid: string;
  class_name: string;
  day?: string;
  time?: string;
  description?: string;
  points: number;
  gym_id?: number;
  class_type_id?: number;
  is_current: boolean;
  effective_date: string;
  end_date?: string;
  created_date: string;
  gym?: GymLocation;
  class_type?: ClassType;
  effective_teacher_uuid?: string;
  effective_teacher?: User;
  secondary_teachers?: User[];
}

export interface WeeklyScheduleClass extends ClassSchedule {
  scheduled_date: string;
  effective_teacher_uuid?: string;
  effective_teacher?: User;
  secondary_teachers?: User[];
}

export interface WeeklyScheduleDay {
  day: string;
  date: string;
  classes: WeeklyScheduleClass[];
}

export interface WeeklySchedule {
  week_start: string;
  week_end: string;
  days: WeeklyScheduleDay[];
}

export interface ClassInstance {
  id: number;
  class_id: number;
  class_date: string;
  teacher_uuid?: string;
  lesson_id?: number;
  created_at: string;
  updated_at: string;
  class_schedule?: ClassSchedule;
  teacher?: User;
  lesson?: Lesson;
  teacher_assignments?: ClassInstanceTeacherAssignment[];
}

export interface ClassInstanceTeacherAssignment {
  teacher_uuid: string;
  assignment_role: 'primary' | 'secondary';
  priority: number;
}

export interface ClassTeacherRoster {
  id: number;
  gym_id: number;
  class_id: number;
  teacher_uuid: string;
  start_date?: string;
  end_date?: string;
  assignment_role: 'primary' | 'secondary';
  priority: number;
  is_current: boolean;
  created_by?: string;
  created_at: string;
  updated_at: string;
  teacher?: User;
}

export interface TeacherScheduleClass extends WeeklyScheduleClass {
  gym_id: number;
  gym_name: string;
}

export interface TeacherSchedule {
  classes: TeacherScheduleClass[];
}

export interface GymSetting {
  gym_id: number;
  teacher_dashboard_visibility: 'all_gym_teachers' | 'rostered_teachers_only';
}

export interface GymBranding {
  gym_id: number;
  primary_color: string;
  secondary_color: string;
  accent_color: string;
  background_color: string;
  foreground_color: string;
  logo_asset_url?: string;
  enabled: boolean;
}

export interface GymLocation {
  id: number;
  name: string;
  address?: string;
}

export interface ClassType {
  id: number;
  name: string;
}

export interface Curriculum {
  id: number;
  class_id: number;
  name?: string;
  description?: string;
  created_at: string;
  updated_at: string;
}

export interface Lesson {
  id: number;
  curriculum_id: number;
  title: string;
  description?: string;
  lesson_plan_url?: string;
  video_folder_url?: string;
  created_at: string;
  updated_at: string;
}

export interface Attendance {
  id: number;
  user_uuid: string;
  class_id: number;
  gym_id: number;
  class_instance_id: number;
  teacher_uuid?: string;
  user_role_id?: number;
  attendance_date: string;
  created_at: string;
  status: AttendanceStatus;
  confirmed_by?: string;
  confirmed_at?: string;
  user?: User;
  class_schedule?: ClassSchedule;
}

export interface ClassFeedback {
  id: number;
  user_uuid?: string;
  attendance_id: number;
  class_instance_id: number;
  rating?: FeedbackRating;
  comment?: string;
  created_at: string;
  updated_at: string;
  class_instance?: {
    class_date: string;
    class_id?: number;
    lesson_id?: number;
    class_schedule?: { class_name: string };
    lesson?: { title: string };
  };
  user?: { first_name: string; last_name: string };
}

export interface Term {
  id: number;
  term_name: string;
  start_date: string;
  end_date: string;
  created_at: string;
}

export interface TermTarget {
  id: number;
  term_id: number;
  rank: Rank;
  target: number;
}

export interface KioskAuth {
  id: number;
  pin_hash: string;
  created_at: string;
  updated_at: string;
}

export interface DashboardStats {
  totalClasses: number;
  totalPoints: number;
  classesThisMonth: number;
  lastClassDaysAgo: number | null;
  current_rank_tier?: RankTier | null;
  current_target?: number | null;
  next_rank_tier?: RankTier | null;
  progress_percentage?: number | null;
  total_adjustments?: number;
}

export interface AttendanceTrend {
  date: string;
  count: number;
  points: number;
}

export interface FeedbackStats {
  totalFeedback: number;
  positiveCount: number;
  negativeCount: number;
  positivePercent: number;
}

export interface News {
  id: number;
  title: string;
  content: string;
  is_published: boolean;
  created_at: string;
  updated_at: string;
}

export interface ThemeConfig {
  [key: string]: unknown
  "--background": string
  "--foreground": string
  "--card": string
  "--card-foreground": string
  "--primary": string
  "--primary-foreground": string
  "--secondary": string
  "--secondary-foreground": string
  "--muted": string
  "--muted-foreground": string
  "--accent": string
  "--accent-foreground": string
  "--destructive": string
  "--destructive-foreground": string
  "--border": string
  "--input": string
  "--ring": string
  "--radius": string
  headline_font: string
  body_font: string
  logo_url?: string
  dark?: Partial<ThemeConfig>
}

export interface WebsiteTheme {
  id: number
  name: string
  is_active: boolean
  config: string
  created_at: string
  updated_at: string
}

export interface InviteRecord {
  id: number;
  user_uuid: string;
  user_name: string;
  user_email: string;
  expires_at: string;
  consumed_at: string | null;
  sent_count: number;
  created_at: string;
}

export interface MembershipRequest {
  id: number;
  user_uuid: string;
  gym_id: number;
  status: string;
  first_name: string;
  last_name: string;
  email: string;
  created_at: string;
  gym?: GymLocation;
}

export interface Comment {
  id: number;
  comment_uuid: string;
  author: User | null;
  target_user: User | null;
  content: string;
  rating: FeedbackRating | null;
  parent_comment_id: number | null;
  created_at: string;
  updated_at: string;
  replies: Comment[];
  reply_count: number;
}
