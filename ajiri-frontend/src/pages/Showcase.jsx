import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BadgeCheck,
  FileText,
  Info,
  ShieldCheck,
  Sparkles,
  Wallet,
} from 'lucide-react'
import { Button, Card } from '../components/ui'

const FEATURES = [
  [
    FileText,
    'A CV you control',
    'Add your experience, education and skills. Review the draft, approve it yourself and download your CV as a Word document.',
  ],
  [
    BadgeCheck,
    'Current vacancies only',
    'Jobs without current availability evidence stay hidden. An old feed entry is not presented as a newly verified opportunity.',
  ],
  [
    Wallet,
    'Free to apply',
    'Ajiri does not charge job seekers to browse or apply. Paid plans are previews; no subscription starts when you create an account.',
  ],
]

const STEPS = [
  'Create an account and read the privacy notice before agreeing.',
  'Save your profile, then open CV builder and enter your information.',
  'Save and preview, approve the exact revision, then download it.',
]

// Public introduction only: no account, document or job API is requested here.
// see docs/CONCEPTS.md#public-showcase-journey
export default function Showcase() {
  return (
    <div className="stack page-stack">
      <section className="hero stack">
        <span className="eyebrow">
          <Sparkles size={14} aria-hidden="true" />
          AJIRI KENYA · EARLY ACCESS
        </span>
        <h1>
          Build your CV.{' '}
          <span className="text-accent">Prepare your next application.</span>
        </h1>
        <p className="lead">
          Turn your own information into a CV, check every detail and download
          the version you approve. Take the next step at your own pace.
        </p>
        <div className="flex flex-wrap gap-3">
          <Button asChild size="lg">
            <Link to="/register">
              Create a free account
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </Button>
          <Button asChild size="lg" variant="outline">
            <Link to="/login">Log in to Ajiri</Link>
          </Button>
        </div>
        <p className="muted icon-text text-sm">
          <ShieldCheck size={16} aria-hidden="true" />
          No payment details needed. No application fee.
        </p>
      </section>
      <div className="plans-grid">
        {FEATURES.map(([Icon, title, text]) => (
          <Card key={title} className="feature-card">
            <span className="feature-icon">
              <Icon size={22} aria-hidden="true" />
            </span>
            <h2>{title}</h2>
            <p className="muted">{text}</p>
          </Card>
        ))}
      </div>
      <Card className="stack p-6 sm:p-8">
        <h2>Start with your CV</h2>
        <ol className="steps">
          {STEPS.map((step, index) => (
            <li key={step}>
              <span className="step-number" aria-hidden="true">
                {index + 1}
              </span>
              {step}
            </li>
          ))}
        </ol>
        <p className="muted">
          Your profile and documents stay private to your account. Creating a CV
          does not submit a job application or give permission to send email.
        </p>
      </Card>
      <Card className="stack p-6 sm:p-8">
        <h2 className="icon-text">
          <Info size={20} aria-hidden="true" className="text-accent" />
          What to expect in early access
        </h2>
        <p>
          CV building is available after registration. You can build your CV
          without requesting an email verification link.
        </p>
        <p>
          Vacancies depend on current evidence; there may be no active jobs to
          show. Application preparation also needs an eligible vacancy and a
          verified email.
        </p>
        <p>
          Account email delivery and employer onboarding are being piloted.
          Verification may not yet be available for every account. Application
          email delivery is not generally enabled; employer website submissions
          remain your action.
        </p>
        <p>No job, interview or employment outcome is guaranteed.</p>
        <Link to="/employer-guide">How employer review works</Link>
      </Card>
    </div>
  )
}
