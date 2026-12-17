from django.db import models


class LeadBackup(models.Model):
    organization = models.ForeignKey(
        "adm.Organization", on_delete=models.CASCADE, null=True, blank=True
    )
    original_lead_id = models.BigIntegerField()
    mobile_no = models.CharField(max_length=20)
    full_name = models.CharField(max_length=255, null=True, blank=True)
    snapshot = models.JSONField(default=dict)
    archived_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "telecalling_lead_backup"
        ordering = ["-archived_at"]
        indexes = [
            models.Index(fields=["organization", "mobile_no"]),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.mobile_no})"
