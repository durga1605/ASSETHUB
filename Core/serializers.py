# serializers.py
from rest_framework import serializers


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
