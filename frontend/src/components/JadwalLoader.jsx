import React from 'react';
import JadwalLogo from './JadwalLogo';

export default function JadwalLoader({
  message = 'Loading workspace...',
  fullscreen = false,
}) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={`flex flex-col items-center justify-center
        gap-4 bg-slate-50 p-8
        ${fullscreen ? 'min-h-screen' : 'min-h-[200px]'}`}
    >
      <JadwalLogo size={80} animated />

      <div className="text-center">
        <h2 className="text-xl font-black tracking-[0.25em] text-slate-900">
          JADWAL
        </h2>

        <p className="mt-2 text-[10px] font-semibold uppercase tracking-[0.2em] text-indigo-600">
          Optimizing Order
        </p>

        <p className="mt-4 text-sm text-slate-500">
          {message}
        </p>
      </div>
    </div>
  );
}
