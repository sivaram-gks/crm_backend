from adm.models import User

from ..models.disconnectdetails import DisconnectStage

from ..models.courses import CourseName 

from ..models.courses import CoursePlan

from ..models.courses import Course

from ..models.leads import FilterPipeline

from ..models.notification import Notification 

import zoneinfo

from rest_framework.exceptions import APIException

from django.utils import timezone

from datetime import datetime, timedelta, date

from adm.services.query_services import exec_raw_sql
from adm.services.performance_services import fetch_performance_overview_admin

from channels.layers import get_channel_layer

from asgiref.sync import async_to_sync

from ..models.follow_up import FollowUp

from django.db.models import Q







def normalize_date_range(filter_type, from_date=None, to_date=None):

    try:

        import zoneinfo

        ist = zoneinfo.ZoneInfo('Asia/Kolkata')

        today = datetime.now(ist).date()

    except Exception:

        today = datetime.now().date()



    ft = str(filter_type or "").lower().strip()



    if ft in ["today", "daily"]:

        return today, today

    elif ft == "yesterday":

        y = today - timedelta(days=1)

        return y, y

    elif ft == "tomorrow":

        y = today + timedelta(days=1)

        return y, y

    elif ft in ["last_7_days", "last 7 days", "weekly", "week", "7_days"]:

        return today - timedelta(days=7), today

    elif ft in ["last_30_days", "last 30 days", "30_days"]:

        return today - timedelta(days=30), today

    elif ft in ["this_month", "this month", "monthly", "month"]:

        return today.replace(day=1), today

    elif ft in ["last_year", "last year", "previous_year"]:

        return today.replace(year=today.year - 1, month=1, day=1), today.replace(year=today.year - 1, month=12, day=31)

    elif ft in ["year", "yearly", "this_year", "this year"]:

        return today.replace(month=1, day=1), today

    elif ft in ["all", "all_time", "overall"]:

        return date(1970, 1, 1), today

    elif ft == "custom" and from_date and str(from_date) != "None":

        try:

            fd = datetime.strptime(str(from_date), "%Y-%m-%d").date() if isinstance(from_date, str) else from_date

            td = datetime.strptime(str(to_date), "%Y-%m-%d").date() if isinstance(to_date, str) else (to_date or today)

            return fd, td

        except Exception:

            return date(1970, 1, 1), today

    else:

        return date(1970, 1, 1), today





def dashboard_top_tile(user,**data):

    try:

        id=user.id

        filter_type = data.get("filter_type", "monthly")

        from_d, to_d = normalize_date_range(filter_type, data.get("from_date"), data.get("to_date"))



        params = {

            "id": id,

            "telecaller_id": id,

            "organization_id": getattr(user, 'organization_id', 0) or 0,

            "from_date": str(from_d),

            "to_date": str(to_d),

            "filter_type": str(filter_type),

            "pipeline_id": data.get("pipeline_id") or 0

        }

        pay=exec_raw_sql("D_FETCH_DASHBOARD_TOP_TILES",params)

        return pay

        

    except Exception as e:

        raise APIException(e)

    

    

def fetch_pipeline_funnel(user,**data):

    try:

        id = user.id

        filter_type = data.get("filter_type", "year")

        from_d, to_d = normalize_date_range(filter_type, data.get("from_date"), data.get("to_date"))



        params = {

            "id": id,

            "telecaller_id": id,

            "organization_id": getattr(user, 'organization_id', 0) or 0,

            "from_date": str(from_d),

            "to_date": str(to_d),

            "filter_type": str(filter_type),

            "pipeline_id": data.get("pipeline_id") or 0

        }



        result = exec_raw_sql("D_FETCH_PIPELINE_FUNNEL", params)

        return {"funnel": result}



    except Exception as e:

        raise APIException(e)

    

    

