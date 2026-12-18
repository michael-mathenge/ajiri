import { lazy, Suspense, useState } from 'react'
import {
  Button as HeroButton,
  buttonVariants,
  Card as HeroCard,
  Chip,
  Input as HeroInput,
  Pagination as HeroPagination,
  Skeleton as HeroSkeleton,
  TextArea,
} from '@heroui/react'
import { ToastContext } from '../hooks/useToast'
import { Slot } from '@radix-ui/react-slot'
import { SearchX } from 'lucide-react'
import { cn } from '../lib/utils'

// Pages keep Ajiri's variant names; HeroUI supplies the look.
// see docs/CONCEPTS.md#heroui-primitives
const HERO_VARIANT = { default: 'primary', outline: 'outline', ghost: 'ghost' }
// HeroUI buttons are 36px and never wrap; Ajiri keeps 44px touch targets and
// lets long labels wrap inside narrow phone layouts.
const TOUCH = 'h-auto min-h-11 max-w-full whitespace-normal'

// Slot keeps a linked button as one accessible anchor, rather than nested controls.
// see docs/CONCEPTS.md#composable-ui
export function Button({
  asChild = false,
  variant = 'default',
  size,
  className,
  ...props
}) {
  if (asChild)
    return (
      <Slot
        className={cn(
          buttonVariants({ variant: HERO_VARIANT[variant], size }),
          TOUCH,
          className
        )}
        {...props}
      />
    )
  const { disabled, type = 'button', ...rest } = props
  return (
    <HeroButton
      type={type}
      variant={HERO_VARIANT[variant]}
      size={size}
      isDisabled={disabled}
      className={cn(TOUCH, className)}
      {...rest}
    />
  )
}
export function Input(props) {
  return <HeroInput fullWidth {...props} />
}
// HeroUI's Select is a custom listbox, not a native control; the native select
// keeps keyboard, autofill and test behaviour and takes HeroUI's field styling.
export function Select({ className, ...props }) {
  return <select className={cn('input w-full', className)} {...props} />
}
export function Textarea({ className, ...props }) {
  return <TextArea fullWidth className={cn('min-h-30', className)} {...props} />
}
export function Card(props) {
  return <HeroCard {...props} />
}
Card.Header = HeroCard.Header
Card.Content = HeroCard.Content
Card.Footer = HeroCard.Footer
Card.Description = HeroCard.Description

// One heading pattern for every page: eyebrow, h1, lead and actions.
// see docs/CONCEPTS.md#heroui-visual-theme
export function PageHeader({ eyebrow, title, lead, actions, headingRef }) {
  return (
    <div className="page-header">
      <div className="page-header-text">
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h1 ref={headingRef} tabIndex={headingRef ? -1 : undefined}>
          {title}
        </h1>
        {lead && <p className="lead">{lead}</p>}
      </div>
      {actions && <div className="page-header-actions">{actions}</div>}
    </div>
  )
}
export function Badge({ children, color = 'default', ...props }) {
  return (
    <Chip color={color} variant="soft" {...props}>
      <Chip.Label>{children}</Chip.Label>
    </Chip>
  )
}
export function MatchScore({ score }) {
  if (score == null) return null
  return (
    <Badge color={score >= 70 ? 'accent' : 'default'}>
      {score}% skill match
    </Badge>
  )
}
export function ApplicationStatus({ status }) {
  const labels = {
    draft: 'Draft',
    ready_for_review: 'Ready for review',
    sent: 'Sent',
    dismissed: 'Dismissed',
  }
  return (
    <Badge color={status === 'sent' ? 'accent' : 'default'}>
      {labels[status] || status}
    </Badge>
  )
}
export function Skeleton(props) {
  return <HeroSkeleton aria-hidden="true" {...props} />
}
export function LoadingState({ label = 'Loading…' }) {
  return (
    <div role="status" aria-label={label} className="stack">
      <span className="sr-only">{label}</span>
      {[1, 2, 3].map((i) => (
        <Card key={i}>
          <Skeleton className="h-5 w-2/3" />
          <Skeleton className="mt-4 h-4 w-1/2" />
          <Skeleton className="mt-4 h-4 w-1/3" />
        </Card>
      ))}
    </div>
  )
}
export function EmptyState({ title, children, action }) {
  return (
    <Card className="empty-state">
      <span className="feature-icon size-16! rounded-2xl!">
        <SearchX size={30} aria-hidden="true" />
      </span>
      <h2>{title}</h2>
      <p className="muted">{children}</p>
      {action}
    </Card>
  )
}
export function ErrorState({ children, onRetry }) {
  return (
    <Card className="error-panel" role="alert">
      <h2>Something went wrong</h2>
      <p>{children}</p>
      {onRetry && (
        <Button variant="outline" onClick={onRetry}>
          Try again
        </Button>
      )}
    </Card>
  )
}
export function Pagination({ page, hasNext, hasPrevious, onChange }) {
  return (
    <HeroPagination className="mt-6">
      <HeroPagination.Summary>
        <span aria-live="polite">Page {page}</span>
      </HeroPagination.Summary>
      <HeroPagination.Content>
        <HeroPagination.Item>
          <HeroPagination.Previous
            className={TOUCH}
            isDisabled={!hasPrevious}
            onPress={() => onChange(page - 1)}
          >
            <HeroPagination.PreviousIcon />
            <span>Previous</span>
          </HeroPagination.Previous>
        </HeroPagination.Item>
        <HeroPagination.Item>
          <HeroPagination.Next
            className={TOUCH}
            isDisabled={!hasNext}
            onPress={() => onChange(page + 1)}
          >
            <span>Next</span>
            <HeroPagination.NextIcon />
          </HeroPagination.Next>
        </HeroPagination.Item>
      </HeroPagination.Content>
    </HeroPagination>
  )
}
// Notifications need their primitives only after an action produces a toast.
// see docs/CONCEPTS.md#schema-forms
const ToastMessage = lazy(() => import('./ToastMessage'))

export function ToastProvider({ children }) {
  const [toast, setToast] = useState(null)
  return (
    <ToastContext.Provider
      value={(title, description) =>
        setToast({ title, description, key: Date.now() })
      }
    >
      {children}
      {toast && (
        <Suspense fallback={null}>
          <ToastMessage toast={toast} />
        </Suspense>
      )}
    </ToastContext.Provider>
  )
}
