export function ErrorState({ error }) {
  return (
    <div className="error-state" role="alert">
      <div>
        <strong>Backend connection unavailable</strong>
        <p>{error.message} Start the FastAPI server and refresh this page.</p>
      </div>
    </div>
  )
}
