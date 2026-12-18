import Dialog from '../components/Dialog'
import { useEffect } from 'react'
import { useSchemaForm } from '../hooks/useSchemaForm'
import { searchSchema } from '../lib/formSchemas'
import FormErrors from '../components/FormErrors'
import VacancyFields from '../components/VacancyFields'
import RecommendationAction from '../components/RecommendationAction'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowRight, MapPin, Search, SlidersHorizontal } from 'lucide-react'
import { useApiQuery } from '../hooks/useApiQuery'
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Input,
  LoadingState,
  MatchScore,
  PageHeader,
  Pagination,
  Select,
} from '../components/ui'
import { dateLabel, jobType, salaryLabel } from '../lib/utils'
import { useVacancyClock, displayableAt } from '../hooks/useVacancyClock'

function Filters({ register, errors }) {
  return (
    <>
      <div className="field">
        <label htmlFor="search-title">Job keywords</label>
        <Input
          id="search-title"
          name="title"
          placeholder="e.g. Software developer or Python"
          {...register('title')}
        />
      </div>
      <div className="field">
        <label htmlFor="search-location">Location</label>
        <Input
          id="search-location"
          name="location"
          placeholder="e.g. Nairobi"
          {...register('location')}
        />
      </div>
      <div className="field">
        <label htmlFor="search-type">Job type</label>
        <Select id="search-type" {...register('job_type')}>
          <option value="">All job types</option>
          <option value="full_time">Full time</option>
          <option value="part_time">Part time</option>
          <option value="contract">Contract</option>
          <option value="internship">Internship</option>
        </Select>
      </div>
      <VacancyFields register={register} prefix="filters" errors={errors} />
    </>
  )
}
export default function JobList({ suggestions = false }) {
  // URL state makes filters shareable and preserves them with browser Back.
  // see docs/CONCEPTS.md#url-search-state
  const [params, setParams] = useSearchParams()
  const title = params.get('q') || params.get('title') || ''
  const location = params.get('location') || ''
  const type = params.get('job_type') || ''
  const county = params.get('county') || ''
  const workArrangement = params.get('work_arrangement') || ''
  const maxExperience = params.get('max_experience_years') || ''
  const {
    form,
    errors: filterErrors,
    submit: validateSubmit,
  } = useSchemaForm(searchSchema, {
    title,
    location,
    job_type: type,
    county,
    work_arrangement: workArrangement,
    max_experience_years: maxExperience,
  })
  const { reset } = form
  useEffect(() => {
    reset({
      title,
      location,
      job_type: type,
      county,
      work_arrangement: workArrangement,
      max_experience_years: maxExperience,
    })
  }, [title, location, type, county, workArrangement, maxExperience, reset])
  const requestedPage = Number(params.get('page'))
  const page =
    Number.isSafeInteger(requestedPage) && requestedPage > 0 ? requestedPage : 1
  const query = new URLSearchParams({ page: String(page) })
  if (title) query.set(params.has('q') ? 'q' : 'title', title)
  if (location) query.set('location', location)
  if (type) query.set('job_type', type)
  if (county) query.set('county', county)
  if (workArrangement) query.set('work_arrangement', workArrangement)
  if (maxExperience) query.set('max_experience_years', maxExperience)
  const { data, loading, error, retry } = useApiQuery(
    `/jobs/${suggestions ? 'suggestions/' : ''}?${query}`
  )
  const rows = data?.results ?? []
  const vacancyNow = useVacancyClock(rows)
  const currentRows = rows.filter((job) => displayableAt(job, vacancyNow))
  const { data: profile } = useApiQuery('/profiles/me/')
  // Missing profile data is unknown, not evidence of an empty skills list.
  // see docs/CONCEPTS.md#ui-feedback
  const hasSkills = Array.isArray(profile?.skills)
    ? profile.skills.length > 0
    : null
  const [showFilters, setShowFilters] = useState(false)
  const filtered = Boolean(
    title || location || type || county || workArrangement || maxExperience
  )
  const submit = (values) => {
    const next = new URLSearchParams()
    for (const [key, value] of Object.entries(values))
      if (value.trim()) next.set(key === 'title' ? 'q' : key, value.trim())
    setParams(next)
  }
  const changePage = (next) => {
    const updated = new URLSearchParams(params)
    updated.set('page', String(next))
    setParams(updated)
    window.scrollTo({ top: 0, behavior: 'instant' })
  }
  return (
    <div className="stack page-stack">
      <PageHeader
        eyebrow="OPPORTUNITIES, WITH YOU IN MIND"
        title={suggestions ? 'Your job suggestions' : 'Find your next chapter.'}
        lead={
          suggestions
            ? 'Current roles ordered by listed skill overlap, with no score cutoff. Dismiss suggestions that are not relevant to you.'
            : 'Explore jobs across Kenya. Start with the skills that make you, you.'
        }
        actions={
          <>
            <Button asChild variant="outline">
              <Link to={suggestions ? '/' : '/suggestions'}>
                {suggestions ? 'Browse all jobs' : 'View skill suggestions'}
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link to="/saved-jobs">Saved jobs</Link>
            </Button>
          </>
        }
      />
      <Card className="search-card">
        <form
          noValidate
          onSubmit={validateSubmit(submit)}
          key={`${title}|${location}|${type}|${county}|${workArrangement}|${maxExperience}`}
        >
          <div className={`search-fields ${showFilters ? 'filters-open' : ''}`}>
            <Filters register={form.register} errors={filterErrors} />
            <Button type="submit">
              <Search size={18} aria-hidden="true" />
              Search jobs
            </Button>
          </div>
          <FormErrors errors={filterErrors} prefix="filters" />
          <div className="filter-tools">
            <Button
              variant="ghost"
              className="filter-toggle"
              aria-expanded={showFilters}
              onClick={() => setShowFilters(!showFilters)}
            >
              <SlidersHorizontal size={16} aria-hidden="true" />
              {showFilters ? 'Fewer filters' : 'More job filters'}
            </Button>
            {filtered && (
              <Button variant="ghost" onClick={() => setParams({})}>
                Clear filters
              </Button>
            )}
          </div>
        </form>
      </Card>
      <div className="results-heading">
        <h2>
          {loading
            ? 'Finding opportunities…'
            : error
              ? 'Job opportunities'
              : currentRows.length !== rows.length
                ? `${currentRows.length} current listings on this page`
                : `${data?.count ?? 0} ${(data?.count ?? 0) === 1 ? 'opportunity' : 'opportunities'}`}
        </h2>
        <Dialog
          trigger={<Button variant="ghost">How matching works</Button>}
          title="Your skills, matched to the role"
          description="The match score compares your profile’s skills with the skills listed for a job."
        >
          <p>
            A score of 70% or more is a strong skill match and can trigger a job
            alert. A lower score does not stop you applying.
          </p>
          <p className="muted mt-4">
            A 0% score can also mean that no skills are listed for a job. Scores
            describe skill overlap, not your chances of being hired.
          </p>
        </Dialog>
      </div>
      {currentRows.some((job) => job.display_only) && (
        <p role="note">
          Some listings are supplemental feed results posted within 14 days.
          Availability not verified. Check the employer&apos;s original listing
          before sharing information. Skill match scores describe relevance, not
          availability. These listings do not trigger alerts.
        </p>
      )}
      <Link
        to={`/saved-searches?${new URLSearchParams({
          q: title,
          location,
          job_type: type,
          county,
          work_arrangement: workArrangement,
          max_experience_years: maxExperience,
        })}`}
      >
        Save this search
      </Link>
      {loading ? (
        <LoadingState label="Loading jobs" />
      ) : error ? (
        <ErrorState onRetry={retry}>{error}</ErrorState>
      ) : !currentRows.length ? (
        <EmptyState
          title={
            filtered
              ? 'No jobs match those filters'
              : suggestions
                ? 'No current suggestions'
                : 'No opportunities yet'
          }
          action={
            filtered && (
              <Button variant="outline" onClick={() => setParams({})}>
                Clear filters
              </Button>
            )
          }
        >
          {filtered
            ? 'Try a broader title or another location.'
            : suggestions
              ? 'No current verified roles remain in your suggestions. Check back or review your dismissed suggestions.'
              : 'No listings are available to display. Check back for more openings.'}
        </EmptyState>
      ) : (
        <>
          <div className="job-grid">
            {currentRows.map((job) => (
              <Card className="job-card" key={job.id}>
                <Card.Header>
                  <div className="job-card-top">
                    <span className="company-avatar" aria-hidden="true">
                      {job.company_name.slice(0, 2).toUpperCase()}
                    </span>
                    {hasSkills === false ? (
                      <Link to="/profile" className="inline-link text-sm">
                        Add skills to see matches
                      </Link>
                    ) : hasSkills === true ? (
                      <MatchScore score={job.match_score} />
                    ) : null}
                  </div>
                  <p className="company-name">{job.company_name}</p>
                  <h3>
                    <Link to={`/jobs/${job.id}`}>{job.title}</Link>
                  </h3>
                </Card.Header>
                <Card.Content>
                  {job.display_only && <p role="note">{job.display_notice}</p>}
                  <p className="icon-text muted">
                    <MapPin size={16} aria-hidden="true" />
                    {job.location || 'Location not listed'}
                  </p>
                  <div className="job-tags">
                    <Badge className="capitalize">
                      {jobType(job.job_type)}
                    </Badge>
                  </div>
                  <p className="salary">{salaryLabel(job)}</p>
                  <p className="muted text-sm">
                    Source: {job.source_name || 'Not supplied'} ·{' '}
                    {job.publication?.closes_at
                      ? `Closes ${dateLabel(job.publication.closes_at)}`
                      : 'Closing date not verified'}
                  </p>
                  <div>
                    {job.display_only &&
                      /^https?:\/\//i.test(job.original_source_url || '') && (
                        <a
                          href={job.original_source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          View original listing, availability not verified
                        </a>
                      )}
                  </div>
                </Card.Content>
                <Card.Footer className="job-card-bottom">
                  <span className="muted text-sm">
                    {job.posted_at
                      ? `Posted ${dateLabel(job.posted_at)}`
                      : 'Posted date not supplied'}
                  </span>
                  <Link
                    to={`/jobs/${job.id}`}
                    className="inline-link"
                    aria-label={`View job: ${job.title} at ${job.company_name}`}
                  >
                    View job
                    <ArrowRight size={16} aria-hidden="true" />
                  </Link>
                </Card.Footer>
                {suggestions && (
                  <RecommendationAction
                    job={job}
                    revision={job.choice_revision}
                  />
                )}
              </Card>
            ))}
          </div>
          <Pagination
            page={page}
            hasNext={Boolean(data.next)}
            hasPrevious={Boolean(data.previous)}
            onChange={changePage}
          />
        </>
      )}
      <p className="safety-note">
        A good opportunity should never ask you to pay to apply. Check employer
        details before sharing personal information.
      </p>
    </div>
  )
}
