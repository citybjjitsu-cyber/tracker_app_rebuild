'use client';

import { FormEvent, Suspense, useEffect, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { gymLocationsApi, publicSignupApi } from '@/lib/api';
import type { GymLocation } from '@/types';

function JoinForm() {
  const searchParams = useSearchParams();
  const requestedGymId = Number(searchParams.get('gym_id') || 0);
  const [gyms, setGyms] = useState<GymLocation[]>([]);
  const [selectedGymId, setSelectedGymId] = useState(0);
  const [gym, setGym] = useState<GymLocation | null>(null);
  const [form, setForm] = useState({ first_name: '', last_name: '', email: '', password: '', confirmPassword: '', pin: '', website: '' });
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    gymLocationsApi.list().then((availableGyms) => {
      setGyms(availableGyms);
      const matchingGym = availableGyms.find((item) => item.id === requestedGymId);
      const defaultGym = matchingGym || (availableGyms.length === 1 ? availableGyms[0] : null);
      setSelectedGymId(defaultGym?.id || 0);
      setGym(defaultGym || null);
      if (!defaultGym) setError(availableGyms.length ? 'Choose your gym to continue.' : 'We could not load a valid gym.');
    }).catch(() => setError('We could not load this gym.'));
  }, [requestedGymId]);

  const selectGym = (value: string) => {
    const nextGym = gyms.find((item) => item.id === Number(value)) || null;
    setSelectedGymId(nextGym?.id || 0);
    setGym(nextGym);
    setError('');
  };

  const update = (field: keyof typeof form, value: string) => setForm((current) => ({ ...current, [field]: value }));

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError('');
    if (!selectedGymId || !gym) return setError('Choose a valid gym before submitting.');
    if (form.password !== form.confirmPassword) return setError('Passwords do not match.');
    setSubmitting(true);
    try {
      const result = await publicSignupApi.submit({ gym_id: selectedGymId, first_name: form.first_name, last_name: form.last_name, email: form.email, password: form.password, pin: form.pin, website: form.website });
      setMessage(result.message);
    } catch (err: unknown) {
      setError((err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || 'We could not submit your request.');
    } finally {
      setSubmitting(false);
    }
  }

  if (message) return <main className="min-h-screen bg-slate-950 px-4 py-16 text-center text-white"><div className="mx-auto max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8"><h1 className="text-2xl font-bold">Request received</h1><p className="mt-4 text-slate-300">{message} An admin will review it before you can sign in.</p></div></main>;

  return (
    <main className="min-h-screen bg-slate-950 px-4 py-10 text-white">
      <div className="mx-auto max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-xl">
        <h1 className="text-2xl font-bold">Join CKB Tracker</h1>
        <p className="mt-2 text-sm text-slate-300">{gym ? `Request access to ${gym.name}.` : 'Complete the form to request access.'}</p>
        <form onSubmit={submit} className="mt-6 space-y-4">
          {gyms.length > 1 && <select value={selectedGymId || ''} onChange={(e) => selectGym(e.target.value)} className="w-full rounded-lg bg-slate-800 p-3" required><option value="">Choose your gym</option>{gyms.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select>}
          <div className="grid grid-cols-2 gap-3"><input required placeholder="First name" value={form.first_name} onChange={(e) => update('first_name', e.target.value)} className="rounded-lg bg-slate-800 p-3" /><input required placeholder="Last name" value={form.last_name} onChange={(e) => update('last_name', e.target.value)} className="rounded-lg bg-slate-800 p-3" /></div>
          <input required type="email" placeholder="Email" value={form.email} onChange={(e) => update('email', e.target.value)} className="w-full rounded-lg bg-slate-800 p-3" />
          <input required type="password" minLength={8} placeholder="Password" value={form.password} onChange={(e) => update('password', e.target.value)} className="w-full rounded-lg bg-slate-800 p-3" />
          <p className="text-xs text-slate-400">Use 8+ characters with uppercase, lowercase, a number, and a symbol.</p>
          <input required type="password" minLength={8} placeholder="Confirm password" value={form.confirmPassword} onChange={(e) => update('confirmPassword', e.target.value)} className="w-full rounded-lg bg-slate-800 p-3" />
          <input required inputMode="numeric" pattern="[0-9]{4,8}" minLength={4} maxLength={8} placeholder="4-8 digit kiosk PIN" value={form.pin} onChange={(e) => update('pin', e.target.value.replace(/\D/g, '').slice(0, 8))} className="w-full rounded-lg bg-slate-800 p-3" />
          <input tabIndex={-1} autoComplete="off" aria-hidden="true" value={form.website} onChange={(e) => update('website', e.target.value)} className="hidden" />
          {error && <p className="text-sm text-red-400">{error}</p>}
          <button disabled={submitting} className="w-full rounded-lg bg-amber-400 px-4 py-3 font-semibold text-slate-950 disabled:opacity-50">{submitting ? 'Sending...' : 'Request access'}</button>
        </form>
      </div>
    </main>
  );
}

export default function JoinPage() {
  return <Suspense fallback={<main className="min-h-screen bg-slate-950 px-4 py-16 text-center text-white">Loading...</main>}><JoinForm /></Suspense>;
}
