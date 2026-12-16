from pathlib import PurePosixPath

from django.db import OperationalError
from rest_framework import permissions, serializers
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.throttles import EndpointThrottle
from .cv_builder import CVUnavailable
from .cv_extraction import ExtractionError, extract_text, parse_cv
from .cv_validation import StrictSerializer
from .onboarding import apply_reviewed_cv, profile_status
from .upload_validation import validate_cv_upload

EXTRACTION_MESSAGES = {
    'unsupported_type': 'We can read PDF and Word (.docx) CVs. Upload one of those, or fill in your details below.',
    'no_text': 'This file has no readable text (it may be a scanned image). Please fill in your details below.',
    'unreadable': 'We could not read this file. Try another copy, or fill in your details below.',
}


class PrivateOnboardingView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response['Cache-Control'] = 'private, no-store'
        return response

    def handle_exception(self, exc):
        if isinstance(exc, (OperationalError, OSError)):
            exc = CVUnavailable()
        return super().handle_exception(exc)


class ImportInput(serializers.Serializer):
    cv_file = serializers.FileField()


class CVImportView(PrivateOnboardingView):
    """Store the uploaded CV privately and return a reviewable proposal.

    Nothing extracted is saved here; the seeker confirms through OnboardingView.
    see docs/CONCEPTS.md#cv-import-extraction
    """
    parser_classes = (MultiPartParser,)
    throttle_classes = (EndpointThrottle,)
    throttle_scope = 'cv_import'

    def post(self, request):
        data = ImportInput(data=request.data)
        data.is_valid(raise_exception=True)
        upload = validate_cv_upload(data.validated_data['cv_file'])
        upload.seek(0)
        raw = upload.read()
        upload.seek(0)
        profile = request.user.profile
        profile.cv_file = upload
        profile.save(update_fields=['cv_file', 'updated_at'])
        try:
            proposal = parse_cv(extract_text(raw, PurePosixPath(upload.name).suffix))
        except ExtractionError as error:
            return Response({'code': error.code, 'detail': EXTRACTION_MESSAGES[error.code]}, status=422)
        return Response(proposal)


class OnboardingInput(StrictSerializer):
    content = serializers.DictField()


class OnboardingView(PrivateOnboardingView):
    parser_classes = (JSONParser,)

    def get(self, request):
        return Response(profile_status(request.user.profile))

    def post(self, request):
        data = OnboardingInput(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(apply_reviewed_cv(request.user.profile, data.validated_data['content']))
