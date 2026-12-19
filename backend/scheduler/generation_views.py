import json
import logging
import math
from threading import Thread

from django.db import close_old_connections, IntegrityError
from django.http import HttpRequest
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response

from rest_framework_simplejwt.tokens import RefreshToken

from .models import GenerationJob, Semester
from .permissions import IsTimetableOfficer
from .views import generate_timetable_trigger


logger = logging.getLogger(__name__)


def job_payload(job):
    return {
        'id': job.id,
        'semester': job.semester_id,
        'status': job.status,
        'metrics': job.metrics,
        'error': job.error,
        'created_at': job.created_at,
        'updated_at': job.updated_at,
    }


def run_job(job_id):
    close_old_connections()

    try:
        job = GenerationJob.objects.select_related(
            'requested_by', 'semester'
        ).get(pk=job_id)

        job.status = 'RUNNING'
        job.save(update_fields=['status', 'updated_at'])

        request = HttpRequest()
        request.method = 'POST'
        request._body = json.dumps(
            job.parameters
        ).encode('utf-8')

        token = RefreshToken.for_user(
            job.requested_by
        ).access_token

        request.META['HTTP_AUTHORIZATION'] = (
            f'Bearer {token}'
        )

        response = generate_timetable_trigger(
            request, job=job
        )

        result = json.loads(response.content)

        job.refresh_from_db()

        if response.status_code == 200:
            job.status = 'COMPLETED'
            job.metrics = result.get(
                'metrics', job.metrics
            )
        else:
            job.status = 'FAILED'
            job.error = result.get(
                'error', 'Generation failed.'
            )

        job.save()

    except Exception:
        logger.exception('Generation job failed')

        GenerationJob.objects.filter(
            pk=job_id
        ).update(
            status='FAILED',
            error='Generation failed. Check backend logs.',
            updated_at=timezone.now()
        )

    finally:
        close_old_connections()


class GenerationStartView(APIView):
    permission_classes = [IsTimetableOfficer]

    def post(self, request):
        semester = Semester.objects.filter(
            is_active=True
        ).first()

        if not semester:
            return Response({
                'error': 'No active semester configured.'
            }, status=400)

        try:
            parameters = {
                'initial_temperature': float(
                    request.data.get(
                        'initial_temperature', 1000
                    )
                ),
                'cooling_rate': float(
                    request.data.get(
                        'cooling_rate', 0.95
                    )
                ),
                'min_temperature': float(
                    request.data.get(
                        'min_temperature', 0.01
                    )
                ),
            }

            initial = parameters['initial_temperature']
            cooling = parameters['cooling_rate']
            minimum = parameters['min_temperature']

            if not all(
                math.isfinite(v)
                for v in parameters.values()
            ):
                raise ValueError()

            if not 0 < minimum < initial:
                raise ValueError()

            if not 0 < cooling < 1:
                raise ValueError()

        except (ValueError, TypeError):
            return Response({
                'error': 'Invalid optimization parameters.'
            }, status=400)

        try:
            job = GenerationJob.objects.create(
                semester=semester,
                requested_by=request.user,
                parameters=parameters
            )
        except IntegrityError:
            existing = GenerationJob.objects.filter(
                semester=semester,
                status__in=['QUEUED', 'RUNNING']
            ).first()

            if existing:
                return Response(
                    job_payload(existing),
                    status=202
                )

            return Response({
                'error': 'Unable to start generation.'
            }, status=409)

        Thread(
            target=run_job,
            args=(job.id,),
            daemon=True
        ).start()

        return Response(job_payload(job), status=202)


class GenerationStatusView(APIView):
    permission_classes = [IsTimetableOfficer]

    def get(self, request, pk):
        job = GenerationJob.objects.filter(pk=pk).first()

        if not job:
            return Response({
                'error': 'Generation job not found.'
            }, status=404)

        return Response(job_payload(job))


class LatestGenerationView(APIView):
    permission_classes = [IsTimetableOfficer]

    def get(self, request):
        job = GenerationJob.objects.filter(
            semester__is_active=True
        ).first()

        return Response(
            job_payload(job) if job else None
        )
