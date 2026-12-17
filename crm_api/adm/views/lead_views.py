import re
from adm.services.permission_services import authorize_request
from rest_framework.views import APIView
from rest_framework.decorators import authentication_classes, permission_classes
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from ..services.lead_services import *
# from telecalling.tasks.api_log_task import api_history_log

# @authentication_classes([])
# @permission_classes([])
class FetchAllLeadsAdmin(APIView):
   
    class InputSerializer(serializers.Serializer):
        lead_filter_type = serializers.CharField(required=False, default="all")
        lead_stage_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline_stage_id = serializers.IntegerField(required=False, allow_null=True)
        search = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        tele_id = serializers.IntegerField(required=False, allow_null=True)
        telecaller_id = serializers.IntegerField(required=False, allow_null=True)
        assigned_to = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        from_date = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        to_date = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        created_date_from = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        created_date_to = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        date_filter_type = serializers.CharField(required=False, default="all")
        lead_source_id = serializers.IntegerField(required=False, allow_null=True)
        source_id = serializers.IntegerField(required=False, allow_null=True)
        course_name_id = serializers.IntegerField(required=False, allow_null=True)
        priority_id = serializers.IntegerField(required=False, allow_null=True)
        course_plan_id = serializers.IntegerField(required=False, allow_null=True)
        campaign_name_id = serializers.IntegerField(required=False, allow_null=True)
        campaign_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        sort_by = serializers.CharField(required=False, default="-created_at")
        sort_order = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        page = serializers.IntegerField(required=False, default=1)
        page_size = serializers.IntegerField(required=False, allow_null=True, default=50)
        rows_per_page = serializers.IntegerField(required=False, allow_null=True)
        is_missed = serializers.BooleanField(required=False, default=False)
        
    def post(self, request):
        authorize_request('api_fetch_all_leads_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = fetch_all_leads_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)



   
# -------------------------------------admin add new lead views------------------------------------------
    
# @authentication_classes([])
# @permission_classes([])
class AddNewLeadAdmin(APIView):
    class InputSerializer(serializers.Serializer):
        name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        first_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        last_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        full_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        mobile_no = serializers.CharField(required=True)
        email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
        pipeline_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline_category_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        pipeline_stage_id = serializers.IntegerField(required=False, allow_null=True)
        stage_id = serializers.IntegerField(required=False, allow_null=True)
        stage = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        campaign_id = serializers.IntegerField(required=False, allow_null=True)
        campaign = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        lead_source_id = serializers.IntegerField(required=False, allow_null=True)
        source = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        assigned_to_id = serializers.IntegerField(required=False, allow_null=True)
        enquiry_date = serializers.DateTimeField(required=False, allow_null=True)
        priority_id = serializers.IntegerField(required=False, allow_null=True, default=None)
        course_name_id = serializers.IntegerField(required=False, allow_null=True)
        course_id = serializers.IntegerField(required=False, allow_null=True)
        course_plan_id = serializers.IntegerField(required=False, allow_null=True)
        plan_id = serializers.IntegerField(required=False, allow_null=True)
        course_timing_id = serializers.IntegerField(required=False, allow_null=True)
        timing_id = serializers.IntegerField(required=False, allow_null=True)
        location = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        city = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def get(self, request):
        authorize_request('api_add_new_lead_admin', request.user)
        """Modal open aagum podhu Dropdowns edukka"""
        result = get_add_lead_dropdowns_admin(user=request.user)
        return Response({"data": result}, status=status.HTTP_200_OK)
    
    
    def post(self, request):
        authorize_request('api_add_new_lead_admin', request.user)
        """Form Submit panni puthu lead-ah save panna"""
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = add_new_lead_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_201_CREATED)


# ----------------------------upload lead excel file view------------------------------------------

