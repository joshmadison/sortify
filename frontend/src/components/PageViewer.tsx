import { useEffect, useRef } from 'react'
import { api } from '../api'
import { ChevronLeft, ChevronRight, XIcon } from './Icons'

interface Props {
  jobId: string
  pages: number[]
  index: number
  onIndexChange: (index: number) => void
  onClose: () => void
}

/** Modal page viewer. Arrow keys flip pages, Escape closes. */
function PageViewer({ jobId, pages, index, onIndexChange, onClose }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const page = pages[index]
  const hasPrev = index > 0
  const hasNext = index < pages.length - 1

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog && !dialog.open) dialog.showModal()
  }, [])

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === 'ArrowLeft' && hasPrev) onIndexChange(index - 1)
      if (event.key === 'ArrowRight' && hasNext) onIndexChange(index + 1)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [index, hasPrev, hasNext, onIndexChange])

  return (
    <dialog
      ref={dialogRef}
      className="viewer"
      aria-label={`Page ${page}`}
      onClose={onClose}
      onClick={(event) => {
        // Clicking the backdrop closes the viewer.
        if (event.target === event.currentTarget) dialogRef.current?.close()
      }}
    >
      <div className="viewer-bar">
        <span className="viewer-title">
          Page <span className="mono">{page}</span>
          {pages.length > 1 ? (
            <span className="text-3 mono">
              {' '}
              · {index + 1}/{pages.length}
            </span>
          ) : null}
        </span>
        <span className="viewer-keys text-3">
          <kbd>←</kbd>
          <kbd>→</kbd> flip · <kbd>Esc</kbd> close
        </span>
        <div className="viewer-controls">
          <button
            className="icon-btn"
            disabled={!hasPrev}
            onClick={() => onIndexChange(index - 1)}
            aria-label="Previous page"
          >
            <ChevronLeft />
          </button>
          <button
            className="icon-btn"
            disabled={!hasNext}
            onClick={() => onIndexChange(index + 1)}
            aria-label="Next page"
          >
            <ChevronRight />
          </button>
          <button
            className="icon-btn"
            onClick={() => dialogRef.current?.close()}
            aria-label="Close"
          >
            <XIcon />
          </button>
        </div>
      </div>
      <div className="viewer-stage">
        <img src={api.pageUrl(jobId, page)} alt={`Page ${page}`} />
      </div>
    </dialog>
  )
}

export default PageViewer
