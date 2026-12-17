import { useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import apiClient from '../api/client'
import { useApiQuery } from '../hooks/useApiQuery'
import FormErrors from '../components/FormErrors'
import {
  Button,
  Card,
  ErrorState,
  Input,
  LoadingState,
  Textarea,
} from '../components/ui'
import { Checkbox, Label, TextField } from '@heroui/react'
import { apiErrors } from '../lib/errors'
import { validateCV } from '../lib/cv'

const MIN_SKILLS = 3
const ENTRY_SECTIONS = [
  ['employment', 'Work experience', (e) => [e.title, e.organisation]],
  ['education', 'Education', (e) => [e.qualification, e.institution]],
  ['certifications', 'Certifications', (e) => [e.name, e.issuer]],
  ['projects', 'Projects', (e) => [e.name, e.organisation]],
]
const FIELDS = [
  ['name', 'Full name', 'contact.name', 'name'],
  ['phone', 'Phone number', 'contact.phone', 'tel'],
  [
    'location',
    'Location (town or county)',
    'contact.location',
    'address-level2',
  ],
  ['headline', 'Professional headline', 'headline', 'organization-title'],
]

function fromProfile(profile) {
  return {
    schema_version: 1,
    contact: {
      name: profile.full_name || '',
      email: '',
      phone: profile.phone_number || '',
      location: profile.location || '',
    },
    headline: profile.headline || '',
    summary: profile.bio || '',
    skills: profile.skills.map((skill) => skill.name),
  }
}

function formValues(content) {
  return {
    name: content.contact?.name || '',
    phone: content.contact?.phone || '',
    location: content.contact?.location || '',
    headline: content.headline || '',
    summary: content.summary || '',
    skills: (content.skills || []).join(', '),
  }
}

function missingFields(values, skills) {
  const errors = {}
  if (!values.name.trim()) errors.name = ['Enter your full name.']
  if (!values.location.trim()) errors.location = ['Enter where you are based.']
  if (!values.headline.trim())
    errors.headline = ['Add a short headline, for example "Accountant".']
  if (skills.length < MIN_SKILLS)
    errors.skills = [`List at least ${MIN_SKILLS} skills, separated by commas.`]
  return errors
}

// Profile-first journey: nothing extracted is saved until the seeker confirms.
// see docs/CONCEPTS.md#profile-first-onboarding
function Review({ initial, review, warnings, notice, onBack }) {
  const [values, setValues] = useState(() => formValues(initial))
  const [included, setIncluded] = useState(
    () =>
      new Set(
        ENTRY_SECTIONS.flatMap(([key]) => (initial[key] || []).map((e) => e.id))
      )
  )
  const [errors, setErrors] = useState({})
  const [saving, setSaving] = useState(false)
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const location = useLocation()
  const flagged = new Set(review)
  const change = (event) =>
    setValues((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }))
  const toggle = (id) =>
    setIncluded((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  const save = async (event) => {
    event.preventDefault()
    if (saving) return
    const skills = [
      ...new Set(
        values.skills
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
      ),
    ]
    const missing = missingFields(values, skills)
    setErrors(missing)
    if (Object.keys(missing).length) return
    const content = {
      ...initial,
      contact: {
        ...initial.contact,
        name: values.name.trim(),
        phone: values.phone.trim(),
        location: values.location.trim(),
      },
      headline: values.headline.trim(),
      summary: values.summary.trim(),
      skills,
    }
    ENTRY_SECTIONS.forEach(([key]) => {
      if (content[key])
        content[key] = content[key].filter((e) => included.has(e.id))
    })
    setSaving(true)
    try {
      const { data } = await apiClient.post('/profiles/me/onboarding/', {
        content,
      })
      // Update the cached profile first so the job-route guard sees the new status.
      queryClient.setQueryData(['api', '/profiles/me/'], (old) =>
        old ? { ...old, onboarding: data } : old
      )
      await queryClient.invalidateQueries({ queryKey: ['api'] })
      if (!data.is_ready) {
        setErrors({ detail: ['Some required details are still missing.'] })
        return
      }
      const from = location.state?.from
      navigate(
        typeof from === 'string' &&
          from.startsWith('/') &&
          !from.startsWith('//')
          ? from
          : '/',
        { replace: true }
      )
    } catch (error) {
      setErrors(
        apiErrors(error, 'We could not save your profile. Please try again.')
      )
    } finally {
      setSaving(false)
    }
  }
  const entryCount = ENTRY_SECTIONS.reduce(
    (n, [key]) => n + (initial[key]?.length || 0),
    0
  )
  return (
    <form noValidate onSubmit={save} className="stack" aria-busy={saving}>
      {notice && <p role="status">{notice}</p>}
      {review.length > 0 && (
        <p role="note">
          Fields marked “Please check” were hard to read from your CV. Correct
          them if needed.
        </p>
      )}
      {warnings.length > 0 && (
        <ul className="muted text-sm" aria-label="Import notes">
          {warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      )}
      <FormErrors errors={errors} prefix="onboarding" />
      <Card>
        <h2>About you</h2>
        <div className="profile-grid">
          {FIELDS.map(([name, label, path, autoComplete]) => (
            <TextField
              className={flagged.has(path) ? 'needs-review' : undefined}
              key={name}
              isInvalid={Boolean(errors[name])}
            >
              <Label>
                {label}
                {flagged.has(path) && (
                  <span className="muted"> (Please check)</span>
                )}
              </Label>
              <Input
                id={`onboarding-${name}`}
                name={name}
                autoComplete={autoComplete}
                maxLength={name === 'phone' ? 40 : 255}
                value={values[name]}
                onChange={change}
                aria-invalid={Boolean(errors[name])}
                aria-describedby={
                  errors[name] ? `onboarding-${name}-error` : undefined
                }
              />
            </TextField>
          ))}
        </div>
        <TextField isInvalid={Boolean(errors.skills)}>
          <Label>Skills (comma separated, at least {MIN_SKILLS})</Label>
          <Input
            id="onboarding-skills"
            name="skills"
            value={values.skills}
            onChange={change}
            aria-invalid={Boolean(errors.skills)}
            aria-describedby={
              errors.skills
                ? 'onboarding-skills-error'
                : 'onboarding-skills-help'
            }
          />
          <p id="onboarding-skills-help" className="muted text-sm">
            Your skills are matched against each vacancy.
          </p>
        </TextField>
        <TextField>
          <Label>Summary (optional)</Label>
          <Textarea
            id="onboarding-summary"
            name="summary"
            value={values.summary}
            onChange={change}
          />
        </TextField>
      </Card>
      {entryCount > 0 && (
        <Card>
          <h2>From your CV</h2>
          <p className="muted">
            Untick anything you do not want in your CV draft. You can edit the
            details later in the CV builder.
          </p>
          {ENTRY_SECTIONS.map(([key, title, describe]) =>
            initial[key]?.length ? (
              <fieldset key={key}>
                <legend className="font-semibold">{title}</legend>
                {initial[key].map((entry) => (
                  <Checkbox
                    key={entry.id}
                    isSelected={included.has(entry.id)}
                    onChange={() => toggle(entry.id)}
                  >
                    <Checkbox.Content>
                      <Checkbox.Control>
                        <Checkbox.Indicator />
                      </Checkbox.Control>
                      {describe(entry).filter(Boolean).join(' — ')}
                      {review.some((path) =>
                        path.startsWith(`${key}.${entry.id}.`)
                      ) && ' (Please check the dates)'}
                    </Checkbox.Content>
                  </Checkbox>
                ))}
              </fieldset>
            ) : null
          )}
        </Card>
      )}
      <div className="action-group">
        <Button type="submit" disabled={saving}>
          {saving ? 'Saving…' : 'Save and see matching jobs'}
        </Button>
        <Button variant="ghost" onClick={onBack} disabled={saving}>
          Back
        </Button>
      </div>
    </form>
  )
}

export default function Onboarding() {
  const { data: profile, loading, error, retry } = useApiQuery('/profiles/me/')
  const [stage, setStage] = useState(null)
  const [file, setFile] = useState(null)
  const [fileError, setFileError] = useState('')
  const [reading, setReading] = useState(false)
  const fileInput = useRef(null)
  if (loading) return <LoadingState label="Loading profile" />
  if (error) return <ErrorState onRetry={retry}>{error}</ErrorState>
  const scratch = (notice = '') =>
    setStage({
      initial: fromProfile(profile),
      review: [],
      warnings: [],
      notice,
    })
  const read = async (event) => {
    event.preventDefault()
    if (reading) return
    const problem = validateCV(file)
    setFileError(problem)
    if (problem) return
    setReading(true)
    const form = new FormData()
    form.append('cv_file', file)
    try {
      const { data } = await apiClient.post('/profiles/me/cv-import/', form)
      setStage({
        initial: data.content,
        review: data.review,
        warnings: data.warnings,
        notice: 'We read your CV. Check each field before saving.',
      })
    } catch (failure) {
      if (failure.response?.status === 422)
        scratch(failure.response.data.detail)
      else setFileError(Object.values(apiErrors(failure)).flat().join(' '))
    } finally {
      setReading(false)
    }
  }
  return (
    <div className="stack">
      <div>
        <h1>Set up your profile</h1>
        <p className="lead">
          Ajiri matches jobs to your skills, so tell us about yourself first.
        </p>
      </div>
      {stage ? (
        <Review {...stage} onBack={() => setStage(null)} />
      ) : (
        <>
          <Card>
            <h2>Start from my CV</h2>
            <p className="muted">
              Upload a PDF or Word (.docx) CV, up to 5 MB. Ajiri reads it on its
              own server; nothing is sent to anyone else, and nothing is added
              to your profile until you review and save it.
            </p>
            <form
              noValidate
              onSubmit={read}
              className="stack"
              aria-busy={reading}
            >
              <TextField isInvalid={Boolean(fileError)}>
                <Label>Choose CV file</Label>
                <Input
                  ref={fileInput}
                  id="onboarding-cv"
                  type="file"
                  accept=".pdf,.docx,.doc"
                  aria-invalid={Boolean(fileError)}
                  aria-describedby="onboarding-cv-error"
                  onChange={(event) => {
                    const next = event.target.files?.[0] || null
                    setFile(next)
                    setFileError(next ? validateCV(next) : '')
                  }}
                />
                <p
                  id="onboarding-cv-error"
                  className="error-text"
                  role={fileError ? 'alert' : undefined}
                >
                  {fileError}
                </p>
              </TextField>
              <Button type="submit" disabled={reading || Boolean(fileError)}>
                {reading ? 'Reading your CV…' : 'Read my CV'}
              </Button>
            </form>
          </Card>
          <Card>
            <h2>Start from scratch</h2>
            <p className="muted">
              Fill in a few details yourself. It takes about two minutes.
            </p>
            <Button variant="outline" onClick={() => scratch()}>
              Fill in my details
            </Button>
          </Card>
          <p className="muted">
            Hiring instead? <Link to="/employers">Go to employer tools</Link>.
          </p>
        </>
      )}
    </div>
  )
}
