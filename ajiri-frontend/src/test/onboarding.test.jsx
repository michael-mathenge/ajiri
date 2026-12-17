import { beforeEach, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { fireEvent, render, screen, waitFor } from './test-utils'
import apiClient from '../api/client'
import Onboarding from '../pages/Onboarding'

vi.mock('../api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }))
const profile = {
  email: 'seeker@example.invalid',
  full_name: '',
  phone_number: '',
  location: '',
  headline: '',
  bio: '',
  skills: [],
  onboarding: { is_ready: false, missing: ['full_name'] },
}
const proposal = {
  content: {
    schema_version: 1,
    contact: {
      name: 'Jane Mwangi',
      email: '',
      phone: '+254712345678',
      location: '',
    },
    headline: 'Senior Accountant',
    summary: '',
    skills: ['Microsoft Excel', 'QuickBooks', 'Taxation'],
    employment: [
      {
        id: 'e1',
        title: 'Senior Accountant',
        organisation: 'Acme Ltd',
        start: '2020-01',
      },
      { id: 'e2', title: 'Intern', organisation: 'Old Co', start: '2015-01' },
    ],
  },
  review: ['contact.location', 'employment.e2.start'],
  warnings: [],
}
beforeEach(() => {
  vi.resetAllMocks()
  apiClient.get.mockResolvedValue({ data: profile })
})
const visit = () =>
  render(
    <MemoryRouter
      initialEntries={[
        { pathname: '/onboarding', state: { from: '/saved-jobs' } },
      ]}
    >
      <Routes>
        <Route path="/onboarding" element={<Onboarding />} />
        <Route path="/saved-jobs" element={<h1>Saved jobs page</h1>} />
      </Routes>
    </MemoryRouter>
  )
const chooseFile = async (name) =>
  fireEvent.change(await screen.findByLabelText('Choose CV file'), {
    target: {
      files: [new File(['%PDF-1.4 cv'], name, { type: 'application/pdf' })],
    },
  })

it('reads a CV, shows flagged fields, and saves only what the seeker keeps', async () => {
  apiClient.post.mockImplementation(async (url) =>
    url === '/profiles/me/cv-import/'
      ? { data: proposal }
      : { data: { is_ready: true, missing: [] } }
  )
  visit()
  await chooseFile('cv.pdf')
  fireEvent.click(await screen.findByRole('button', { name: 'Read my CV' }))
  expect(await screen.findByLabelText(/Full name/)).toHaveValue('Jane Mwangi')
  expect(screen.getByLabelText(/Location/)).toHaveAccessibleName(/Please check/)
  expect(screen.getByLabelText(/Intern — Old Co/)).toBeChecked()
  fireEvent.change(screen.getByLabelText(/Location/), {
    target: { value: 'Nakuru' },
  })
  fireEvent.click(screen.getByLabelText(/Intern — Old Co/))
  fireEvent.click(
    screen.getByRole('button', { name: 'Save and see matching jobs' })
  )
  expect(
    await screen.findByRole('heading', { name: 'Saved jobs page' })
  ).toBeVisible()
  const [url, body] = apiClient.post.mock.calls[1]
  expect(url).toBe('/profiles/me/onboarding/')
  expect(body.content.contact.location).toBe('Nakuru')
  expect(body.content.employment.map((entry) => entry.id)).toEqual(['e1'])
})

it('falls back to filling in details when the CV has no readable text', async () => {
  apiClient.post.mockRejectedValue({
    response: {
      status: 422,
      data: { code: 'no_text', detail: 'This file has no readable text.' },
    },
  })
  visit()
  await chooseFile('scan.pdf')
  fireEvent.click(await screen.findByRole('button', { name: 'Read my CV' }))
  expect(
    await screen.findByText('This file has no readable text.')
  ).toBeVisible()
  expect(screen.getByLabelText(/Full name/)).toHaveValue('')
})

it('asks for the minimum details before saving', async () => {
  visit()
  fireEvent.click(
    await screen.findByRole('button', { name: 'Fill in my details' })
  )
  fireEvent.change(screen.getByLabelText(/Full name/), {
    target: { value: 'Jane' },
  })
  fireEvent.change(screen.getByLabelText(/Skills/), {
    target: { value: 'Excel, Excel' },
  })
  fireEvent.click(
    screen.getByRole('button', { name: 'Save and see matching jobs' })
  )
  await waitFor(() =>
    expect(screen.getByText(/List at least 3 skills/)).toBeVisible()
  )
  expect(screen.getByText(/Enter where you are based/)).toBeVisible()
  expect(apiClient.post).not.toHaveBeenCalled()
})
