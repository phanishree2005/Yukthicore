export function YuktiLogo({ size = 28 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="YUKTICORE Logo"
    >
      <rect
        x="1.5"
        y="1.5"
        width="33"
        height="33"
        rx="8"
        fill="#0D1318"
        stroke="#059669"
        strokeWidth="1.5"
      />
      <path
        d="M18 7L27 12.2V23.8L18 29L9 23.8V12.2L18 7Z"
        stroke="#34D399"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <path
        d="M12.5 14L18 18.5L23.5 14M18 18.5V25.5"
        stroke="#38BDF8"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="18" cy="18.5" r="2" fill="#34D399" />
    </svg>
  );
}
