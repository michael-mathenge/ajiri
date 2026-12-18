import { Card } from '../components/ui'

export default function Privacy() {
  return (
    <Card>
      <article className="stack prose-card">
        <h1>Privacy notice</h1>
        <p>
          <strong>
            Draft for legal review — privacy-draft-v1, 20 October 2026.
          </strong>{' '}
          This notice records the current service design; it is not a claim of
          legal certification.
        </p>
        <h2>Your account and documents</h2>
        <p>
          Ajiri uses your account contact details, profile and skills to show
          job matches, and information you enter to prepare CVs and application
          drafts. Uploaded and generated documents are private and available
          through authenticated owner downloads. Avoid adding sensitive
          information that is unnecessary for a job application.
        </p>
        <h2>Your choices</h2>
        <p>
          Registration records the time and version of your agreement to this
          notice. Existing accounts are not treated as having agreed
          historically. Email alerts require a separate choice. Reviewing or
          downloading documents does not authorize sending an application; that
          requires a separate action for its exact documents and destination.
        </p>
        <h2>Providers and sharing</h2>
        <p>
          PythonAnywhere hosts the application and private data. Account emails
          use Brevo; they include your address and the requested security link.
          Application documents must not be sent to an employer without your
          specific authorization. External employer websites have their own
          privacy practices. Provider processing, international transfers and
          retention require legal review before a wider release.
        </p>
        <h2>Retention, access and deletion</h2>
        <p>
          You can review and correct profile information in your account. To
          request access, export, deletion or raise a privacy concern, contact
          ajiri@michaelmathenge.dev from your account address. We verify
          ownership before disclosing or deleting data. Private backups may
          retain earlier data; the current 30-day retention setting reports
          candidates and does not automatically delete them. Deletion is not
          claimed to remove provider-held copies or every backup immediately.
        </p>
        <h2>Security and complaints</h2>
        <p>
          Ajiri uses HTTPS, owner access checks and restricted private storage.
          No system can promise absolute security. The Office of the Data
          Protection Commissioner provides information about data-subject rights
          and complaints.
        </p>
        <p>
          <a
            href="https://www.odpc.go.ke/rights-of-a-data-subject/"
            target="_blank"
            rel="noopener noreferrer"
          >
            Read the ODPC explanation of your rights
          </a>
          .
        </p>
      </article>
    </Card>
  )
}
