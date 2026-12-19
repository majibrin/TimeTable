import React from 'react';
import './JadwalLogo.css';

export default function JadwalLogo({
  size = 48,
  animated = false,
  light = false,
  className = '',
}) {
  const primary = light ? '#F8FAFC' : '#0F172A';
  const accent = '#4F46E5';
  const highlighted = [0, 1, 4, 8];

  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 120 120"
      width={size}
      height={size}
      role="img"
      aria-label="Jadwal"
      className={`jadwal-logo ${
        animated ? 'jadwal-logo--animated' : ''
      } ${className}`}
    >
      <path
        d="M57 8 H106 V76
           C106 99 93 113 72 113
           H36 C23 113 16 105 16 95
           H68 C79 95 86 88 86 76
           V24 H39 L53 10 Q55 8 57 8Z"
        fill={primary}
      />

      {Array.from({ length: 9 }, (_, index) => (
        <rect
          key={index}
          x={16 + (index % 3) * 23}
          y={30 + Math.floor(index / 3) * 20}
          width="20"
          height="17"
          rx="3"
          fill={
            highlighted.includes(index)
              ? accent
              : primary
          }
          className="jadwal-logo__tile"
          style={{
            animationDelay: `${index * 120}ms`,
          }}
        />
      ))}
    </svg>
  );
}
