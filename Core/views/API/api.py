# views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ...models import Asset, MachineFile, MachineMaster, MachineDocument
from ...serializers import (
    MachineFilesRequestSerializer,
    MachineFilesResponseSerializer,
    MachineMasterCollectionRequestSerializer,
    MachineMasterCollectionResponseSerializer,
)


class GetCollectionIdByMachine(APIView):
    """
    POST API:
    Input  : machine_unique_id
    Output : collection_id + machine info + details
    """

    def post(self, request):
        serializer = MachineMasterCollectionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        machine_unique_id = serializer.validated_data["machine_unique_id"]

        try:
            master = MachineMaster.objects.prefetch_related("details").get(
                machine_unique_id=machine_unique_id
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
    Output : uploaded files list grouped by doc_type
    """

    def post(self, request):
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

        docs = MachineDocument.objects.filter(master=master)

        files = []
        for d in docs:
            files.append(
                {
                    "doc_type": d.doc_type,
                    "file_id": d.file_id,
                    "file_name": d.file.name.split("/")[-1],
                    "file_path": d.file.url,
                }
            )

        return Response(
            {
                "machine_unique_id": machine_unique_id,
                "total_files": docs.count(),
                "files": files,
            },
            status=status.HTTP_200_OK,
        )


# class GetCollectionIdByMachineMaster(APIView):
#     """
#     POST API:
#     Input  : machine_unique_id
#     Output : collection_id
#     """

#     def post(self, request):
#         serializer = MachineMasterCollectionRequestSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)

#         machine_unique_id = serializer.validated_data["machine_unique_id"]

#         try:
#             master = MachineMaster.objects.get(machine_unique_id=machine_unique_id)
#         except MachineMaster.DoesNotExist:
#             return Response(
#                 {"error": "MachineMaster not found"},
#                 status=status.HTTP_404_NOT_FOUND,
#             )

#         return Response(
#             {"collection_id": master.collection_id},
#             status=status.HTTP_200_OK,
#         )
