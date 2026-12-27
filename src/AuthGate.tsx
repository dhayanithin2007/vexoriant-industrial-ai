import { useEffect, useState, type FormEvent } from 'react';
import { createClient, type Session } from '@supabase/supabase-js';
import App from './App';

const url = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined;
const supabase = url && anonKey ? createClient(url, anonKey) : null;

export default function AuthGate() {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(Boolean(supabase));
  const [mode, setMode] = useState<'signin' | 'signup'>('signin');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [resetMode, setResetMode] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setLoading(false);
    });
    const { data: listener } = supabase.auth.onAuthStateChange((_event, next) => setSession(next));
    return () => listener.subscription.unsubscribe();
  }, []);

  if (!supabase) return <App />;
  if (loading) return <div className="auth-screen"><div className="auth-card"><div className="auth-mark">V</div><h1>Connecting securely</h1><p>Checking your VEXORIANT workspace session…</p></div></div>;

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!supabase) return;
    setBusy(true); setMessage('');
    const result = resetMode ? await supabase.auth.resetPasswordForEmail(email, { redirectTo: window.location.origin }) : mode === 'signin'
      ? await supabase.auth.signInWithPassword({ email, password })
      : await supabase.auth.signUp({ email, password, options: { data: { full_name: name } } });
    setBusy(false);
    if (result.error) setMessage(result.error.message);
    else if (resetMode) { setMessage('Password reset email sent if this account exists.'); setResetMode(false); }
    else if (mode === 'signup' && !result.data.session) setMessage('Account created. Check your email to confirm your address, then sign in.');
    else setMessage('Secure session established.');
  }

  if (session) return <App accessToken={session.access_token} onSignOut={() => { void supabase?.auth.signOut(); setEmail(''); setPassword(''); setMessage(''); setMode('signin'); }} />;

  return <div className="auth-screen"><form className="auth-card" onSubmit={submit}>
    <div className="auth-mark">V</div><div className="auth-eyebrow">VEXORIANT TECHNOLOGIES</div>
    <h1>{resetMode ? 'Reset your password' : mode === 'signin' ? 'Welcome back' : 'Create your workspace account'}</h1>
    <p>Secure access to your industrial monitoring workspace.</p>
    {!resetMode && mode === 'signup' && <label>Full name<input value={name} onChange={e=>setName(e.target.value)} required placeholder="Your name"/></label>}
    <label>Email address<input type="email" value={email} onChange={e=>setEmail(e.target.value)} required placeholder="name@company.com"/></label>
    {!resetMode && <label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required minLength={8} placeholder="At least 8 characters"/></label>}
    {message && <div className="auth-message">{message}</div>}
    <button className="auth-submit" disabled={busy}>{busy ? 'Please wait…' : resetMode ? 'Send reset email' : mode === 'signin' ? 'Sign in' : 'Create account'}</button>
    {mode==='signin'&&!resetMode&&<button type="button" className="auth-switch" onClick={()=>setResetMode(true)}>Forgot password?</button>}
    {resetMode&&<button type="button" className="auth-switch" onClick={()=>setResetMode(false)}>Back to sign in</button>}
    <button type="button" className="auth-switch" onClick={()=>{setResetMode(false);setMode(mode==='signin'?'signup':'signin');setMessage('')}}>{mode==='signin'?'New to VEXORIANT? Create an account':'Already registered? Sign in'}</button>
  </form></div>;
}
