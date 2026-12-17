import { useSchemaForm } from '../hooks/useSchemaForm'
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import apiClient from '../api/client'
import FormErrors from '../components/FormErrors'
import { apiErrors } from '../lib/errors'
import { Checkbox, Label, TextField } from '@heroui/react'
import { Check } from 'lucide-react'
import { Button, Input } from '../components/ui'

const loadRegisterSchema = () =>
  import('../lib/formSchemas').then((module) => module.registerSchema)

export default function Register() {
  const { values, setValues, errors, setErrors, submit, validating } =
    useSchemaForm(loadRegisterSchema, {
      full_name: '',
      email: '',
      phone_number: '',
      password: '',
      privacy_consent: false,
      privacy_policy_version: 'privacy-draft-v1',
    })
  const [submitting, setSubmitting] = useState(false)
  const navigate = useNavigate()
  const fields = [
    ['full_name', 'Full name', 'text', 'name'],
    ['email', 'Email', 'email', 'email'],
    ['phone_number', 'Phone number', 'tel', 'tel'],
    ['password', 'Password', 'password', 'new-password'],
  ]
  const handleSubmit = async (submitted) => {
    if (submitting) return
    setErrors({})
    setSubmitting(true)
    try {
      await apiClient.post('/accounts/register/', submitted)
      navigate('/login', { state: { registered: true } })
    } catch (error) {
      setErrors(
        apiErrors(
          error,
          'Registration failed. Please check your connection and try again.'
        )
      )
    } finally {
      setSubmitting(false)
    }
  }
  return (
    <div className="auth-layout">
      <section className="auth-intro">
        <h1>Create your account</h1>
        <p className="lead">
          Start finding opportunities that fit your skills.
        </p>
        <ul className="benefit-list">
          {[
            'See how your skills match each role',
            'Review your CV and cover letter before sending',
            'Keep your applications in one place',
          ].map((text) => (
            <li key={text}>
              <Check size={20} aria-hidden="true" />
              {text}
            </li>
          ))}
        </ul>
      </section>
      <div>
        <form
          noValidate
          onSubmit={(event) => submit(handleSubmit)(event)}
          className="form-card"
          aria-busy={submitting || validating}
        >
          <FormErrors
            errors={errors}
            prefix="register"
            className="form-error-summary"
          />
          {fields.map(([name, label, type, autoComplete]) => (
            <TextField key={name} isInvalid={Boolean(errors[name])}>
              <Label>{label}</Label>
              <Input
                id={name}
                name={name}
                type={type}
                autoComplete={autoComplete}
                value={values[name]}
                required={name !== 'phone_number'}
                minLength={name === 'password' ? 8 : undefined}
                aria-invalid={Boolean(errors[name])}
                aria-describedby={
                  errors[name] ? `register-${name}-error` : undefined
                }
                onChange={(event) =>
                  setValues({ ...values, [name]: event.target.value })
                }
              />
            </TextField>
          ))}
          <Checkbox
            name="privacy_consent"
            isRequired
            isSelected={values.privacy_consent}
            isInvalid={Boolean(errors.privacy_consent)}
            aria-describedby={
              errors.privacy_consent
                ? 'register-privacy_consent-error'
                : undefined
            }
            onChange={(checked) =>
              setValues({ ...values, privacy_consent: checked })
            }
          >
            <Checkbox.Content>
              <Checkbox.Control>
                <Checkbox.Indicator />
              </Checkbox.Control>
              <span>
                I have read the{' '}
                <Link to="/privacy" target="_blank" rel="noopener noreferrer">
                  privacy notice (draft; opens in a new tab)
                </Link>{' '}
                and agree to the account processing it describes. This does not
                enable email alerts or authorize job applications.
              </span>
            </Checkbox.Content>
          </Checkbox>
          <Button type="submit" disabled={submitting || validating}>
            {validating
              ? 'Checking…'
              : submitting
                ? 'Creating account…'
                : 'Register'}
          </Button>
        </form>
        <p className="status-text">
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      </div>
    </div>
  )
}
