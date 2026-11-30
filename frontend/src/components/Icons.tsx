import type { SVGProps } from 'react'

type IconProps = SVGProps<SVGSVGElement>

function Base({ children, ...props }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      width="1em"
      height="1em"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...props}
    >
      {children}
    </svg>
  )
}

export function ChevronRight(props: IconProps) {
  return (
    <Base {...props}>
      <path d="m9 6 6 6-6 6" />
    </Base>
  )
}

export function ChevronLeft(props: IconProps) {
  return (
    <Base {...props}>
      <path d="m15 6-6 6 6 6" />
    </Base>
  )
}

export function UploadIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="M12 15V4" />
      <path d="m7 9 5-5 5 5" />
      <path d="M5 15v3a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-3" />
    </Base>
  )
}

export function DocIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" />
      <path d="M14 3v5h5" />
      <path d="M9 13h6M9 17h4" />
    </Base>
  )
}

export function CheckIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="m5 12.5 4.5 4.5L19 7.5" />
    </Base>
  )
}

export function XIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="M6 6l12 12M18 6 6 18" />
    </Base>
  )
}

export function DownloadIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="M12 4v11" />
      <path d="m7 10 5 5 5-5" />
      <path d="M5 20h14" />
    </Base>
  )
}

export function SendIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="M21 3 10 14" />
      <path d="m21 3-7 18-4-7-7-4z" />
    </Base>
  )
}

export function TrashIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="M4 7h16M10 11v6M14 11v6" />
      <path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12" />
      <path d="M9 7V4h6v3" />
    </Base>
  )
}

export function GearIcon(props: IconProps) {
  return (
    <Base {...props}>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z" />
    </Base>
  )
}

export function RefreshIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="M20 11a8 8 0 0 0-14.3-4.9L4 8" />
      <path d="M4 4v4h4" />
      <path d="M4 13a8 8 0 0 0 14.3 4.9L20 16" />
      <path d="M20 20v-4h-4" />
    </Base>
  )
}

/** Fraunces Bold "S" (opsz 72), outlined and fitted to the 64 grid. */
const LOGO_S =
  'M32.53 46.92Q31.3 46.92 30.46 46.61Q29.63 46.29 29.11 45.97Q28.6 45.66 28.35 45.66Q28.11 45.66 27.85 45.86Q27.59 46.06 27.31 46.33Q27.03 46.59 26.76 46.8Q26.5 47 26.25 47Q26 47 25.81 46.83Q25.62 46.67 25.55 46.32L24.55 40.39Q24.51 40.13 24.61 39.95Q24.71 39.78 24.94 39.7Q25.2 39.6 25.4 39.7Q25.6 39.81 25.75 40.1Q26.92 42.34 27.98 43.57Q29.05 44.8 30.08 45.28Q31.1 45.76 32.11 45.76Q33.57 45.76 34.43 45.02Q35.29 44.27 35.3 42.85Q35.3 41.94 34.9 41.21Q34.5 40.48 33.46 39.84Q32.41 39.2 30.46 38.58Q28.08 37.8 26.64 36.8Q25.21 35.79 24.57 34.47Q23.93 33.15 23.93 31.43Q23.93 29.55 24.86 28.12Q25.79 26.69 27.47 25.88Q29.16 25.08 31.39 25.08Q32.63 25.08 33.46 25.33Q34.29 25.59 34.82 25.85Q35.36 26.11 35.7 26.11Q36 26.11 36.35 25.84Q36.71 25.56 37.07 25.28Q37.44 25 37.78 25Q38.04 25 38.22 25.17Q38.41 25.33 38.53 25.77L40.03 31.58Q40.12 31.88 40.02 32.11Q39.92 32.33 39.68 32.42Q39.42 32.5 39.22 32.39Q39.02 32.29 38.88 32.04Q37.63 29.77 36.45 28.51Q35.28 27.25 34.15 26.74Q33.02 26.24 31.91 26.24Q30.52 26.24 29.69 27.09Q28.85 27.93 28.85 29.34Q28.85 30.26 29.23 31.01Q29.61 31.76 30.61 32.43Q31.62 33.1 33.49 33.77Q35.93 34.63 37.35 35.62Q38.78 36.61 39.4 37.85Q40.02 39.09 40.02 40.68Q40.02 42.41 39.13 43.83Q38.24 45.25 36.56 46.09Q34.89 46.92 32.53 46.92Z'

/**
 * Sortify logo "Folder monogram": a forest-green file folder carrying a
 * serif "S" in kraft, with an orange file tab on top.
 * Geometry on a 64 grid – see docs/06-Branding-and-Marketing.md.
 */
export function LogoMark({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 64 64" aria-hidden="true">
      <path
        d="M8 18a4 4 0 0 1 4-4h14l5 5h21a4 4 0 0 1 4 4v25a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4z"
        fill="#1F4D43"
      />
      <path d="M26 14l5 5h9v-1a4 4 0 0 0-4-4z" fill="#E0702B" />
      <path d={LOGO_S} fill="#F3EBDD" />
    </svg>
  )
}

export function ExpandIcon(props: IconProps) {
  return (
    <Base {...props}>
      <path d="M15 4h5v5M9 20H4v-5M20 4l-6 6M4 20l6-6" />
    </Base>
  )
}
