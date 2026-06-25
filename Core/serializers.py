"""This module defines serializers for the Asset Management API"""

# pylint: disable=W0223
from rest_framework import serializers

from Core.models.asset import MachineMaster, MachineMasterDetail, MachineServiceHistory
from Core.models.service_request import ServiceRequest, ServiceTask


class AssetCollectionRequestSerializer(serializers.Serializer):
    """Serializer for asset collection request, containing the machine unique ID."""

    machine_id = serializers.CharField(max_length=250)


class AssetCollectionResponseSerializer(serializers.Serializer):
    """Serializer for asset collection response."""

    collection_id = serializers.CharField(allow_null=True)


class MachineFilesRequestSerializer(serializers.Serializer):
    """Serializer for machine files request, containing the machine unique ID."""

    machine_unique_id = serializers.CharField(max_length=250)


class MachineFilesResponseSerializer(serializers.Serializer):
    """Serializer for machine files response, containing file ID and URL."""

    file_id = serializers.CharField(allow_null=True)
    file_url = serializers.CharField()


class MachineMasterCollectionRequestSerializer(serializers.Serializer):
    """Serializer for machine master collection request, containing the machine unique ID."""

    machine_unique_id = serializers.CharField(max_length=250)


# class MachineMasterCollectionResponseSerializer(serializers.Serializer):
#     collection_id = serializers.CharField(allow_null=True)


class MachineMasterDetailSerializer(serializers.ModelSerializer):
    """Serializer for machine master detail, containing key-value pairs of machine details."""

    class Meta:
        model = MachineMasterDetail
        fields = ["key", "value"]


class MachineServiceHistorySerializer(serializers.ModelSerializer):
    """Serializer for machine service history, containing details of each service record."""

    class Meta:
        model = MachineServiceHistory
        fields = [
            "plant",
            "notification",
            "equipment",
            "equipment_description",
            "problem",
            "work_center",
            "start_date",
            "start_time",
            "end_date",
            "end_time",
            "downtime",
            "status",
        ]


class ServiceTaskApiSerializer(serializers.ModelSerializer):
    """Serializer for service task in machine response."""

    tool_name = serializers.CharField(source="tool_spare.tool_name", allow_null=True)

    class Meta:
        model = ServiceTask
        fields = [
            "start_date",
            "end_date",
            "status_before",
            "status_after",
            "total_hours",
            "service_type_details",
            "completed_by_name",
            "description",
            "comments",
            "tool_name",
        ]


class ServiceRequestApiSerializer(serializers.ModelSerializer):
    """Serializer for service request in machine response."""

    tasks = ServiceTaskApiSerializer(many=True, read_only=True)

    class Meta:
        model = ServiceRequest
        fields = [
            "service_number",
            "machine_id",
            "machine_name",
            "error_date",
            "requested_date",
            "completed_date",
            "machine_status",
            "priority",
            "status",
            "created_at",
            "in_progress_at",
            "completed_at",
            "tasks",
        ]


class MachineMasterCollectionResponseSerializer(serializers.ModelSerializer):
    """Serializer for machine master collection response."""

    details = MachineMasterDetailSerializer(many=True, read_only=True)
    service_history = MachineServiceHistorySerializer(many=True, read_only=True)
    service_requests = serializers.SerializerMethodField()
    machine_type = serializers.SerializerMethodField()
    machine_type_collection_id = serializers.SerializerMethodField()

    def get_machine_type(self, obj):
        """Get machine type name."""
        if obj.machine_type:
            return obj.machine_type.name
        return None

    def get_machine_type_collection_id(self, obj):
        """Get machine type collection ID."""
        if obj.machine_type:
            return obj.machine_type.collection_id
        return None

    def get_service_requests(self, obj):
        """Get service requests."""
        requests_qs = (
            ServiceRequest.objects.filter(machine_id=obj.machine_unique_id)
            .prefetch_related("tasks__tool_spare")
            .order_by("-created_at")
        )

        return ServiceRequestApiSerializer(
            requests_qs,
            many=True,
        ).data

    class Meta:
        """Meta class for machine master collection response serializer."""

        model = MachineMaster
        fields = [
            "collection_id",  # Machine Collection
            "machine_type_collection_id",  # Machine Type Collection
            "machine_name",
            "machine_type",
            "machine_unique_id",
            "installation_date",
            "details",
            "service_history",
            "service_requests",
        ]
