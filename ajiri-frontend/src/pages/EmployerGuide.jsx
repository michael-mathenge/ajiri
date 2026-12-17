import { Link } from 'react-router-dom'
import { Button, Card, PageHeader } from '../components/ui'

export default function EmployerGuide() {
  return (
    <div className="stack page-stack">
      <section>
        <PageHeader
          eyebrow="FOR EMPLOYERS"
          title="Credible vacancies, reviewed before publication."
          lead="Publish your organisation’s original vacancy on Ajiri with an explicit closing date. An independent staff review is required before it appears to job seekers."
        />
        <p className="muted">
          Employer onboarding is a pilot. Verify your current account email
          before submitting. Onboarding must be confirmed with each pilot
          employer, and an independent staff reviewer must approve the
          organisation and vacancy before publication.
        </p>
      </section>
      <Card className="stack">
        <h2>What you will need</h2>
        <ul className="stack list-disc pl-6">
          <li>Your organisation name and official website.</li>
          <li>A clear title, location, responsibilities and requirements.</li>
          <li>
            The official application destination and a future closing date and
            time.
          </li>
          <li>
            Authority to advertise the role, with no applicant registration,
            processing or application fees.
          </li>
        </ul>
      </Card>
      <Card className="stack">
        <h2>How review works</h2>
        <ol className="steps steps-pair">
          <li>
            <span className="step-number" aria-hidden="true">
              1
            </span>
            <span>
              {' '}
              Submit your organisation and vacancy from your signed-in
              workspace. Submission keeps the vacancy pending; it does not
              publish it.
            </span>
          </li>
          <li>
            <span className="step-number" aria-hidden="true">
              2
            </span>
            <span>
              {' '}
              A staff reviewer checks the organisation, authority to advertise,
              official source and application destination, closing date and
              absence of applicant fees.
            </span>
          </li>
          <li>
            <span className="step-number" aria-hidden="true">
              3
            </span>
            <span>
              {' '}
              The reviewer must be different from the submitting account. If an
              independent review cannot be completed, the vacancy stays
              unpublished.
            </span>
          </li>
          <li>
            <span className="step-number" aria-hidden="true">
              4
            </span>
            <span>
              {' '}
              A decision records its reason, time and the reviewed revision.
              Changed information needs review again; no approval or review time
              is guaranteed.
            </span>
          </li>
        </ol>
      </Card>
      <Card className="stack">
        <h2>After publication</h2>
        <p>
          Each reviewed vacancy gets its own Ajiri listing. The application
          destination remains the official page supplied by your organisation.
          Listings from external feeds are labelled separately.
        </p>
        <p>
          Expired or stale vacancies leave active listings. Withdraw a role when
          it closes early. Existing application documents remain available to
          their owners.
        </p>
        <p>
          Review is a documented check, not a guarantee about an employer or a
          job. Job seekers never pay Ajiri to apply.
        </p>
        <Button asChild>
          <Link to="/employers">Open employer workspace</Link>
        </Button>
        <Link to="/">Back to Ajiri</Link>
      </Card>
    </div>
  )
}
