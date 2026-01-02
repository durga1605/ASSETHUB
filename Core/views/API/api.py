# views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ...models import Asset
from ...serializers import (
    AssetCollectionRequestSerializer,
    AssetCollectionResponseSerializer,
)


class GetCollectionIdByMachine(APIView):
    """
    POST API:
    Input  : machine_id
    Output : collection_id
    """

    def post(self, request):
        serializer = AssetCollectionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        machine_id = serializer.validated_data["machine_id"]

        try:
            asset = Asset.objects.get(machine_id=machine_id)
        except Asset.DoesNotExist:
            return Response(
                {"error": "Asset not found for given machine_id"},
                status=status.HTTP_404_NOT_FOUND,
            )

        response_serializer = AssetCollectionResponseSerializer(
            {"collection_id": asset.collection_id}
        )

        return Response(response_serializer.data, status=status.HTTP_200_OK)
