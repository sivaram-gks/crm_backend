from rest_framework.views import APIView
from rest_framework import serializers, status
from rest_framework.response import Response
from adm.services.permission_services import authorize_request
from adm.services.settings_pipeline_service import (
    fetch_pipeline_categories,
    fetch_default_pipeline_stages,
    create_pipeline_category,
    update_pipeline_stages,
    check_stage_leads,
    transfer_and_delete_pipeline_stage,
    check_tag_leads,
    transfer_and_delete_pipeline_tag,
    fetch_pipeline_stage_tranfered_data,
)


class FetchPipelineCategoriesView(APIView):
   
    class InputSerializer(serializers.Serializer):
        pass

    def post(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = fetch_pipeline_categories(user=request.user, **serializer.validated_data)
        return Response({"data": data}, status=status.HTTP_200_OK)


class StageInputSerializer(serializers.Serializer):
    class TagSerializer(serializers.Serializer):
        id = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        name = serializers.CharField(max_length=100)
        color = serializers.CharField(max_length=50, required=False, allow_null=True, allow_blank=True)

    class ReasonSerializer(serializers.Serializer):
        id = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        name = serializers.CharField(max_length=150)

    id = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    name = serializers.CharField(max_length=100)
    stage_color = serializers.CharField(max_length=50, required=False, allow_null=True, allow_blank=True)
    sub_type = serializers.ChoiceField(choices=("none", "tag", "reason"), required=False, default="none")
    tags = TagSerializer(many=True, required=False, default=list)
    reasons = ReasonSerializer(many=True, required=False, default=list)


class CreatePipelineCategoryView(APIView):
   
    class InputSerializer(serializers.Serializer):
        name = serializers.CharField(max_length=100)
        is_default = serializers.BooleanField(required=False, default=False)
        stages = StageInputSerializer(many=True, required=False, default=list)
        terminals = serializers.DictField(required=False)

    def post(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = create_pipeline_category(user=request.user, **serializer.validated_data)
        return Response({"data": data}, status=status.HTTP_201_CREATED)


class UpdatePipelineStagesView(APIView):
    class InputSerializer(serializers.Serializer):
        pipeline_id = serializers.IntegerField(required=True)
        name = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        stages = StageInputSerializer(many=True, required=False, default=list)
        terminals = serializers.DictField(required=False)

    def post(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = update_pipeline_stages(user=request.user, **serializer.validated_data)
        return Response({"data": data}, status=status.HTTP_200_OK)


class CheckStageLeadsView(APIView):
    
    class InputSerializer(serializers.Serializer):
        stage_id = serializers.IntegerField(required=True)

    def post(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = check_stage_leads(user=request.user, **serializer.validated_data)
        return Response({"data": data}, status=status.HTTP_200_OK)


class TransferPipelineStageDataView(APIView):
   
    class InputSerializer(serializers.Serializer):
        pipeline_id = serializers.IntegerField(required=True)
        stage_id = serializers.IntegerField(required=True)
        target_stage_id = serializers.IntegerField(required=False, allow_null=True)
        target_priority_id = serializers.IntegerField(required=False, allow_null=True)
        deletion_reason = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def post(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = transfer_and_delete_pipeline_stage(user=request.user, **serializer.validated_data)
        return Response({"data": data}, status=status.HTTP_200_OK)


class CheckTagLeadsView(APIView):
    
    class InputSerializer(serializers.Serializer):
        stage_id = serializers.CharField(required=True)
        tag_id = serializers.IntegerField(required=False, allow_null=True)
        tag_name = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def post(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = check_tag_leads(user=request.user, **serializer.validated_data)
        return Response({"data": data}, status=status.HTTP_200_OK)


class TransferPipelineTagDataView(APIView):
    
    class InputSerializer(serializers.Serializer):
        pipeline_id = serializers.IntegerField(required=True)
        stage_id = serializers.CharField(required=True)
        tag_id = serializers.IntegerField(required=False, allow_null=True)
        tag_name = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        target_stage_id = serializers.CharField(required=False, allow_null=True)
        target_tag_id = serializers.IntegerField(required=False, allow_null=True)
        deletion_reason = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def post(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = transfer_and_delete_pipeline_tag(user=request.user, **serializer.validated_data)
        return Response({"data": data}, status=status.HTTP_200_OK)


class FetchPipelineStageTranferedDataView(APIView):
  
    class InputSerializer(serializers.Serializer):
        pipeline_id = serializers.IntegerField(required=False, allow_null=True)
        stage_id = serializers.IntegerField(required=False, allow_null=True)
        limit = serializers.IntegerField(required=False, default=50)

    def post(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = fetch_pipeline_stage_tranfered_data(user=request.user, **serializer.validated_data)
        return Response({"data": data}, status=status.HTTP_200_OK)


class FetchDefaultPipelineStagesView(APIView):

    def get(self, request):
        authorize_request('api_pipeline_categories_admin', request.user)
        data = fetch_default_pipeline_stages(user=request.user)
        return Response({"data": data}, status=status.HTTP_200_OK)