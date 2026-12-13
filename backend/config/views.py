import os
from urllib.parse import urlsplit

import boto3
from botocore.config import Config
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

s3_client = boto3.client(
    "s3",
    endpoint_url="https://storage.yandexcloud.net",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name="ru-central1",
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
        request_checksum_calculation="when_required",
        response_checksum_validation="when_required",
    ),
)

BUCKET_NAME = os.getenv("AWS_STORAGE_BUCKET_NAME")


class LivenessView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"status": "ok"})


class ProtectedMediaView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, file_path: str):
        if not file_path or ".." in file_path:
            return Response(
                {"detail": "Invalid path"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        s3_key = f"media/{file_path.lstrip('/')}"

        presigned_url = s3_client.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": BUCKET_NAME, "Key": s3_key},
            ExpiresIn=300,
        )

        parsed = urlsplit(presigned_url)
        internal_redirect_uri = f"/internal-s3{parsed.path}?{parsed.query}"

        response = HttpResponse()
        response["X-Accel-Redirect"] = internal_redirect_uri
        return response
