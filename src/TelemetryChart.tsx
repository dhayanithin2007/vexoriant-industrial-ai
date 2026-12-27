import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

type Point = { time: string; temperature: number; vibration: number };

export default function TelemetryChart({ history }: { history: Point[] }) {
  return (
    <ResponsiveContainer width="100%" height={210}>
      <AreaChart data={history}>
        <defs>
          <linearGradient id="tempFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#35c6a1" stopOpacity={0.25} />
            <stop offset="100%" stopColor="#35c6a1" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#26364a" strokeDasharray="3 5" vertical={false} />
        <XAxis dataKey="time" tick={{ fill: '#71839a', fontSize: 11 }} axisLine={false} tickLine={false} />
        <YAxis tick={{ fill: '#71839a', fontSize: 11 }} axisLine={false} tickLine={false} width={35} />
        <Tooltip contentStyle={{ background: '#111e2e', border: '1px solid #2a3b50', borderRadius: 10, color: '#eaf2fb' }} />
        <Area type="monotone" dataKey="temperature" stroke="#35c6a1" fill="url(#tempFill)" strokeWidth={2} name="Temperature" />
      </AreaChart>
    </ResponsiveContainer>
  );
}
