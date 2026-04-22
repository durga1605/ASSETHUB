"""This module defines serializers for the Asset Management API"""

# pylint: disable=W0223
from rest_framework import serializers
from Core.models.asset import MachineMaster, MachineMasterDetail, MachineServiceHistory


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


class MachineMasterCollectionResponseSerializer(serializers.ModelSerializer):
    """Serializer for machine master collection response."""

    details = MachineMasterDetailSerializer(many=True, read_only=True)
    service_history = MachineServiceHistorySerializer(many=True, read_only=True)

    class Meta:
        model = MachineMaster
        fields = [
            "collection_id",
            "machine_name",
            "machine_unique_id",
            "installation_date",
            "details",
            "service_history",
        ]
