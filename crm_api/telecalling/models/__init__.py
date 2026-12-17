from .call_details import CallDetails
from .courses import Course, CoursePlan, CourseName, CourseTiming, CourseDuration
from .disconnectdetails import DisconnectedDetails, DisconnectStage
from .leads import *
from .paymentinfo import PaymentInfo, PaymentFollowUp, PaymentHistory
from .follow_up import FollowUp
from .user_settings import UserSettings,UserSecurity
from .notification import Notification, MissedFollowUpHistory
from .lose_lead import LossLeadDetail
from .loss_reason import LossReason
from .api_log import ApiLog
from .delete_base_model import SafeDeleteModel
from .deleted_data_log import DeletedDataLog
from .daily_report_history import DailyReport
from .lead_backup import LeadBackup