# @authentication_classes([])
# @permission_classes([])
class UploadLeadExcelAdmin(APIView):
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    class InputSerializer(serializers.Serializer):
        file = serializers.FileField(required=True)
        pipeline_id = serializers.IntegerField(required=True)
        campaign_id = serializers.IntegerField(required=True)
        lead_source_id = serializers.IntegerField(required=False, allow_null=True)

    def post(self, request):
        authorize_request('api_upload_lead_excel_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = upload_lead_excel_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)


     

# --------------------------------------fetch_pipeline_leads_admin----------------------------------

# @authentication_classes([])
# @permission_classes([])
class FetchPipelineLeadsAdmin(APIView):
    
    class InputSerializer(serializers.Serializer):
        pipeline_id = serializers.IntegerField(required=False, allow_null=True, default=1)
        lead_stage_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline_stage_id = serializers.IntegerField(required=False, allow_null=True)
        assigned_to = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        assigned_to_id = serializers.IntegerField(required=False, allow_null=True)
        source_id = serializers.IntegerField(required=False, allow_null=True)
        lead_source_id = serializers.IntegerField(required=False, allow_null=True)
        campaign_id = serializers.IntegerField(required=False, allow_null=True)
        campaign_name_id = serializers.IntegerField(required=False, allow_null=True)
        course_plan_id = serializers.IntegerField(required=False, allow_null=True)
        search = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        date_filter_type = serializers.CharField(required=False, default="all")
        from_date = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        to_date = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def post(self, request):
        authorize_request('api_fetch_pipeline_leads_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = fetch_pipeline_leads_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)


# --------------------------------------fetch_lead_details_admin----------------------------------

# @authentication_classes([])
# @permission_classes([])
class FetchLeadDetailsAdmin(APIView):
   
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)

    def post(self, request):
        authorize_request('api_fetch_lead_details_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = fetch_lead_details_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)

      
# ---------------------------get_mark_as_won_info_admin-----------------------------

# @authentication_classes([])
# @permission_classes([])
class GetMarkAsWonInfoAdmin(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)

    def post(self, request):
        authorize_request('api_get_mark_as_won_info_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = get_mark_as_won_info_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)


# --------------------------------------mark_as_won_admin----------------------------------

# @authentication_classes([])
# @permission_classes([])
class MarkAsWonAdmin(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)
        amount_paid = serializers.FloatField(required=False, default=0.0)
        is_full_payment = serializers.BooleanField(required=False, default=False)
        paid_through = serializers.CharField(required=False, allow_blank=True, default="")
        payment_mode_id = serializers.IntegerField(required=False, allow_null=True)
        due_date = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        payment_status = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        next_followup = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        summary = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def post(self, request):
        authorize_request('api_mark_as_won_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = mark_as_won_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)
    
    
# ---------------------------get_mark_as_lost_info_admin, mark_as_lost_admin--------------------

# @authentication_classes([])
# @permission_classes([])
class GetMarkAsLostInfoAdmin(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)

    def post(self, request):
        authorize_request('api_get_mark_as_lost_info_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = get_mark_as_lost_info_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)


# @authentication_classes([])
# @permission_classes([])
class MarkAsLostAdmin(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)
        main_reason_id = serializers.IntegerField(required=False, allow_null=True)
        main_reason = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        sub_reason_id = serializers.IntegerField(required=False, allow_null=True)
        sub_reason = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        detailed_reason = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        reason = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        remarks = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def post(self, request):
        authorize_request('api_mark_as_lost_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = mark_as_lost_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)
    
    
    
    

# --------------------------------------edit_lead_admin----------------------------------

# @authentication_classes([])
# @permission_classes([])
class EditLeadAdmin(APIView):
  
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)
        first_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        last_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        full_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        mobile_no = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        alt_mobile = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        email = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        enquiry_date = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        assigned_to = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        assigned_to_id = serializers.IntegerField(required=False, allow_null=True)
        course_plan = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        course_plan_id = serializers.IntegerField(required=False, allow_null=True)
        course = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        course_name_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        pipeline_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline_category_id = serializers.IntegerField(required=False, allow_null=True)
        campaign = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        campaign_id = serializers.IntegerField(required=False, allow_null=True)
        stage = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        pipeline_stage_id = serializers.IntegerField(required=False, allow_null=True)
        stage_id = serializers.IntegerField(required=False, allow_null=True)
        tag = serializers.CharField(required=False, allow_blank=True, allow_null=True)
        priority_id = serializers.IntegerField(required=False, allow_null=True)
        amount_paid = serializers.FloatField(required=False, allow_null=True)
        pending_amount = serializers.FloatField(required=False, allow_null=True)
        total_amount = serializers.FloatField(required=False, allow_null=True)

    def post(self, request):
        authorize_request('api_edit_lead_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = edit_lead_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)


# @authentication_classes([])
# @permission_classes([])
class DeleteLeadAdmin(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)

    def post(self, request):
        authorize_request('api_delete_lead_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = delete_lead_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)



# @authentication_classes([])
# @permission_classes([])
class ReassignLeadAdmin(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=False, allow_null=True)
        id = serializers.IntegerField(required=False, allow_null=True)
        new_telecaller_id = serializers.IntegerField(required=False, allow_null=True)
        telecaller_id = serializers.IntegerField(required=False, allow_null=True)
        assigned_to_id = serializers.IntegerField(required=False, allow_null=True)
        user_id = serializers.IntegerField(required=False, allow_null=True)
        to_telecaller_id = serializers.IntegerField(required=False, allow_null=True)
        to_user_id = serializers.IntegerField(required=False, allow_null=True)
        reason = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def post(self, request):
        authorize_request('api_reassign_lead_admin', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = reassign_lead_admin(user=request.user, **serializer.validated_data)
        return Response({"data": result}, status=status.HTTP_200_OK)