# serializers.py
from rest_framework import serializers
from Core.models import MachineMaster, MachineMasterDetail


class AssetCollectionRequestSerializer(serializers.Serializer):
    machine_id = serializers.CharField(max_length=250)


class AssetCollectionResponseSerializer(serializers.Serializer):
    collection_id = serializers.CharField(allow_null=True)


class MachineFilesRequestSerializer(serializers.Serializer):
    machine_id = serializers.CharField(max_length=250)


class MachineFilesResponseSerializer(serializers.Serializer):
    file_id = serializers.CharField(allow_null=True)
    file_url = serializers.CharField()
    uploaded_at = serializers.DateTimeField()


class MachineMasterCollectionRequestSerializer(serializers.Serializer):
    machine_unique_id = serializers.CharField(max_length=250)


class MachineMasterCollectionResponseSerializer(serializers.Serializer):
    collection_id = serializers.CharField(allow_null=True)


class MachineMasterDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = MachineMasterDetail
        fields = ["key", "value"]


class MachineMasterCollectionResponseSerializer(serializers.ModelSerializer):
    details = MachineMasterDetailSerializer(many=True, read_only=True)

    class Meta:
        model = MachineMaster
        fields = [
            "collection_id",
            "machine_name",
            "installation_date",
            "details",
        ]