def fetch_dashboard_analytics(user,**data):

    try:

        id=user.id

        filter_type = data.get("filter_type", "month")

        from_d, to_d = normalize_date_range(filter_type, data.get("from_date"), data.get("to_date"))



        params = {

            "id": id,

            "telecaller_id": id,

            "organization_id": getattr(user, 'organization_id', 0) or 0,

            "from_date": str(from_d),

            "to_date": str(to_d),

            "pipeline_id": data.get("pipeline_id") or 0

        }



        performance   = exec_raw_sql("D_FETCH_TELECALLER_PERFORMANCE", params)

        perf_obj = performance[0] if performance else {}
        if perf_obj:
            try:
                ov = fetch_performance_overview_admin(
                    {
                        "telecaller_id": id,
                        "date_filter_type": filter_type or "monthly",
                        "from_date": str(from_d) if from_d else None,
                        "to_date": str(to_d) if to_d else None,
                    },
                    user=user,
                )
                ov_list = ov.get("performance_list") or []
                if ov_list:
                    perf_obj["performance_score"] = ov_list[0].get("performance_score", perf_obj.get("performance_score", 0))
            except Exception:
                pass

        enrollment    = exec_raw_sql("D_FETCH_ENROLLMENT_BY_COURSE_TELE", params)

        loss_analysis = exec_raw_sql("D_FETCH_LOSS_ANALYSIS_TELE", params)

        return {

            "performance": perf_obj,

            "enrollment":enrollment if enrollment else {},

            "loss_analysis": {

                "total_lost": sum(l["total_lost"] for l in loss_analysis) if loss_analysis else 0,

                "reasons": [

                    {

                        "label": l["reason"],

                        "value": l["total_lost"],

                        "percentage": l["percentage"]

                    }

                    for l in (loss_analysis or [])

                ]

            }

        }

    except Exception as e:

        raise APIException(e)

    

    



def get_date_filter_label(filter_type, from_date=None, to_date=None):

    """Get human-readable date filter label"""

    today = datetime.now().date()

    

    if filter_type == "today":

        return f"Today ({today.strftime('%b %d, %Y')})"

    elif filter_type == "yesterday":

        yesterday = today - timedelta(days=1)

        return f"Yesterday ({yesterday.strftime('%b %d, %Y')})"

    elif filter_type == "tomorrow":

        tomorrow = today + timedelta(days=1)

        return f"Tomorrow ({tomorrow.strftime('%b %d, %Y')})"

    elif filter_type == "weekly":

        if from_date:

            return f"Last 7 Days ({from_date.strftime('%b %d')} - {today.strftime('%b %d, %Y')})"

        return f"Last 7 Days"

    elif filter_type == "monthly":

        if from_date:

            return f"Month of {from_date.strftime('%B %Y')}"

        return f"This Month"

    elif filter_type in ["last_year", "last year"]:

        if from_date:

            return f"Year {from_date.strftime('%Y')}"

        return f"Last Year ({today.year - 1})"

    elif filter_type in ["year", "this_year", "this year"]:

        if from_date:

            return f"Year {from_date.strftime('%Y')}"

        return f"This Year ({today.year})"

    elif filter_type in ["all", "all_time", "overall"]:



        return "All Time"



    elif filter_type == "custom":

        if from_date and to_date:

            return f"{from_date.strftime('%b %d, %Y')} - {to_date.strftime('%b %d, %Y')}"

        return f"Custom Range"

    else:

        return "Yearly"

  

