# serializers.py
from rest_framework import serializers


class AssetCollectionRequestSerializer(serializers.Serializer):
    machine_id = serializers.CharField(max_length=250)


class AssetCollectionResponseSerializer(serializers.Serializer):
    collection_id = serializers.CharField(allow_null=True)
