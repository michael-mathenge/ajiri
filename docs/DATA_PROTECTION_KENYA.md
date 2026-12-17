# Data protection alignment (Kenya)

Status: **draft for legal review**, 16 December 2026. This is an engineering map of
Ajiri's processing against Kenya's Data Protection Act 2019 (the Act), its 2021
Regulations and ODPC guidance. It is not legal advice and makes no claim of
compliance. A qualified Kenyan data protection lawyer must review it before market
rollout (see [open items](#5-open-items-to-settle-before-market-rollout)).

How to read the markers:

- **[read]**: taken from the text of the source named, with its section or
  regulation number.
- **[to verify]**: depends on a source we could not read (see
  [what could not be read](#what-could-not-be-read)), or on a fact outside the code.
  Never treat these as settled.
- **[planned]**: a feature approved on 16 December 2026 but not yet in `main`.
  Check it against the code when it merges.

## 1. Sources

All were downloaded on 16 December 2026 from the ODPC
[regulatory framework page](https://www.odpc.go.ke/data-protection-laws-kenya/) and
[guidelines page](https://www.odpc.go.ke/guidelines-2/).

| Source | URL | Text read? |
| --- | --- | --- |
| Data Protection Act, No. 24 of 2019 | [PDF](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf) | Yes |
| Data Protection (General) Regulations 2021, LN 263 | [PDF](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf) | Yes (a few lines garbled, noted where used) |
| Data Protection (Registration of Data Controllers and Data Processors) Regulations 2021, LN 265 | [PDF](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-REGISTRATION-OF-DATA-CONTROLLERS-AND-DATA-PROCESSORS-REGULATIONS-2021.pdf) | Yes (fee table layout partly garbled) |
| Data Protection (Complaints Handling and Enforcement) Regulations 2021 | [PDF](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-COMPLAINTS-HANDLING-AND-ENFORCEMENT.pdf) | Yes, skimmed for timelines only |
| Guidance Note on Consent (2025) | [PDF](https://www.odpc.go.ke/wp-content/uploads/2025/09/Guidance-note-on-Consent.pdf) | **No: scanned images** |
| ODPC Guidance Notes on Consent (earlier edition) | [PDF](https://www.odpc.go.ke/wp-content/uploads/2024/02/ODPC-Guidance-Notes-on-Consent.pdf) | **No: scanned images** |
| Guidance Note on Artificial Intelligence (November 2026) | [PDF](https://www.odpc.go.ke/wp-content/uploads/2026/11/GUIDANCE-NOTE-ON-ARTIFICIAL-INTELLIGENCE-.pdf) | Yes |
| Guidance Note on Data Protection Impact Assessment | [PDF](https://www.odpc.go.ke/wp-content/uploads/2024/02/ODPC-Guidance-Note-on-Data-Protection-Impact-Assessment-1.pdf), [second copy](https://www.odpc.go.ke/wp-content/uploads/2024/02/ODPC-guidance-note-on-Data-Protection-Impact-assessment.pdf) | **No: both scanned images** |
| Guidance Note on Registration of Data Controllers and Data Processors | [PDF](https://www.odpc.go.ke/wp-content/uploads/2024/02/ODPC-Guidance-Note-on-Registration-of-Data-Controllers-and-Data-Processors.pdf) | Yes, skimmed |
| Guidance Notes for Cross-border Data Transfers (2026) | [PDF](https://www.odpc.go.ke/wp-content/uploads/2026/09/ODPC-%E2%80%93-Guidance-Notes-for-Cross-border-Data-Transfers.pdf), [April 2026 edition](https://www.odpc.go.ke/wp-content/uploads/2026/04/Guidance-Note-on-Cross-border-Data-Transfers.pdf) | Yes, cloud section read |
| Guidance Notes for Processing Children's Data (2025) | [PDF](https://www.odpc.go.ke/wp-content/uploads/2025/11/ODPC-%E2%80%93-Guidance-Note-for-Processing-Childrens-Data.pdf) | Yes, age sections read |
| Guidance Note on Data Protection Policy | [PDF](https://www.odpc.go.ke/wp-content/uploads/2026/04/Guidance-Note-on-Data-Protection-Policy.pdf), [Data Protection Policies (July 2026)](https://www.odpc.go.ke/wp-content/uploads/2026/07/ODPC-%E2%80%93-Guidance-Note-for-Data-Protection-Policies.pdf) | Text layer present; not yet reviewed in detail |
| Guidance Notes on Data Protection Officers | [PDF](https://www.odpc.go.ke/wp-content/uploads/2026/07/ODPC-%E2%80%93-Guidance-Note-for-Data-Protection-Officers-DPOs.pdf), [April 2026 edition](https://www.odpc.go.ke/wp-content/uploads/2026/04/Guidance-Notes-on-DPO.pdf) | Yes, skimmed |
| Guidance Note on Processing by MSMEs | [PDF](https://www.odpc.go.ke/wp-content/uploads/2025/11/ODPC-%E2%80%93-Guidance-Note-on-Processing-by-MSMEs.pdf) | Text layer present; not yet reviewed (likely relevant to a small operator) |
| Rights of a data subject (web page) | <https://www.odpc.go.ke/rights-of-a-data-subject/> | Yes |
| ODPC registration portal | <https://dataportal.odpc.go.ke/> | Yes: sign-up page only, no fees or thresholds shown |

### What could not be read

The two Consent guidance notes and both copies of the DPIA guidance note are scanned
images with no text layer. `pdftotext` returned 0 to 31 words of cover-page noise
for each, and no OCR tool was used. So:

- anything about **consent wording** is checked only against the Act (s.2, s.32) and
  General Regulations reg. 4. Every point that depends on the Consent note is marked
  **[to verify]**;
- the **DPIA in section 4** follows the content list in Act s.31(2) and the triggers in
  General Regulations reg. 49. The ODPC DPIA note and the template in the Third Schedule
  to the General Regulations (reg. 50) have **not** been read. The format is
  **[to verify]**.

A person must read the scanned notes, or OCR them and check the output against the
images, before the open items that depend on them are closed.

### Key provisions read

- **Principles**, Act s.25 [read]: privacy; lawful, fair and transparent; explicit
  and legitimate purposes; adequate, relevant and limited (minimisation); a valid
  explanation before collecting family or private information; accurate and up to date;
  kept no longer than necessary; not transferred outside Kenya without proof of
  safeguards or the data subject's consent.
- **Data subject rights**, s.26 [read]: to be informed, to access, to object, and to
  correction and deletion of false or misleading data. Also s.34 restriction, s.35
  automated decisions, s.36 objection, s.38 portability, and s.40 rectification and
  erasure.
- **Duty to notify before collection**, s.29 [read]: rights, purpose, third-party
  recipients and safeguards, contacts, security measures, whether supply is
  voluntary, and what happens if data is withheld.
- **Lawful bases**, s.30(1) [read]: consent, or necessity for a contract, a legal
  obligation, vital interests, public tasks, legitimate interests, or
  research/statistics. Further processing must stay within the purpose of
  collection (s.30(2)).
- **Consent**, s.2 and s.32 [read]: express, unequivocal, free, specific and informed;
  the controller bears the burden of proof; consent can be withdrawn at any time; and
  consent is not freely given if a service is made conditional on processing it does not
  need. Reg. 4(1) [read] lists what must be said when consent is sought, including the
  use of automated decision-making, transfer risks, third-party sharing and the right to
  withdraw. Reg. 4(4) [read]: consent bundled as a non-negotiable part of the terms is
  not free.
- **Children**, s.33 [read]: parent or guardian consent, the child's best interests,
  and age-verification mechanisms. The Children's Data note [read] defines a child as
  under 18 and says the age of consent is therefore 18, citing the Children Act 2022.
- **Automated individual decisions**, s.35 [read]: a right not to be subject to a
  decision based solely on automated processing, including profiling, that produces
  legal effects or significantly affects the person, unless it is needed for a contract,
  authorised by law, or based on consent. The person must be told in writing and may ask
  for reconsideration or a new decision that is not solely automated. Reg. 22 [read]
  requires: telling the person; meaningful information about the logic; error
  prevention; measures against bias and discriminatory effects; and the ability to
  obtain human intervention.
- **DPIA**, s.31 [read]: required before high-risk processing. It must cover a
  description, necessity and proportionality, risks, and mitigations. Where high risk
  remains, the Commissioner must be consulted first. s.31(5): reports are submitted
  sixty days before processing. Reg. 49(1) [read] lists high-risk triggers, including
  (a) automated decisions with significant effects that use profiling or algorithms to
  determine access to services, (e) sensitive data or children's data, (g) large-scale
  processing, and (i) innovative technology.
- **Commercial use**, s.37 and regs 14 to 15 [read]: personal data may be used for
  commercial purposes only with express consent or legal authority. Direct marketing
  needs notice, consent and a simple opt-out.
- **Retention**, s.39 and reg. 19 [read]: keep data only as long as reasonably
  necessary, then delete, anonymise or pseudonymise it. A retention schedule must give
  the purpose, period, periodic audit and the action taken after each audit.
- **Security and privacy by design**, ss.41 and 42 [read]: technical and organisational
  measures, minimisation by default, pseudonymisation and encryption, restoring
  availability after incidents, and written contracts with processors (s.42(2)(b),
  reg. 24).
- **Breach notification**, s.43 [read]: where there is a real risk of harm, notify the
  Commissioner **within 72 hours** of becoming aware, giving reasons if late. Tell the
  data subject in writing within a reasonably practical period. A processor must tell
  the controller within 48 hours where reasonably practicable. Reg. 37 [read, partly
  garbled] treats a breach as real risk of harm where it involves listed classes of data
  (Second Schedule, **[to verify]**: not read) or an account identifier together with a
  password or other access credential.
- **Cross-border transfer**, ss.48 to 50 [read]: proof of appropriate safeguards to the
  Commissioner, or necessity (for example, a contract with the data subject). Sensitive
  personal data may be processed outside Kenya only with the data subject's consent and
  confirmed safeguards (s.49(1)). The cross-border note [read] asks cloud users for data
  processing agreements, sub-processor review, DPIAs for high-risk cloud transfers, and
  a retention policy.
- **Sensitive personal data**, s.2 [read]: includes race, health status, ethnic social
  origin, conscience and belief, biometric and genetic data, property details, marital
  status, family details (including names of children, parents and spouses), sex and
  sexual orientation.
- **Registration**, s.18 and the Registration Regulations [read]: see
  [open item 5.1](#51-odpc-registration-and-fee).
- **Data protection officer**, s.24 [read]: see [open item 5.7](#57-data-protection-officer).
- **Data protection policy**, reg. 23 [read]: develop, publish and regularly update a
  policy. It may include the retention schedule and the criteria for collecting
  children's data.
- **Request timelines**, General Regulations [read]: access within **7 days**, free
  (reg. 9(4) and (6)); rectification within **14 days**, with a refusal and reasons
  within 7 days (reg. 10(4) and (5)); portability within **30 days** (reg. 11(3) and
  Act s.38(6)); erasure response within **14 days**, free (reg. 12(3) and (5)).
- **AI guidance** [read]: defines AI as a machine-based system that makes predictions,
  recommendations or decisions with varying autonomy. That wording is broad enough to
  cover rule-based matching. It names **employment** as a high-risk area. It asks for
  meaningful human review (someone with the competence, authority and information to
  change the outcome), explanations, and letting candidates correct the data used
  about them.

## 2. Register of processing activities

Ajiri is the data controller for seekers' and employer users' data. Processors in use
(named in [Privacy.jsx](../ajiri-frontend/src/pages/Privacy.jsx)): **PythonAnywhere**
(hosting, database, private files) and **Brevo** (email). The processors' locations,
data processing agreements and sub-processors are **[to verify]**; see
[open item 5.9](#59-processors-and-cross-border-transfer).

| # | Activity | Personal data (confirmed in code) | Purpose | Proposed lawful basis (s.30) | Where held | Current retention |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | Accounts | email (login), optional phone, full name, password hash, join date, staff flags (`accounts/models.py` `User`); email verification and reset times, privacy-notice acknowledgement time and version (`Profile`); JWT sessions (15-minute access tokens, `config/settings.py`) | Sign-in, security email, account recovery | Contract (s.30(1)(b)(i)) | Database | Until erasure |
| R2 | Profiles and skills | headline, bio, location, years of experience, skills (`profiles/models.py` `Profile`, `Skill`); also saved searches, saved jobs and dismissed recommendations (`jobs/models.py` `SavedSearch`, `SavedJob`, `RecommendationChoice`) | Job matching and search | Contract | Database | Until erasure |
| R3a | Uploaded CVs | `Profile.cv_file`, stored under `PRIVATE_MEDIA_ROOT` outside the web root (`config/settings.py`; see `docs/CONCEPTS.md#private-media-storage`); owner-only downloads | Seeker's own record; source for the profile | Contract | Private media | Until replaced or erased |
| R3b | CV text extraction **[planned]** | Text read on the server, by rules, from the uploaded CV and proposed as profile fields. **Raw text is never stored.** The seeker reviews every field before anything is saved. No third-party or AI service. | Faster profile-first onboarding | Contract (requested by the seeker) | In memory during the request only | Not stored |
| R4 | CV builder and approved versions | `CVWorkspace.content` (contact, summary, skills, employment, education, certifications, projects: `profiles/cv_validation.py`); `CVApproval` with an immutable content snapshot, a DOCX in private storage, and SHA-256 hashes | Prepare and freeze the CV the seeker approves | Contract | Database and private media | Until erasure; approvals are kept because applications reference them |
| R5 | Certificate evidence | `CertificateEvidence`: the file (5 MB maximum), hash, size, virus-scan state (local ClamAV via `profiles/scanner.py`, no remote vendor). Private and unverified; never included in approval snapshots. | Seeker's private supporting evidence | Contract | Private media | Until erasure |
| R6 | Applications sent by email | `Application` (job, employer application email, subject and body, generated documents, progress notes, follow-up date); `ApplicationPackage` (job snapshot, letter, CV and letter files); `ApplicationPackageApproval`; `ApplicationSendAuthorization` (the exact plan and its hash, expiry); `DeliveryAttempt` (recipient **digest**, provider message ID) | Send an application **only after the seeker approves those exact documents and destination** | Contract, with an explicit per-send authorisation | Database, private media, Brevo, employer's mailbox | Until erasure; settled delivery records keep pseudonymous accounting (period **[to verify]**) |
| R7 | Match alerts and consent events | `Notification` (job, match score, read and sent flags); `Profile.notify_email` (**off by default**) and `notify_in_app`; `AlertConsentEvent` (decision, policy version `job-alert-email-v1`, recipient digest, source in-app or unsubscribe); `SavedSearchMatch` | Tell seekers about relevant jobs | In-app: contract. Email: **consent** (separate, versioned, withdrawable) | Database, Brevo | Until erasure |
| R8 | Employer organisations | `EmployerOrganisation` (owner user, organisation name, website, review status and reason, reviewer); `EmployerJobDraft` and `EmployerReview`; job contact fields `Job.application_email` and `external_application_url` | Verify employers and publish their vacancies | Contract (employer user); legitimate interest (moderation) | Database | **[to verify]**: owner is `PROTECT`, so erasure needs a rule |
| R9 | Backups and erasure ledger | Daily verified backup of the database and private media, with an off-server copy on the owner's machine (`docs/BACKUP_AUTOMATION.md`). Signed erasure ledger kept outside snapshots and replayed before any restored database reopens (`docs/ACCOUNT_DATA_OPERATIONS.md`). | Recovery; making sure erasures survive a restore | Legitimate interest and security (s.41(4)(d)) | Server and owner's off-server copy | Backups: 30-day **report-only**, nothing deleted automatically. Encryption of the off-server copy is **not verified**. Ledger: kept indefinitely, minimal and signed. |
| R10 | Operational logs | Private rotating logs (`PRIVATE_LOG_DIR`, 1 MB × 3) | Security and debugging | Legitimate interest | Server | Rotation only |

Ajiri collects **no date of birth, national ID or gender** (none found in the models),
so it cannot currently tell whether a user is under 18. Free-text fields (bio, CV
sections, application bodies, uploaded CVs and certificates) **can contain sensitive
personal data** as defined in s.2, for example marital status, family details, health
or religion. The privacy notice already asks seekers to leave such details out.

## 3. How each feature maps to the principles

| Principle (s.25) | Accounts and profiles (R1, R2) | CV upload and extraction (R3) | CV builder and certificates (R4, R5) | Applications (R6) | Alerts and matching (R7) | Employers (R8) | Backups (R9) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Lawfulness, fairness, transparency; consent** (s.29, s.30, s.32, reg. 4) | Contract basis. Registration records the notice version and time; no historical consent is inferred. The notice is a draft (`privacy-draft-v1`). | Seeker-initiated. The notice must explain extraction **before** upload (s.29) **[planned]**. | Seeker-initiated; owner-only access. | No send without per-send authorisation of the exact documents and destination. | Email alerts need a separate, versioned, logged opt-in; unsubscribe is logged. Reg. 4(1)(d): mention automated matching when consent is sought. | Reviewed by a person before publishing. | Disclosed in the notice. |
| **Purpose limitation** (s.25(c), s.30(2)) | Used for matching and the service only. | Extracted values used only to pre-fill the profile. | CV data used only for the seeker's own documents. | Shared with the one employer the seeker chose. | Alerts only; no advertising (s.37 not triggered today). | Verification and publishing. | Recovery only. |
| **Minimisation** (s.25(d), s.41(3)) | Phone and name optional; no DOB or ID. | **Raw text never stored**; only fields the seeker accepts are saved **[planned]**. Extraction rules should not propose sensitive fields (see DPIA). | Certificates stay private, are excluded from snapshots, and limited to 5 MB. | Recipient stored as a digest in delivery records. | Consent events store a recipient digest, not the address. | Organisation fields only. | Exports exclude password hashes and secrets; backups exclude environment files and keys. |
| **Accuracy** (s.25(f), s.40) | Seeker edits the profile at any time. | Seeker reviews **every** proposed field before saving **[planned]**. | Seeker approves each CV revision. | Seeker approves the package. | Match explanation shows matched and missing skills (`explain_skill_match`). | Reviewer checks the organisation. | n/a |
| **Storage limitation** (s.25(g), s.39, reg. 19) | No schedule yet. | Raw text kept only in memory **[planned]**. | No schedule yet. | No schedule yet; pseudonymous accounting kept after erasure. | No schedule yet. | No schedule yet. | 30-day report-only; no automatic deletion. |
| **Security** (s.41, s.42) | HTTPS, HSTS, short-lived JWTs, throttling. | Upload validation; private storage. | Private storage; local ClamAV scan. | Authorisation expiry; idempotent sends. | Opt-in checks before email. | Moderation audit trail. | Off-server copy; hash verification; encryption **not verified**. |
| **Data subject rights** (s.26, ss.34 to 40) | Export (`export_account_data`, deployed) and erasure (`erase_account_data`, signed ledger; release gates pending), both operator-assisted after identity checks. | Covered by export and erasure (files). | Same. | Same. Employer copies cannot be erased by Ajiri. | Withdraw any time in the app or by unsubscribing. | Erasure path needed (PROTECT). | Ledger replay re-erases after a restore. |

Gaps against the timelines: export and erasure are operator-assisted. Ajiri must be
able to answer access requests within **7 days** and erasure requests within
**14 days** (regs 9(4), 12(3)). That needs a written runbook with dates and an owner,
not just the commands.

## 4. Draft DPIA: CV extraction and skill-based job matching

Format follows Act s.31(2). The ODPC DPIA note and the reg. 50 template were not read
(scanned or not yet reviewed). **[to verify]**

### 4.1 Is a DPIA needed?

Probably yes, as a precaution. Reg. 49(1) triggers that may apply: (a) profiling by
algorithmic means that may affect access to opportunities; (e) uploaded CVs may contain
sensitive data; (i) a new technology for this user group. The AI note treats employment
as a high-risk area and its definition of AI covers recommendation systems. Whether
residual risk is high enough to require **prior consultation** with the Commissioner
(s.31(3), with the report filed 60 days before processing under s.31(5)) is a legal
call: [open item 5.5](#55-automated-decision-rules-and-dpia-filing).

### 4.2 Description of the processing

- **CV extraction [planned].** The seeker uploads a CV (PDF or DOCX). Server-side code
  reads the text and applies fixed rules (patterns and section headings, no machine
  learning, no third party) to propose profile fields such as skills, employment and
  education. The proposals are shown to the seeker, who accepts, edits or rejects each
  one. Only accepted values are saved. The extracted raw text is discarded at the end of
  the request.
- **Matching (existing, `jobs/matching.py`).** Score = the percentage of a job's
  required skills that the profile lists (0 if the job lists none). A score of 70 or
  more creates an in-app notification, and an email only if the seeker has opted in. The
  explanation lists matched and missing skills. Matching **does not** reject, rank or
  send anything to employers; applications need the seeker's explicit authorisation.
  Seekers can still search and browse jobs themselves.

### 4.3 Necessity and proportionality

Extraction saves typing and makes profiles more complete, so matches are more useful.
It runs only on the seeker's request, keeps no raw text, and saves nothing without
review. Matching uses only the skills the seeker has listed: no age, gender, location
inference or behavioural tracking. Less intrusive option: manual entry stays
available.

### 4.4 Risks and mitigations

| # | Risk | Likelihood / impact | Mitigation (existing or planned) | Residual |
| --- | --- | --- | --- | --- |
| D1 | Extraction picks up **sensitive data** (marital status, family, health, religion, ethnicity) from a CV and saves it to the profile | Medium / high | Rules extract only an allow-list of fields (skills, roles, employers, dates, education, certifications). No rules for personal-status fields. Seeker reviews every field. Raw text is not stored. **[planned: verify in code]** | Low |
| D2 | **Inaccurate** extraction (wrong dates, wrong skills) leads to poor matches or a misleading CV | High / medium | Seeker reviews each field; nothing is auto-saved; the profile can be edited any time; CV approval is a separate step. | Low |
| D3 | **Raw CV text leaks** through logs, error reports, caches or temporary files | Low / high | Do not log extracted text; process in memory; tests assert that no text is persisted. **[planned]** | Low |
| D4 | Malicious upload (malformed PDF or DOCX, zip bomb) used against the parser | Medium / medium | Existing upload validation and size limits (`profiles/upload_validation.py`); bounded parsing; timeouts. **[planned for the parser]** | Low to medium |
| D5 | Matching **excludes** seekers in practice (for example, those who list few skills or use different terms) — indirect discrimination | Medium / medium | Matching never hides jobs from search; the score is explained; the seeker can add skills. No protected attributes are used. Review match outcomes periodically (reg. 22(2)(h)). | Low to medium |
| D6 | Seekers take the score as an employer decision or a judgement of their worth | Medium / low | Wording says the score is skill overlap only; show missing skills; say plainly that employers do not see the score. | Low |
| D7 | Treated as a **solely automated decision** with significant effects (s.35) | Low / high | No decision on the seeker is made: no rejection, ranking for employers, or automatic sending. A person (the seeker) authorises every application. Notice to explain the logic (reg. 22(2)(b)). | Low (legal confirmation needed) |
| D8 | Email alerts sent without valid consent | Low / medium | Opt-in off by default; versioned consent events; consent re-checked before every send (`profiles/alert_consent.py`); unsubscribe logged. | Low |
| D9 | **Children's** CVs processed (school leavers under 18) | Medium / high | No age check today. Options in [open item 5.4](#54-age-threshold-for-minors). | **Open** |
| D10 | CV data, including sensitive data, held on servers **outside Kenya** (s.48, s.49) | **[to verify]** host location / high | Confirm processor locations and agreements; consent wording for sensitive data. [Open item 5.9](#59-processors-and-cross-border-transfer). | **Open** |
| D11 | Uploaded CVs kept indefinitely | High / medium | Set a retention period (open item 5.6); delete the original upload after extraction if the seeker does not want it kept. | Open |

### 4.5 Sign-off

To be completed after legal review: reviewer, date, decision on prior consultation, and
the next review date (at least on any change to the extraction rules or the matching
formula, per reg. 49(1)(d)).

## 5. Open items to settle before market rollout

Each item needs an owner and a decision recorded in
[DECISIONS_PENDING.md](../DECISIONS_PENDING.md) or the legal review.

### 5.1 ODPC registration and fee

- s.18 requires registration unless an exemption applies. Reg. 13(2) [read] exempts a
  controller with annual turnover or revenue **below KES 5 million and fewer than 10
  employees**. Exempt controllers must still comply with Parts IV and VI of the Act
  (reg. 13(3)).
- The exemption does not apply to purposes in the Third Schedule [read]. Recruitment
  and job matching are **not** listed. The nearest item is "businesses that are wholly or
  mainly in direct marketing", which Ajiri is not today.
- Fees (Second Schedule [read], table partly garbled): micro and small (up to 50
  employees and turnover up to KES 5M) **KES 4,000** to register and **KES 2,000** to
  renew every 2 years. Medium and large rows appear to read KES 16,000/9,000 and
  40,000/25,000 **[to verify]**. A certificate lasts **24 months** (reg. 9).
- Decide: Ajiri appears exempt at current size, but **[to verify]** whether to register
  voluntarily anyway (KES 4,000) for credibility with employers, and confirm the
  turnover and staff figures. Registration is done at <https://dataportal.odpc.go.ke/>.

### 5.2 Consent wording

- Separate the bases: the core service runs on **contract**; only email alerts (and any
  future marketing) run on **consent**. Do not present the privacy-notice
  acknowledgement as consent to everything (reg. 4(4)(b)).
- The alert consent text must cover the reg. 4(1) items, including the use of automated
  matching and the right to withdraw.
- If sensitive data in CVs is stored outside Kenya, s.49(1) requires the seeker's
  consent: wording needed.
- Check against the ODPC Consent guidance notes **[to verify: scanned, not read]**.

### 5.3 Breach notification timeline

- The Commissioner within **72 hours** of awareness, with reasons if late; data
  subjects in writing within a reasonably practical period; processors to Ajiri within
  48 hours (s.43) [read].
- Needed: a breach runbook (who decides, the reg. 38 contents, a template); breach
  clauses in the PythonAnywhere and Brevo agreements; and the reg. 37 Second Schedule
  list **[to verify]**. A credential leak (email plus password hash) is likely to be
  notifiable under reg. 37(1)(b).

### 5.4 Age threshold for minors

- A child is under 18 (Children's Data note, citing the Children Act 2022) [read].
  s.33 requires parent or guardian consent and age verification proportionate to the
  risk.
- Decide: restrict accounts to **18 and over** with a self-declaration at sign-up (the
  simplest option), or build a guardian-consent flow. Either way, update the notice and
  the reg. 23 policy. A self-declaration alone may not be enough; check the Children's
  note in full **[to verify]**.

### 5.5 Automated decision rules and DPIA filing

- Confirm with the lawyer that matching and extraction are **not** decisions "based
  solely on automated processing" that significantly affect the seeker (s.35), because
  the seeker reviews and authorises everything.
- Even so, meet reg. 22 as good practice: explain the logic in the notice, offer a way
  to raise concerns, and review outcomes for bias.
- Decide whether the DPIA in section 4 is required, whether prior consultation applies
  (s.31(3)), and whether the report must be filed 60 days ahead (s.31(5)).

### 5.6 Retention periods

- Reg. 19 requires a written schedule: purpose, period, periodic audit and the action
  taken after each audit. None exists. Proposed starting points for discussion only:
  inactive accounts (for example, 24 months without sign-in, after a warning email);
  original CV uploads; certificate evidence; settled delivery accounting; operational
  logs; backups (move from 30-day **report-only** to actual deletion); delivered
  exports.
- Put the schedule into the published data protection policy (reg. 23).

### 5.7 Data protection officer

- s.24 [read] says a controller **may** designate a DPO where its core activities
  require regular and systematic monitoring of data subjects, or involve sensitive data.
  The DPO's contact details must be published and sent to the Commissioner (s.24(6)).
- Decide whether matching counts as "systematic monitoring". If a DPO is named (it can
  be the owner, s.24(2)), publish the contact details.

### 5.8 Legal review

- A qualified Kenyan advocate should review this document, the privacy notice
  (`privacy-draft-v1`), the reg. 23 policy, the DPIA, and the consent texts before
  market rollout. Confirm the request-handling timelines (7, 14 and 30 days) and the
  operator-assisted runbook.

### 5.9 Processors and cross-border transfer

(Added: needed to close D10 and the consent wording.)

- Confirm where PythonAnywhere and Brevo store data, sign or locate their data
  processing agreements (s.42(2)(b), reg. 24), list sub-processors, and record the
  s.48 basis for each transfer **[to verify]**.
- Decide how employer emails are handled: once an application is sent, the employer is
  an independent controller and Ajiri cannot erase its copy (already stated in the
  notice).

### 5.10 Commercial use

(Added.) If Ajiri ever sends promotional email or charges seekers or employers using
their data, s.37 and regs 14 to 15 require express consent and an opt-out. Job alerts
the seeker asked for are not treated as direct marketing here **[to verify]**.
