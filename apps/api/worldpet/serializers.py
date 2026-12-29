from rest_framework import serializers


class HealthSerializer(serializers.Serializer):
    status = serializers.CharField()
    database = serializers.ChoiceField(choices=["ok", "error"])
    ai_provider = serializers.CharField()


class PersonalitySerializer(serializers.Serializer):
    curiosity = serializers.IntegerField()
    sociability = serializers.IntegerField()
    humor = serializers.IntegerField()
    courage = serializers.IntegerField()
    affection = serializers.IntegerField()
    patience = serializers.IntegerField()
    version = serializers.IntegerField()


class PetStateSerializer(serializers.Serializer):
    name = serializers.CharField()
    birth_date = serializers.DateTimeField()
    current_mood = serializers.CharField()
    energy = serializers.IntegerField()
    personality = PersonalitySerializer()


class PetNotSeededSerializer(serializers.Serializer):
    error = serializers.CharField()
