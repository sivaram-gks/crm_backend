from utils.date_format import format_org_date, format_org_datetime
from adm.services.permission_services import authorize_request
from django.db.models import Q
from ..models.leads import Lead
from rest_framework.views import APIView
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework import status
from ..services.lead_services import *
from rest_framework.decorators import authentication_classes, permission_classes
from ..tasks.api_log_task import *

class FetchAllLeads(APIView):
    class InputSerializer(serializers.Serializer):
        # tele_id=serializers.IntegerField(required=True)
        lead_filter_type=serializers.CharField(required=False)
        from_date = serializers.DateField(required=False)
        to_date = serializers.DateField(required=False)
        date_filter_type = serializers.CharField(required=False, default="year") 
        search = serializers.CharField(required=False, allow_blank=True, allow_null=True, default="")
        pipeline_id = serializers.IntegerField(required=False, allow_null=True, default=0)
        pipeline_stage_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        lead_source_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        course_name_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        priority_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        course_plan_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        payment_status= serializers.IntegerField(required=False, allow_null=True,default=0)
        campaign_name_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        
    def post(self,request):
        authorize_request('api_fetch_all_leads', request.user)
        serializer=self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        lead=fetch_leads(user=request.user,**serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': lead, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data":lead},status=status.HTTP_201_CREATED)
    
    



# @authentication_classes([])
# @permission_classes([])   
class UpdateCourse(APIView):
    class InputSerializer(serializers.Serializer):
        id=serializers.IntegerField(required=True)
        count=serializers.IntegerField(required=True)
        
    def post(self,request):
        authorize_request('api_update_course', request.user)
        serializer=self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead=course_count(**serializer.validated_data)
        return Response({"data":lead},status=status.HTTP_201_CREATED)        
 
class AddNewLead(APIView):   
    class InputSerializer(serializers.Serializer):
        full_name=serializers.CharField(required=False,allow_null=True,allow_blank=True)
        mobile=serializers.CharField(required=True)
        campaign_id=serializers.IntegerField(required=False)
        enquiry_date=serializers.DateField(required=False,allow_null=True)
        lead_source_id = serializers.IntegerField(required=False, allow_null=True) 
        
    def post(self,request):
        authorize_request('api_add_new_lead', request.user)
        serializer=self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead=add_new_lead(user=request.user,**serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': lead, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data":lead},status=status.HTTP_201_CREATED)      
   
   
    
class FetchPipelineLead(APIView):
    class InputSerializer(serializers.Serializer):
        from_date = serializers.DateField(required=False)
        to_date = serializers.DateField(required=False)
        date_filter_type = serializers.CharField(required=False, default="year")
        pipeline_id = serializers.IntegerField(required=False, allow_null=True, default=0)
        pipeline_stage_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        lead_source_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        course_name_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        priority_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        course_plan_id = serializers.IntegerField(required=False, allow_null=True,default=0)
        payment_status = serializers.CharField(required=False, allow_null=True,default=0)
        followup_status = serializers.CharField(required=False, allow_blank=True, allow_null=True,default=0)
        disconnect_day = serializers.IntegerField(required=False, allow_null=True, default=0)
        search=serializers.CharField(required=False, allow_blank=True, allow_null=True,default="")
    def post(self, request):
        authorize_request('api_fetch_pipeline_lead', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead = fetch_pipeline_leads(user=request.user, **serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload': serializer.validated_data,
            'response_payload': lead,
            'status_code': 202
        }
        api_history_log(log_data)
        return Response({"data": lead}, status=status.HTTP_202_ACCEPTED)








class LeadFormDetail(APIView):
    class InputSerializer(serializers.Serializer):
        # basic
        lead_id=serializers.IntegerField(required=True)
        fullname = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        mobile=serializers.CharField(required=False,allow_null=True)
        alternative_mobile=serializers.CharField(required=False,allow_null=True,allow_blank=True)
        email=serializers.EmailField(required=False,allow_null=True,allow_blank=True)
        location=serializers.CharField(required=False,allow_null=True,allow_blank=True)
        education_id=serializers.IntegerField(required=False,allow_null=True)
        education = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        passed_out_year=serializers.CharField(required=False,allow_null=True,allow_blank=True)
        experience=serializers.CharField(required=False,allow_null=True,allow_blank=True)
        
        # lead 
        enquiry_date=serializers.DateTimeField(
            required=False,
            allow_null=True,
            input_formats=["iso-8601", "%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %I:%M %p", "%d-%m-%Y %I:%M:%S %p", "%d-%m-%Y", "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %I:%M %p", "%d/%m/%Y %I:%M:%S %p", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d %I:%M %p", "%Y-%m-%d %I:%M:%S %p", "%Y-%m-%d", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d %I:%M %p", "%Y/%m/%d %I:%M:%S %p", "%Y/%m/%d", "%m/%d/%Y %I:%M %p", "%m/%d/%Y %H:%M", "%m/%d/%Y"],
        )
        current_status=serializers.CharField(required=False,allow_null=True)
        lead_source_id=serializers.IntegerField(required=False,allow_null=True)
        campaign_name_id=serializers.IntegerField(required=False,allow_null=True)
        # course_id=serializers.IntegerField(required=False,allow_null=True)
        course_plan_id=serializers.IntegerField(required=False,allow_null=True)
        course_name_id=serializers.IntegerField(required=False,allow_null=True)
        course_timing_id=serializers.IntegerField(required=False,allow_null=True)
        preferred_timing_id=serializers.IntegerField(required=False,allow_null=True)
        
        # pipeline
        pipeline_stage_id=serializers.IntegerField(required=False,allow_null=True)
        priority_id=serializers.IntegerField(required=False,allow_null=True)
        
        # payment info
        amount_paid=serializers.FloatField(required=False,allow_null=True)
        pending_amount=serializers.FloatField(required=False,allow_null=True)
        is_full_payment=serializers.BooleanField(required=False,allow_null=True)
        due_date=serializers.DateTimeField(
            required=False,
            allow_null=True,
            input_formats=["iso-8601", "%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %I:%M %p", "%d-%m-%Y %I:%M:%S %p", "%d-%m-%Y", "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %I:%M %p", "%d/%m/%Y %I:%M:%S %p", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d %I:%M %p", "%Y-%m-%d %I:%M:%S %p", "%Y-%m-%d", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d %I:%M %p", "%Y/%m/%d %I:%M:%S %p", "%Y/%m/%d", "%m/%d/%Y %I:%M %p", "%m/%d/%Y %H:%M", "%m/%d/%Y"],
        )
        payment_status_id=serializers.IntegerField(required=False,allow_null=True)
        # next_followup=serializers.DateTimeField(required=False,allow_null=True)
        notes=serializers.CharField(required=False,allow_null=True)
        lead_details_status=serializers.BooleanField(required=False,allow_null=True)
        # referal
        referal_list=serializers.JSONField(required=False)

    def post(self,request):
        authorize_request('api_lead_form_detail', request.user)
        serializer=self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead=lead_form_details(user=request.user,**serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': lead, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data":lead},status=status.HTTP_201_CREATED)  
    
    
class FetchOneLead(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id=serializers.IntegerField(required=True)
        
    def post(self,request):
        authorize_request('api_fetch_one_lead', request.user)
        serializer=self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead=fetch_one_lead(user=request.user,**serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': lead, 
            'status_code': 202
        }
        api_history_log(log_data)
        return Response({"data":lead},status=status.HTTP_202_ACCEPTED)     




     
class FetchCallHistoryApi(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id=serializers.IntegerField(required=True)
        
    def post(self,request):
        authorize_request('api_fetch_call_history_api', request.user)
        serializer=self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead=fetch_call_history(user=request.user,**serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': lead, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data":lead},status=status.HTTP_201_CREATED)     



    
class CallConnectForm(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)
        connection_status = serializers.CharField(required=True)
        call_duration = serializers.CharField(required=False)
        stage_id = serializers.CharField(required=False)
        select_tag_id = serializers.CharField(required=False,allow_null=True)
        next_followup = serializers.DateTimeField(required=False, allow_null=True)
        call_summary = serializers.CharField(required=False,allow_blank=True)
        upload_record = serializers.FileField(required=False)

    def post(self, request):
        authorize_request('api_call_connect_form', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = call_connect_api(user=request.user, **serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': result, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data": result}, status=status.HTTP_201_CREATED)




class UploadCallRecordingView(APIView):
    class InputSerializer(serializers.Serializer):
        call_id = serializers.IntegerField(required=True)
        upload_record = serializers.FileField(required=True)
        call_notes = serializers.CharField(required=False, allow_blank=True)

    def post(self, request):
        authorize_request('api_upload_call_recording', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = upload_call_recording_service(user=request.user, **serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload': {'call_id': serializer.validated_data.get('call_id')},
            'response_payload': result,
            'status_code': 200
        }
        api_history_log(log_data)
        return Response({"data": result}, status=status.HTTP_200_OK)


class DeleteCallRecordingView(APIView):
    class InputSerializer(serializers.Serializer):
        call_id = serializers.IntegerField(required=True)

    def post(self, request):
        authorize_request('api_delete_call_recording', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = delete_call_recording_service(user=request.user, **serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload': serializer.validated_data,
            'response_payload': result,
            'status_code': 200
        }
        api_history_log(log_data)
        return Response({"data": result}, status=status.HTTP_200_OK)


class CallDisconnectSelectTag(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)  
    def post(self, request):
        authorize_request('api_call_disconnect_select_tag', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = call_disconnect_select_api(user=request.user, **serializer.validated_data) 
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': result, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data": result}, status=status.HTTP_201_CREATED)

class CallDisconnectForm(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)      
        stage_id = serializers.IntegerField(required=False, allow_null=True)
        pipeline_stage_id = serializers.IntegerField(required=False, allow_null=True)
        select_tag_id = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        reason_id = serializers.IntegerField(required=False, allow_null=True)
        reason = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        next_followup = serializers.DateTimeField(required=False, allow_null=True)
        retry_notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        other_reason = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        connection_status = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def post(self, request):
        authorize_request('api_call_disconnect_form', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = call_disconnect_api(user=request.user, **serializer.validated_data) 
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': result, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data": result}, status=status.HTTP_201_CREATED)
 
 
 

class FetchOneLossLeadDetail(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)    
    def post(self,request):
        authorize_request('api_fetch_one_loss_lead_detail', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = fetch_one_loss_detail(user=request.user, **serializer.validated_data)  
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': {}, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data": result}, status=status.HTTP_201_CREATED)
     
     

class LossLeadUpdateApi(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)    
        pipeline_stage_id = serializers.IntegerField(required=False, default=4)
        priority_id = serializers.IntegerField(required=False, allow_null=True)
        enquiry_date = serializers.DateTimeField(required=False, allow_null=True)
        follow_up_days = serializers.CharField(required=False, allow_null=True, allow_blank=True, default="0")
        main_reason_id = serializers.IntegerField(required=False, allow_null=True)
        loss_reason = serializers.CharField(required=False, allow_blank=True, allow_null=True, default="")
        
    def post(self,request):
        authorize_request('api_loss_lead_update_api', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = loss_detail_update(user=request.user, **serializer.validated_data)  
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': result, 
            'status_code': 201
        }
        api_history_log(log_data)
        return Response({"data": result}, status=status.HTTP_201_CREATED)



class FetchOneWonLeadDetail(APIView):
    class InputSerializer(serializers.Serializer):
        lead_id = serializers.IntegerField(required=True)    
    def post(self,request):
        authorize_request('api_fetch_one_won_lead_detail', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = fetch_one_won_detail(user=request.user, **serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': result, 
            'status_code': 201
        }
        api_history_log(log_data)  
        return Response({"data": result}, status=status.HTTP_201_CREATED)

class WonLeadUpdateApi(APIView):
    class InputSerilaizers(serializers.Serializer):
        lead_id=serializers.IntegerField(required=True)
        pipeline_stage_id=serializers.IntegerField(required=True)
        priority_id=serializers.IntegerField(required=False, allow_null=True)
        paid_amount=serializers.FloatField(required=False, default=0)
        pending_amount=serializers.FloatField(required=False, default=0)
        due_date=serializers.DateField(required=False, allow_null=True)
        next_followup=serializers.DateTimeField(required=False, allow_null=True)
        notes=serializers.CharField(required=False, allow_null=True, allow_blank=True)
        payment_status=serializers.CharField(required=False, allow_null=True, allow_blank=True)
        pipeline_stage=serializers.CharField(required=False, allow_null=True, allow_blank=True)
        
    def post(self,request):
        authorize_request('api_won_lead_update_api', request.user)
        serializer=self.InputSerilaizers(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment=won_detail_update(request.user,**serializer.validated_data)
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload':  serializer.validated_data, 
            'response_payload': payment, 
            'status_code': 202
        }
        api_history_log(log_data)
        return Response({"data":payment},status=status.HTTP_202_ACCEPTED)


class LookupLeadNumberView(APIView):
    class InputSerializer(serializers.Serializer):
        mobile = serializers.CharField(required=True)

    def post(self, request):
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        raw_m = serializer.validated_data["mobile"]
        clean_m = "".join(filter(str.isdigit, str(raw_m)))
        last_10 = clean_m[-10:] if len(clean_m) >= 10 else clean_m

        if not last_10 or len(last_10) < 10:
            return Response({"data": {"found": False, "message": "Enter at least 10 digits"}}, status=status.HTTP_200_OK)

        q_filter = Q(mobile_no__endswith=last_10) | Q(alternative_mobile__endswith=last_10)
        lead_qs = Lead.objects.filter(q_filter).select_related(
            "pipeline", "pipeline_stage", "assigned_to", "campaign", "lead_source"
        )
        user_org = getattr(request.user, "organization", None) if request.user and request.user.is_authenticated else None
        if user_org:
            lead_qs = lead_qs.filter(organization=user_org)

        lead = lead_qs.first()
        if not lead:
            return Response({"data": {"found": False, "message": "No lead found with this number"}}, status=status.HTTP_200_OK)

        assigned_user = lead.assigned_to
        assigned_name = f"{getattr(assigned_user, 'first_name', '')} {getattr(assigned_user, 'last_name', '')}".strip() or getattr(assigned_user, 'username', 'Unknown') if assigned_user else "Unassigned"
        assigned_role = getattr(assigned_user, 'user_type', '') or ("Admin" if getattr(assigned_user, 'is_superuser', False) else "Telecaller") if assigned_user else ""
        pipeline_name = str(getattr(lead.pipeline, 'category_name', None) or getattr(lead.pipeline, 'display_name', None) or (getattr(lead.pipeline_stage.pipeline_category, 'category_name', None) if lead.pipeline_stage and getattr(lead.pipeline_stage, 'pipeline_category', None) else None) or "Default Pipeline")
        stage_name = getattr(lead.pipeline_stage, 'name', "New Lead")
        campaign_name = getattr(lead.campaign, 'name', "General")
        lead_source_name = getattr(lead.lead_source, 'name', "-")

        is_assigned_to_me = bool(request.user and request.user.is_authenticated and lead.assigned_to_id == request.user.id)
        pipeline_id = getattr(lead, 'pipeline_id', None) or (getattr(lead.pipeline_stage, 'pipeline_category_id', None) if lead.pipeline_stage else None)
        c_name = getattr(lead.course_name, "course_name", getattr(lead.course_name, "coursename", "")) if lead.course_name else ""
        c_plan = getattr(lead.course_plan, "course_plan", getattr(lead.course_plan, "courseplan", "")) if lead.course_plan else ""

        data = {
            "found": True,
            "lead": {
                "id": lead.id,
                "full_name": lead.full_name or "N/A",
                "mobile_no": lead.mobile_no or "-",
                "alternative_mobile": lead.alternative_mobile or "-",
                "email": lead.email or "-",
                "pipeline_id": pipeline_id,
                "pipeline_name": pipeline_name,
                "stage_id": getattr(lead, 'pipeline_stage_id', None),
                "stage": stage_name,
                "stage_name": stage_name,
                "stage_color": getattr(lead.pipeline_stage, 'stage_color', '') if lead.pipeline_stage else '',
                "assigned_to": assigned_name,
                "assigned_role": assigned_role,
                "campaign_name": campaign_name,
                "source": lead_source_name,
                "lead_source": lead_source_name,
                "tag": getattr(lead.priority, 'name', '-') if lead.priority else '-',
                "course_plan": c_plan or "-",
                "course_name": c_name or "-",
                "enquiry_date": format_org_date(lead.enquiry_date) if lead.enquiry_date else "-",
                "is_assigned_to_me": is_assigned_to_me,
            }
        }
        return Response({"data": data}, status=status.HTTP_200_OK)

class GetSelectedOption(APIView):
    class InputSerializer(serializers.Serializer):
        dropdown_category = serializers.CharField(required=True)
        filter_id = serializers.CharField(required=False, allow_null=True, allow_blank=True)
        course_name_id = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def post(self, request):
        authorize_request('api_get_selected_option', request.user)
        serializer = self.InputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            from adm.services.query_services import get_selected_options_service
            lead = get_selected_options_service(user=request.user, **serializer.validated_data)
        except Exception:
            lead = {}
        log_data = {
            'user_id': request.user.id if request.user.id else None,
            'api_name': request.path,
            'method': request.method,
            'request_payload': serializer.validated_data,
            'response_payload': lead,
            'status_code': 202
        }
        api_history_log(log_data)
        return Response({"data": lead}, status=status.HTTP_202_ACCEPTED)