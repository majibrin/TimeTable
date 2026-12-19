import JadwalLogo from './JadwalLogo';

export default function GenerationMonitor({ job, onClose }) {
  if (!job) return null;

  const metrics = job.metrics || {};
  const running = ['QUEUED', 'RUNNING'].includes(job.status);

  const progress = Math.min(
    100,
    Math.max(0, Number(metrics.progress || 0))
  );

  const items = [
    ['Hard conflicts', metrics.hard_conflicts],
    ['Soft conflicts', metrics.soft_conflicts],
    ['Energy score', metrics.energy],
    ['Temperature', metrics.temperature?.toFixed(4)],
    ['Iterations', metrics.iteration],
    ['Elapsed time',
      metrics.elapsed_seconds == null
        ? null
        : `${metrics.elapsed_seconds}s`
    ],
  ];

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/75 flex items-center justify-center p-4">
      <section
        role="dialog"
        aria-modal="true"
        aria-label="Generation monitor"
        className="bg-white rounded-xl shadow-2xl w-full max-w-lg p-5 sm:p-6 max-h-[90vh] overflow-y-auto"
      >
        <header className="flex items-center gap-4">
          <JadwalLogo
            size={56}
            animated={running}
          />

          <div className="min-w-0">
            <p className="text-[10px] font-bold tracking-widest text-indigo-600">
              JADWAL / OPTIMIZATION ENGINE
            </p>

            <h2 className="text-xl font-bold text-slate-900 mt-2">
              {running
                ? 'Generating timetable'
                : job.status === 'COMPLETED'
                  ? 'Optimization completed'
                  : 'Generation failed'}
            </h2>
          </div>
        </header>

        <div className="flex justify-between text-xs mt-5 mb-2">
          <span>{job.status}</span>
          <span>{progress}%</span>
        </div>

        <div
          role="progressbar"
          aria-valuenow={progress}
          aria-valuemin={0}
          aria-valuemax={100}
          className="h-2 bg-slate-200 rounded-full overflow-hidden"
        >
          <div
            className="h-full bg-indigo-600 transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-5">
          {items.map(([label, value]) => (
            <div
              key={label}
              className="border border-slate-200 rounded-lg p-3"
            >
              <p className="text-xs text-slate-500">
                {label}
              </p>
              <p className={`text-xl font-bold mt-1 ${
                label === 'Hard conflicts' && value > 0
                  ? 'text-red-600'
                  : 'text-slate-900'
              }`}>
                {value ?? '—'}
              </p>
            </div>
          ))}
        </div>

        {job.error && (
          <p className="mt-4 text-sm text-red-600">
            {job.error}
          </p>
        )}

        {job.status === 'COMPLETED' && (
          <p className="mt-4 text-sm text-slate-600">
            {metrics.hard_conflicts === 0
              ? 'Draft ready for review.'
              : 'Hard conflicts remain. Publication is blocked.'}
          </p>
        )}

        <p className="mt-4 text-xs text-slate-500">
          Simulated Annealing · Live engine metrics
        </p>

        {!running && (
          <button
            onClick={onClose}
            className="mt-5 w-full py-2 rounded-lg bg-indigo-600 text-white text-sm font-bold"
          >
            CLOSE MONITOR
          </button>
        )}
      </section>
    </div>
  );
}
