import React from 'react'
import PrimaryButton from './PrimaryButton.jsx'

export default function ProcessingError({
  message,
  onRetry,
  onHome,
  onAction,
  actionLabel,
  title = 'Clipping stopped',
  retryLabel = 'Retry Pass 1',
  inline = false,
  retrying = false,
  children,
}) {
  return (
    <section className={`pickleiq-processing-error${inline ? ' is-inline' : ''}`}
      role="alert" aria-labelledby="pickleiq-error-title">
      <h2 id="pickleiq-error-title">{title}</h2>
      <p>{message}</p>
      <div>
        {onAction && (
          <PrimaryButton onClick={onAction}>
            {actionLabel}
          </PrimaryButton>
        )}
        {onRetry && (
          onAction ? (
            <button type="button" className="pickleiq-secondary-button" onClick={onRetry} disabled={retrying}>
              {retrying ? 'Retrying…' : retryLabel}
            </button>
          ) : (
            <PrimaryButton onClick={onRetry} disabled={retrying} aria-busy={retrying}>
              {retrying ? 'Retrying…' : retryLabel}
            </PrimaryButton>
          )
        )}
        <button type="button" className="pickleiq-secondary-button" onClick={onHome}>Return home</button>
      </div>
      {children}
    </section>
  )
}