def get_user_details(user):

    """

    Safely get user details without causing serialization errors

    """

    try:

        # Get user name from the user object

        user_name = str(user)


        

        # Try to get user object from database

        try:

            user_obj = User.objects.get(id=user.id)

            

            # Get user name - try different field names

            if hasattr(user_obj, 'first_name') and user_obj.first_name:

                user_name = user_obj.first_name

                # if hasattr(user_obj, 'last_name') and user_obj.last_name:

                #     user_name = f"{user_name} {user_obj.last_name}"

            elif hasattr(user_obj, 'name') and user_obj.name:

                user_name = user_obj.name

            elif hasattr(user_obj, 'username') and user_obj.username:

                user_name = user_obj.username

            

            # Get user role - Check user_roles relationship first

            user_role = "Telecaller"

            

            if hasattr(user_obj, 'user_roles') and user_obj.user_roles.exists():

                first_ur = user_obj.user_roles.select_related('role').first()

                if first_ur and first_ur.role:

                    user_role = first_ur.role.display_value or first_ur.role.name

            elif hasattr(user_obj, 'role') and user_obj.role:

                role_value = user_obj.role

                if isinstance(role_value, str):

                    user_role = role_value

                elif hasattr(role_value, 'name'):

                    user_role = role_value.name

                else:

                    user_role = str(role_value)

            

            # If still "Telecaller", try other fields

            if user_role == "Telecaller" or user_role == "":

                if hasattr(user_obj, 'user_type') and user_obj.user_type:

                    user_role = str(user_obj.user_type)

                elif hasattr(user_obj, 'designation') and user_obj.designation:

                    user_role = str(user_obj.designation)

                elif hasattr(user_obj, 'role_name') and user_obj.role_name:

                    user_role = str(user_obj.role_name)

                

        except User.DoesNotExist:

            pass

        except Exception as e:

            pass

        

        return {

            "name": user_name,

            "role": user_role

        }

        

    except Exception as e:

        # Fallback for any other error

        return {

            "name": str(user),

            "role": "Telecaller"

        }



def get_dashboard_pdf_data(user, **data):

    """

    Main function to get all dashboard data for PDF creation

    Returns only the data, not the PDF file

    """

    try:

        filter_type = data.get("filter_type", "year")

        from_date = data.get("from_date")

        to_date = data.get("to_date")

        

        # Get user details safely

        user_details = get_user_details(user)


        # Fetch all dashboard data

        stats_cards = dashboard_top_tile(user, **data)

        pipeline_data = fetch_pipeline_funnel(user, **data)

        analytics_data = fetch_dashboard_analytics(user, **data)

        # course_data = fetch_course_availability(user, **data)

        

        # Get date filter label

        date_filter_label = get_date_filter_label(filter_type, from_date, to_date)

        

        # Prepare complete dashboard response - Match your exact required format

        dashboard_response = {

            "data": {

                "generated_for": user_details["name"],

                "role": user_details["role"],

                "date_filter_label": date_filter_label,

                "stats_cards": stats_cards,

                # "course_availability": course_data,

                "pipeline": pipeline_data,

                "performance": analytics_data.get("performance", {}),

                "enrollment_by_courses": analytics_data.get("enrollment", {}),

                "loss_analysis": analytics_data.get("loss_analysis", {})

            }

        }

        

        return dashboard_response

        

    except Exception as e:

        raise APIException(f"Failed to get dashboard data: {str(e)}")

    

def add_course_details(user,**data):

    try:



        

        c_name = CourseName.objects.filter(id=data.get("course_name_id")).first()

        c_paln = CoursePlan.objects.filter(id=data.get("course_plan_id")).first()

        course_plan = str(c_paln.course_plan) if (c_paln and c_paln.course_plan) else ""

        course_name = str(c_name.course_name) if (c_name and c_name.course_name) else ""



        initialname = ''.join(

            word[0].upper()

            for word in course_name.split()

        )

        initialplan = ''.join(

            word[0].upper()

            for word in course_plan.split()

        )



        existing_count = Course.objects.filter(

            course_name=c_name,

            course_plan=c_paln

        ).count()



        batch_code = f"{initialplan}-{initialname}-B{existing_count + 1}"



        

        course=Course.objects.create(

            course_name_id=data.get("course_name_id"),

            course_plan_id=data.get("course_plan_id"),

            course_time_id=data.get("course_time_id"),

            course_fees=data.get("fees"),

            batch=batch_code,

            starting_date=data.get("start_date"),

            closing_date=data.get("closing_date"),

            total_seats=data.get("total_seat"),

            created_by="admin"

        )

        

        

        return {

            "detail": "Course created successfully",

            "status_code": 201,

            "data": {

                "id": course.id,

                "batch": course.batch,

                "course_name": course_name

            }

        }      

    except Exception as e:

        raise APIException(e)    

    





