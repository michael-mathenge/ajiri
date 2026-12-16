"""Profile-first onboarding: readiness rule and applying a reviewed CV.

A seeker must have a minimal profile before browsing jobs, because matching uses
it. The same reviewed CV content fills the profile and the CV builder draft, so
the two never disagree on day one.
see docs/CONCEPTS.md#profile-first-onboarding
"""
from django.db import transaction
from django.utils import timezone

from . import skill_dictionary
from .cv_builder import save_workspace, start_workspace
from .cv_validation import validate_content
from .models import Skill

MIN_SKILLS = 3
READY_FIELDS = ('full_name', 'location', 'headline', 'skills')


def profile_status(profile):
    missing = []
    if not (profile.user.full_name or '').strip():
        missing.append('full_name')
    if not profile.location.strip():
        missing.append('location')
    if not profile.headline.strip():
        missing.append('headline')
    if profile.skills.count() < MIN_SKILLS:
        missing.append('skills')
    return {'is_ready': not missing, 'missing': missing, 'min_skills': MIN_SKILLS,
            'completed_at': profile.onboarding_completed_at}


def _skills(names):
    result, seen = [], set()
    for name in names:
        normalised = skill_dictionary.normalise(name)
        if normalised and normalised.lower() not in seen:
            seen.add(normalised.lower())
            # Case-insensitive reuse keeps one Skill row per name ("excel" vs "Excel").
            skill = Skill.objects.filter(name__iexact=normalised).first() or Skill.objects.create(name=normalised)
            result.append(skill)
    return result


def apply_reviewed_cv(profile, submitted):
    """Save the seeker-reviewed content to the profile and the CV builder draft."""
    content = validate_content(submitted)
    # Validation fills absent sections with []; patching those would erase CV
    # builder entries a returning seeker did not send ("start from scratch").
    patch = {key: content[key] for key in ('contact', 'headline', 'summary', 'skills', *submitted)
             if key in content}
    contact = content['contact']
    with transaction.atomic():
        user = profile.user
        user.full_name = contact['name']
        user.phone_number = contact['phone'] or None
        user.save(update_fields=['full_name', 'phone_number'])
        profile.location = contact['location']
        profile.headline = content['headline']
        if content['summary']:
            profile.bio = content['summary']
        profile.save()
        profile.skills.set(_skills(content['skills']))
        workspace = start_workspace(profile)
        # A CV may carry an old address the seeker never reviewed here; the draft
        # keeps the email it was seeded with (the account email) or set in the builder.
        patch['contact'].pop('email')
        save_workspace(workspace, workspace.revision, patch)
        status = profile_status(profile)
        if status['is_ready'] and profile.onboarding_completed_at is None:
            profile.onboarding_completed_at = timezone.now()
            profile.save(update_fields=['onboarding_completed_at'])
            status['completed_at'] = profile.onboarding_completed_at
    return status
