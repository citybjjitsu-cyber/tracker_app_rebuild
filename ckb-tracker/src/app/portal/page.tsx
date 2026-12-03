'use client';

import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/Button';
import { GlassPanel } from '@/components/ui/GlassPanel';
import { StatsCard } from '@/components/ui/StatsCard';
import { ProfileHeader } from '@/components/ProfileHeader';
import { useAuth } from '@/hooks/useAuth';
import { useChartColors } from '@/hooks/useChartColors';
import { dashboardApi, feedbackApi, attendanceApi, commentsApi } from '@/lib/api';
import { formatDate } from '@/lib/utils';
import type { DashboardStats, AttendanceTrend, ClassFeedback, Attendance, Comment, FeedbackRating } from '@/types';
import { CommentFeed } from '@/components/comments/CommentFeed';
import { StudentQuickActions } from '@/components/portal/StudentQuickActions';
import { ProfilePhotoEditor } from '@/components/portal/ProfilePhotoEditor';
import { Bar, Doughnut } from 'react-chartjs-2';
import { Shield, Lock, Mail, AlertCircle } from 'lucide-react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
} from 'chart.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend, ArcElement);

export default function PortalPage() {
  const { user, logout, login, isLoading: authLoading } = useAuth();
  const { colors, chartBaseOptions, isDark } = useChartColors();
  const [activeTab, setActiveTab] = useState<'analytics' | 'feedback' | 'comments'>('analytics');
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [attendanceTrend, setAttendanceTrend] = useState<AttendanceTrend[]>([]);
  const [recentAttendance, setRecentAttendance] = useState<Attendance[]>([]);
  const [feedbackHistory, setFeedbackHistory] = useState<ClassFeedback[]>([]);
  const [pendingFeedback, setPendingFeedback] = useState<{ attendance: Attendance; className: string }[]>([]);
  const [feedbackForms, setFeedbackForms] = useState<Record<number, { rating: FeedbackRating | ''; comment: string }>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDataLoading, setIsDataLoading] = useState(false);
  const [dataError, setDataError] = useState(false);
  const [feedbackError, setFeedbackError] = useState(false);
  const [loginForm, setLoginForm] = useState({ email: '', password: '' });
  const [loginError, setLoginError] = useState('');
  const [comments, setComments] = useState<Comment[]>([]);
  const [isLoadingComments, setIsLoadingComments] = useState(false);
  const [commentsError, setCommentsError] = useState(false);
  const [isPhotoEditorOpen, setIsPhotoEditorOpen] = useState(false);
  const [profilePhoto, setProfilePhoto] = useState<Pick<NonNullable<typeof user>, 'profile_image_url' | 'image_offset_x' | 'image_offset_y'>>({});

  useEffect(() => {
    if (activeTab === 'comments') loadComments();
  }, [activeTab]);

  useEffect(() => {
    if (user) loadData();
  }, [user]);

  useEffect(() => { loadData(); }, []);

  const handleLogout = () => { if (confirm('Are you sure you want to log out?')) logout(); };

  async function loadComments() {
    if (!user) return;
    setIsLoadingComments(true);
    setCommentsError(false);
    try {
      const data = await commentsApi.getFeed(user.user_uuid, 'student');
      setComments(data);
    } catch (error) {
      setCommentsError(true);
      console.error('Error loading comments:', error);
    }
    finally { setIsLoadingComments(false); }
  }

  async function loadData() {
    if (!user) return;
    setIsDataLoading(true);
    setDataError(false);
    try {
      const results = await Promise.allSettled([
        dashboardApi.getStats(user.user_uuid),
        dashboardApi.getAttendanceTrend(user.user_uuid, 90),
        attendanceApi.getByUser(user.user_uuid),
        feedbackApi.getByUser(user.user_uuid),
      ]);

      const [statsResult, trendResult, attendanceResult, feedbackResult] = results;
      const hasFailure = results.some(result => result.status === 'rejected');
      setDataError(hasFailure);

      if (statsResult.status === 'fulfilled') setStats(statsResult.value);
      if (trendResult.status === 'fulfilled') setAttendanceTrend(trendResult.value);
      if (attendanceResult.status === 'fulfilled') {
        setRecentAttendance(attendanceResult.value.slice(0, 20));
      }
      if (feedbackResult.status === 'fulfilled') setFeedbackHistory(feedbackResult.value);

      results.forEach(result => {
        if (result.status === 'rejected') console.error('Error loading portal data:', result.reason);
      });

      if (attendanceResult.status !== 'fulfilled' || feedbackResult.status !== 'fulfilled') {
        setPendingFeedback([]);
        return;
      }

      const attendanceData = attendanceResult.value;
      const feedbackData = feedbackResult.value;

      const pending = attendanceData
        .filter(a => {
          const classDate = new Date(a.attendance_date);
          const now = new Date();
          const daysDiff = Math.floor((now.getTime() - classDate.getTime()) / (1000 * 60 * 60 * 24));
          const hasFeedback = feedbackData.some(f => f.attendance_id === a.id);
          return daysDiff <= 7 && !hasFeedback;
        })
        .map(a => ({ attendance: a, className: a.class_schedule?.class_name || 'Class' }));
      setPendingFeedback(pending);
    }
    finally { setIsDataLoading(false); }
  };

  const handleSubmitFeedback = async (attendanceId: number) => {
    const form = feedbackForms[attendanceId];
    if (!form?.rating) return;
    setIsSubmitting(true);
    setFeedbackError(false);
    try {
      await feedbackApi.submit(attendanceId, form.rating, form.comment);
      setFeedbackForms((current) => {
        const next = { ...current };
        delete next[attendanceId];
        return next;
      });
      loadData();
    } catch (error) {
      setFeedbackError(true);
      console.error('Error submitting feedback:', error);
    }
    finally { setIsSubmitting(false); }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError('');
    try { await login(loginForm.email, loginForm.password); }
    catch { setLoginError('Invalid email or password'); }
  };

  if (authLoading) return <div className="p-8 text-center text-on-surface-variant">Loading...</div>;

  if (!user) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center p-4">
        <div className="w-full max-w-md">
          <GlassPanel className="p-8 shadow-2xl">
            <div className="flex flex-col items-center mb-8">
              <div className="w-14 h-14 bg-primary-container flex items-center justify-center rounded-xl shadow-lg shadow-primary-container/20 mb-4">
                <Shield className="w-7 h-7 text-white" />
              </div>
              <h1 className="font-headline text-2xl font-black uppercase tracking-tighter text-on-surface">
                Student <span className="text-primary-container">Portal</span>
              </h1>
            </div>
            <form onSubmit={handleLogin} className="space-y-5">
              <div>
                <label className="block text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-2 ml-1">Email</label>
                <div className="relative">
                  <Mail className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-neutral-600" />
                  <input
                    type="email"
                    value={loginForm.email}
                    onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })}
                    className="w-full bg-surface-container-lowest border border-outline-variant/20 rounded-lg pl-11 pr-4 py-3 text-on-surface placeholder:text-neutral-700 focus:ring-1 focus:ring-primary-container focus:border-primary-container transition-all outline-none"
                    required
                  />
                </div>
              </div>
              <div>
                <label className="block text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-2 ml-1">Password</label>
                <div className="relative">
                  <Lock className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-neutral-600" />
                  <input
                    type="password"
                    value={loginForm.password}
                    onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                    className="w-full bg-surface-container-lowest border border-outline-variant/20 rounded-lg pl-11 pr-4 py-3 text-on-surface placeholder:text-neutral-700 focus:ring-1 focus:ring-primary-container focus:border-primary-container transition-all outline-none"
                    required
                  />
                </div>
              </div>
              {loginError && (
                <div className="flex items-center gap-2 p-3 bg-error-container/20 border border-error/30 rounded-lg text-on-error-container text-sm">
                  <AlertCircle className="w-4 h-4 flex-shrink-0" />
                  {loginError}
                </div>
              )}
              <button
                type="submit"
                className="w-full bg-primary-container hover:bg-inverse-primary text-on-primary-container font-headline font-bold uppercase tracking-widest py-4 rounded-lg transition-all active:scale-[0.98] shadow-lg shadow-primary-container/20"
              >
                Sign In
              </button>
            </form>
          </GlassPanel>
        </div>
      </div>
    );
  }

  const chartData = {
    labels: attendanceTrend.slice(-14).map(t => t.date),
    datasets: [{
      label: 'Classes',
      data: attendanceTrend.slice(-14).map(t => t.count),
      backgroundColor: colors.primary,
      borderColor: colors.primaryBorder,
      borderWidth: 1,
    }],
  };

  const chartOptions = {
    ...chartBaseOptions,
    maintainAspectRatio: false,
    plugins: { ...chartBaseOptions.plugins, legend: { display: false } },
    scales: {
      x: { ...chartBaseOptions.scales.x, ticks: { color: colors.textMuted }, grid: { display: false } },
      y: { ...chartBaseOptions.scales.y, beginAtZero: true, ticks: { stepSize: 1, color: colors.textMuted }, grid: { color: colors.grid } },
    },
  };

  return (
    <div className="max-w-6xl min-w-0 mx-auto px-4 sm:px-0">
      <ProfileHeader user={{ ...user, ...profilePhoto }} onLogout={handleLogout} onPhotoClick={() => setIsPhotoEditorOpen(true)} className="mb-6" />

      <ProfilePhotoEditor user={{ ...user, ...profilePhoto }} open={isPhotoEditorOpen} onClose={() => setIsPhotoEditorOpen(false)} onUserChange={(updatedUser) => setProfilePhoto({
        profile_image_url: updatedUser.profile_image_url,
        image_offset_x: updatedUser.image_offset_x,
        image_offset_y: updatedUser.image_offset_y,
      })} />

      <StudentQuickActions
        pendingFeedbackCount={pendingFeedback.length}
        onFeedbackClick={() => setActiveTab('feedback')}
      />

      <div
        role="tablist"
        aria-label="Student portal sections"
        className="mb-6 grid grid-cols-1 gap-2 sm:flex sm:flex-wrap"
      >
        {(['analytics', 'feedback', 'comments'] as const).map((tab) => (
          <button
            key={tab}
            role="tab"
            aria-selected={activeTab === tab}
            onClick={() => setActiveTab(tab)}
            className={`w-full rounded-lg px-4 py-3 text-left font-headline text-xs font-bold uppercase tracking-widest transition-all sm:w-auto sm:px-5 ${
              activeTab === tab
                ? 'bg-primary-container text-on-primary-container shadow-lg shadow-primary-container/20'
                : 'bg-surface-container-high text-on-surface-variant hover:bg-surface-container-highest'
            }`}
          >
            {tab === 'analytics' ? 'My Analytics' : tab === 'feedback' ? 'Submit Feedback' : 'Comments'}
          </button>
        ))}
      </div>

      {isDataLoading && (
        <div className="mb-6 rounded-lg border border-outline-variant/20 bg-surface-container-low p-4 text-sm text-on-surface-variant" role="status">
          Loading your portal data...
        </div>
      )}

      {dataError && (
        <div className="mb-6 flex flex-col gap-3 rounded-lg border border-error/30 bg-error-container/20 p-4 text-sm text-on-error-container sm:flex-row sm:items-center sm:justify-between" role="alert">
          <span>Unable to load your portal data. Check your connection and try again.</span>
          <Button variant="outline" size="sm" onClick={loadData} disabled={isDataLoading}>
            Retry
          </Button>
        </div>
      )}

      {activeTab === 'analytics' && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-6">
            <StatsCard label="Total Classes" value={stats?.totalClasses || 0} />
            <StatsCard label="Total Points" value={stats?.totalPoints || 0} accent />
            <StatsCard label="This Month" value={stats?.classesThisMonth || 0} />
            <StatsCard
              label="Last Class"
              value={stats && stats.lastClassDaysAgo !== null ? `${stats.lastClassDaysAgo}d ago` : 'N/A'}
            />
          </div>

          {stats?.current_target && stats?.current_rank_tier && (
            <div className="bg-surface-container-low rounded-xl border border-outline-variant/10 p-4 sm:p-6 mb-6">
              <h2 className="font-headline text-base sm:text-lg font-black uppercase tracking-tight text-on-surface mb-4">
                Target Progress: <span className="text-primary-container">{stats.current_rank_tier.display_name}</span>
              </h2>
              <div className="flex flex-col sm:flex-row items-center justify-center gap-6 sm:gap-8">
                <div className="relative w-36 h-36 sm:w-40 sm:h-40 flex-shrink-0">
                  <Doughnut
                    data={{
                      labels: ['Completed', 'Remaining'],
                      datasets: [{
                        data: [stats?.totalPoints || 0, Math.max(0, stats.current_target - (stats?.totalPoints || 0))],
                        backgroundColor: [colors.primaryBorder, isDark ? 'rgba(100, 116, 139, 0.3)' : 'rgba(203, 213, 225, 0.5)'],
                        borderWidth: 0,
                      }],
                    }}
                    options={{ cutout: '70%', plugins: { legend: { display: false }, tooltip: { enabled: false } } }}
                  />
                  <div className="absolute inset-0 flex flex-col items-center justify-center">
                    <p className="text-2xl font-black font-headline text-on-surface">{stats?.totalPoints || 0}</p>
                    <p className="text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">/ {stats.current_target} pts</p>
                  </div>
                </div>
                <div className="space-y-2 text-center sm:text-left">
                  <p className="font-headline font-bold text-lg text-on-surface">{stats.current_rank_tier.display_name} Target</p>
                  <p className="text-sm font-bold text-primary-container">
                    {stats.progress_percentage != null ? `${Math.round(stats.progress_percentage)}%` : '0%'} complete
                  </p>
                </div>
              </div>
            </div>
          )}

          <div className="bg-surface-container-low rounded-xl border border-outline-variant/10 p-4 sm:p-6 mb-6">
            <h2 className="font-headline text-base sm:text-lg font-black uppercase tracking-tight text-on-surface mb-4">Attendance Trend (Last 14 Days)</h2>
             <div className="relative w-full min-w-0 h-56 sm:h-72">
               <Bar data={chartData} options={chartOptions} />
            </div>
          </div>

          <div className="bg-surface-container-low rounded-xl border border-outline-variant/10 p-4 sm:p-6">
            <h2 className="font-headline text-base sm:text-lg font-black uppercase tracking-tight text-on-surface mb-4">Recent Attendance History</h2>
            <div className="overflow-x-auto -mx-4 sm:mx-0">
              <table className="w-full min-w-[420px]">
                <thead>
                  <tr className="border-b border-outline-variant/20">
                    <th className="text-left py-3 px-4 sm:px-0 text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Date</th>
                    <th className="text-left py-3 px-4 sm:px-0 text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Class</th>
                    <th className="text-left py-3 px-4 sm:px-0 text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {recentAttendance.map((att) => (
                    <tr key={att.id} className="border-b border-outline-variant/10">
                      <td className="py-3 px-4 sm:px-0 text-sm text-on-surface whitespace-nowrap">{formatDate(att.attendance_date)}</td>
                      <td className="py-3 px-4 sm:px-0 text-sm text-on-surface">{att.class_schedule?.class_name || 'Class'}</td>
                      <td className="py-3 px-4 sm:px-0">
                        <span className={`text-[10px] font-bold uppercase tracking-widest whitespace-nowrap ${att.status === 'confirmed' ? 'text-green-500' : 'text-amber-400'}`}>
                          {att.status === 'confirmed' ? 'Confirmed' : 'Pending'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {activeTab === 'feedback' && (
          <div id="feedback" className="space-y-6">
          <div className="bg-surface-container-low rounded-xl border border-outline-variant/10 p-4 sm:p-6">
            <h2 className="font-headline text-base sm:text-lg font-black uppercase tracking-tight text-on-surface mb-1">Submit Feedback</h2>
            <p className="text-sm text-on-surface-variant mb-4">Feedback must be submitted within 7 days of attending</p>
            {feedbackError && (
              <div className="mb-4 flex flex-col gap-3 rounded-lg border border-error/30 bg-error-container/20 p-3 text-sm text-on-error-container sm:flex-row sm:items-center sm:justify-between" role="alert">
                <span>Feedback could not be submitted. Please try again.</span>
                <Button variant="outline" size="sm" onClick={() => setFeedbackError(false)}>Dismiss</Button>
              </div>
            )}
            {pendingFeedback.length === 0 ? (
              <p className="text-on-surface-variant text-center py-4">No classes awaiting feedback</p>
            ) : (
              <div className="space-y-4">
                {pendingFeedback.map(({ attendance, className }) => (
                  <div key={attendance.id} className="bg-surface-container-high rounded-lg p-4 border border-outline-variant/10">
                    {(() => {
                      const form = feedbackForms[attendance.id] ?? { rating: '', comment: '' };
                      return (
                        <>
                    <p className="font-bold text-on-surface">{className}</p>
                    <p className="text-sm text-on-surface-variant">{formatDate(attendance.attendance_date)}</p>
                    <div className="mt-3 space-y-3">
                      <div className="flex flex-wrap gap-4">
                        <label className="flex items-center gap-2 text-sm text-on-surface cursor-pointer">
                          <input type="radio" name={`rating-${attendance.id}`} checked={form.rating === 'positive'} onChange={() => setFeedbackForms((current) => ({ ...current, [attendance.id]: { ...form, rating: 'positive' } }))} />
                          Thumbs Up
                        </label>
                        <label className="flex items-center gap-2 text-sm text-on-surface cursor-pointer">
                          <input type="radio" name={`rating-${attendance.id}`} checked={form.rating === 'negative'} onChange={() => setFeedbackForms((current) => ({ ...current, [attendance.id]: { ...form, rating: 'negative' } }))} />
                          Thumbs Down
                        </label>
                      </div>
                      <textarea
                        className="w-full bg-surface-container-lowest border border-outline-variant/20 rounded-lg p-3 text-sm text-on-surface outline-none focus:ring-1 focus:ring-primary-container"
                        placeholder="Optional comment..."
                        value={form.comment}
                        onChange={(e) => setFeedbackForms((current) => ({ ...current, [attendance.id]: { ...form, comment: e.target.value } }))}
                        rows={2}
                      />
                      <Button size="sm" onClick={() => handleSubmitFeedback(attendance.id)} disabled={!form.rating || isSubmitting}>
                        Submit
                      </Button>
                    </div>
                        </>
                      );
                    })()}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-surface-container-low rounded-xl border border-outline-variant/10 p-4 sm:p-6">
            <h2 className="font-headline text-base sm:text-lg font-black uppercase tracking-tight text-on-surface mb-4">Submitted Feedback</h2>
            {feedbackHistory.length === 0 ? (
              <p className="text-on-surface-variant text-center py-4">No feedback submitted yet</p>
            ) : (
              <div className="space-y-3">
                {feedbackHistory.map((fb) => (
                  <div key={fb.id} className="bg-surface-container-high rounded-lg p-3 border border-outline-variant/10">
                    <div className="flex items-center gap-2">
                        <span className={`text-sm font-bold ${fb.rating === 'positive' || fb.rating === 'thumbs_up' ? 'text-green-500' : 'text-error'}`}>
                          {fb.rating === 'positive' || fb.rating === 'thumbs_up' ? 'Positive' : 'Negative'}
                      </span>
                      <span className="text-sm text-on-surface-variant">{formatDate(fb.created_at)}</span>
                    </div>
                    {fb.comment && <p className="mt-2 text-sm text-on-surface">{fb.comment}</p>}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'comments' && (
        <div className="space-y-6">
          <div className="bg-surface-container-low rounded-xl border border-outline-variant/10 p-4 sm:p-6">
            <h2 className="font-headline text-base sm:text-lg font-black uppercase tracking-tight text-on-surface mb-1">Comments</h2>
            <p className="text-sm text-on-surface-variant mb-4">Feedback and conversations from teachers and admins</p>
            {commentsError && (
              <div className="mb-4 flex flex-col gap-3 rounded-lg border border-error/30 bg-error-container/20 p-3 text-sm text-on-error-container sm:flex-row sm:items-center sm:justify-between" role="alert">
                <span>Comments could not be loaded. Please try again.</span>
                <Button variant="outline" size="sm" onClick={loadComments} disabled={isLoadingComments}>Retry</Button>
              </div>
            )}
            <CommentFeed
              comments={comments}
              currentUser={user}
              isLoading={isLoadingComments}
              onRefresh={loadComments}
              onReplySubmit={async (parentId, content) => {
                if (!user) return;
                await commentsApi.create({ content, parent_comment_id: parentId }, user.user_uuid);
                loadComments();
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