def add_course(**data):

    try:

        DisconnectStage.objects.create(

            name=data.get("name"),

            display_value=data.get("display_value"),

            is_active=True,

            created_by="admin"

        )

        # pass

        return f"created {data.get('name')} sucessfull"

    except Exception as e:

        raise APIException(str(e))

    

   

    

def mark_notification_read(user, **data):

    try:

        notification_id = data.get("notification_id")



        is_admin = bool(getattr(user, 'is_superuser', False) or (hasattr(user, 'user_roles') and user.user_roles.filter(role__name__in=['admin', 'org admin', 'superadmin']).exists()))



        if is_admin:

            notif_filter = Q(id=notification_id)

            if getattr(user, 'organization_id', None) and not getattr(user, 'is_superuser', False):

                notif_filter &= (Q(organization_id=user.organization_id) | Q(lead__organization_id=user.organization_id) | Q(organization_id__isnull=True))

            notification = Notification.objects.filter(notif_filter).first()

        else:

            notification = Notification.objects.filter(

                id=notification_id,

                user_id=user.id

            ).first()



        if not notification:

            raise APIException("Notification not found")



        # Notification read

        notification.is_read = True

        notification.updated_at = timezone.now()

        notification.updated_by = user.username

        notification.save()



        # -----------------------------------

        # FollowUp / Payment notification update

        # -----------------------------------

        if notification.follow_up_id:

            followup_filter = Q(follow_up_id=notification.follow_up_id)

            if not is_admin:

                followup_filter &= Q(user_id=user.id)

            Notification.objects.filter(followup_filter).update(

                is_read=True,

                updated_at=timezone.now(),

                updated_by=user.username

            )



        if notification.payment_id:

            payment_filter = Q(payment_id=notification.payment_id)

            if not is_admin:

                payment_filter &= Q(user_id=user.id)

            Notification.objects.filter(payment_filter).update(

                is_read=True,

                updated_at=timezone.now(),

                updated_by=user.username

            )



        # Broadcast refresh to BOTH notification and reminder WebSocket channels

        try:

            channel_layer = get_channel_layer()

            if channel_layer:

                async_to_sync(channel_layer.group_send)(

                    f"notif_user_{user.id}",

                    {

                        "type": "refresh_notifications",

                        "user_id": user.id,

                    }

                )



                async_to_sync(channel_layer.group_send)(

                    f"reminder_user_{user.id}",

                    {

                        "type": "refresh_remainder",

                        "user_id": user.id,

                    }

                )



                # If admin marked a notification belonging to another user, also refresh for that user

                if notification.user_id and notification.user_id != user.id:

                    async_to_sync(channel_layer.group_send)(

                        f"notif_user_{notification.user_id}",

                        {

                            "type": "refresh_notifications",

                            "user_id": notification.user_id,

                        }

                    )

                    async_to_sync(channel_layer.group_send)(

                        f"reminder_user_{notification.user_id}",

                        {

                            "type": "refresh_remainder",

                            "user_id": notification.user_id,

                        }

                    )

        except Exception as ws_err:

            pass



        return {"success": True, "id": notification.id}



    except APIException:

        raise

    except Exception as e:

        raise APIException(str(e))





def get_group_name(notif_type, user_id):

    reminder_types = ["followup_reminder", "missed_followup", "reminder"]

    

    if notif_type in reminder_types:

        return f"reminder_user_{user_id}"

    return f"notif_user_{user_id}"