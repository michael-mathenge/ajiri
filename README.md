# Ajiri

Find Kenyan jobs, build and approve a CV, and prepare job-specific applications.
The Django API and React frontend live in this repository.

- New developers: [developer guide](docs/DEVELOPER_GUIDE.md) (architecture, tests, what is built and what is open), then [start locally](SETUP.md).
- Documentation: [current guides and historical records](docs/README.md).
- Quality: [optional hooks, coverage and type baseline](docs/QUALITY_GUIDE.md), [browser acceptance](docs/BROWSER_ACCEPTANCE.md).
- Showcase: [scope and release guide](docs/SHOWCASE_RELEASE.md), [employer review plan](docs/EMPLOYER_REVIEW_PLAN.md).
- Users: [account to application guide](docs/USER_GUIDE.md).
- Operators: [backup automation](docs/BACKUP_AUTOMATION.md) and [deployment checklist](docs/DEPLOYMENT_CHECKLIST.md).
- Work: [Jira backlog](https://michaelmathenge.atlassian.net/jira/software/projects/AJ/boards/34/backlog), [next actions](docs/ROADMAP_NEXT_ACTIONS.md), [execution evidence](docs/JIRA_ROADMAP_PROGRESS.md), [project rules](CLAUDE.md).

PythonAnywhere serves committed `ajiri-backend/frontend_build`. Docker is for
isolated local/staging use, not a container deployment to PythonAnywhere.
Historical reviews are evidence, not current setup guides. Prices/plans are previews
until payment and entitlement integration is implemented.
