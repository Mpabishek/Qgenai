const iconShapes = {
  overview: (
    <>
      <path d="m3.5 10 8.5-7 8.5 7" />
      <path d="M5.5 9v10.5h13V9M9 19.5v-6h4v6" />
    </>
  ),
  practice: (
    <>
      <path d="M4 4.5h11a3 3 0 0 1 3 3v12H7a3 3 0 0 1-3-3z" />
      <path d="M7 19.5v-12a3 3 0 0 1 3-3M8.5 10h6M8.5 13h6" />
    </>
  ),
  tutor: (
    <>
      <path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H6l-3 2v-9.5A7.5 7.5 0 0 1 10.5 4H12" />
      <path d="M16.5 2.5v5M14 5h5" />
    </>
  ),
  analytics: (
    <path d="M4 19V10M10 19V5M16 19v-7M22 19H2" />
  ),
}

export default function AppIcon({ name }) {
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {iconShapes[name] || iconShapes.overview}
    </svg>
  )
}
