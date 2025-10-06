import logging

from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import models
from django.db.models import Avg, Count, Max, Min, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework import filters, generics
from rest_framework.views import APIView

from .models import Trip
from .serializers import TripCreateSerializer, TripResponseSerializer
from .utils.response import APIResponse

logger = logging.getLogger(__name__)

try:
    from django_filters.rest_framework import DjangoFilterBackend

    DJANGO_FILTER_AVAILABLE = True
except ImportError:
    DJANGO_FILTER_AVAILABLE = False
    logger.warning("django-filter not installed. Filtering will be limited.")


class Trips(APIView):
    def post(self, request):
        try:
            serializer = TripCreateSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            trip = serializer.save()
            response_serializer = TripResponseSerializer(trip)

            return Response({"success": True, "data": response_serializer.data})

        except Exception as e:
            return Response({"success": False, "error": str(e)})
