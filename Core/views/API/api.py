"""API views for machine-related operations based on machine unique IDs."""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models.asset import MachineDocument, MachineMaster, MachineTypeDocument
from ...serializers import (
    MachineFilesRequestSerializer,
    MachineMasterCollectionRequestSerializer,
    MachineMasterCollectionResponseSerializer,
)


class GetCollectionIdByMachine(APIView):
    """
    POST API:
    Input  : machine_unique_id
    Output : collection_id + machine info + details + service history + service requests
    """

    def post(self, request):
        """Handle POST request to fetch machine master collection"""
        serializer = MachineMasterCollectionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        machine_unique_id = serializer.validated_data["machine_unique_id"]

        try:
            master = (
                MachineMaster.objects.select_related("machine_type")
                .prefetch_related("details", "service_history")
                .get(machine_unique_id=machine_unique_id)
            )

        except MachineMaster.DoesNotExist:
            return Response(
                {"error": "Asset not found for given machine_id"},
                status=status.HTTP_404_NOT_FOUND,
            )

        response_serializer = MachineMasterCollectionResponseSerializer(master)

        return Response(response_serializer.data, status=status.HTTP_200_OK)


class MachineUploadedFilesAPI(APIView):
    """
    POST API
    Input  : machine_unique_id
    Output : uploaded files list + machine type files
    """

    def post(self, request):
        """Handle POST request to fetch machine uploaded files"""

        serializer = MachineFilesRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        machine_unique_id = serializer.validated_data["machine_unique_id"]

        try:
            master = MachineMaster.objects.get(machine_unique_id=machine_unique_id)
        except MachineMaster.DoesNotExist:
            return Response(
                {"error": "Invalid machine_id"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Machine specific documents
        machine_docs = MachineDocument.objects.filter(master=master)

        machine_files = []

        for d in machine_docs:
            machine_files.append(
                {
                    "doc_type": d.doc_type,
                    "doc_type_name": d.get_doc_type_display(),
                    "file_id": d.file_id,
                    "file_name": d.file.name.split("/")[-1],
                    "file_path": d.file.url,
                }
            )

        # Machine type documents
        machine_type_files = []

        if master.machine_type:
            type_docs = MachineTypeDocument.objects.filter(
                machine_type=master.machine_type
            )

            for d in type_docs:
                machine_type_files.append(
                    {
                        "file_id": d.file_id,
                        "file_name": d.file_name,
                        "file_path": d.file.url,
                    }
                )

        return Response(
            {
                "machine_unique_id": machine_unique_id,
                "machine_type": (
                    master.machine_type.name if master.machine_type else None
                ),
                "machine_files": machine_files,
                "machine_type_files": machine_type_files,
                "total_machine_files": len(machine_files),
                "total_machine_type_files": len(machine_type_files),
            },
            status=status.HTTP_200_OK,
        )
