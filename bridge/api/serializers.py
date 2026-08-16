from __future__ import annotations

from rest_framework import serializers


class PriceQuerySerializer(serializers.Serializer):
    symbol = serializers.CharField()
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)


class PriceBarSerializer(serializers.Serializer):
    date = serializers.DateField()
    open = serializers.DecimalField(max_digits=20, decimal_places=6)
    high = serializers.DecimalField(max_digits=20, decimal_places=6)
    low = serializers.DecimalField(max_digits=20, decimal_places=6)
    close = serializers.DecimalField(max_digits=20, decimal_places=6)
    volume = serializers.IntegerField()


class PriceSeriesSerializer(serializers.Serializer):
    symbol = serializers.CharField()
    currency = serializers.CharField(allow_null=True)
    bars = PriceBarSerializer(many=True)


class TickerProfileSerializer(serializers.Serializer):
    name = serializers.CharField(allow_null=True)
    currency = serializers.CharField(allow_null=True)
    exchange = serializers.CharField(allow_null=True)
