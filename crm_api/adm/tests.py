from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase

from adm.views.settings_pipeline_views import UpdatePipelineStagesView
from adm.services.settings_pipeline_service import (
    _fallback_stage_sub_type,
    _sync_stage_reasons,
)


class PipelineStageInputSerializerTests(SimpleTestCase):
    def test_accepts_temporary_stage_and_reason_ids(self):
        serializer = UpdatePipelineStagesView.InputSerializer(
            data={
                "pipeline_id": 1,
                "stages": [
                    {
                        "id": "temp_stage_1",
                        "name": "Follow Up",
                        "stage_color": "#3B82F6",
                        "sub_type": "reason",
                        "reasons": [
                            {"id": "temp_reason_1", "name": "Call Back Later"},
                            {"id": 5, "name": "Switched Off"},
                        ],
                    },
                    {
                        "id": "temp_stage_2",
                        "name": "Custom Stage",
                        "color": "#3B82F6",
                        "tags": [{"name": "Hot", "color": "#EF4444"}],
                    },
                ],
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(
            serializer.validated_data["stages"][0]["reasons"][0]["id"],
            "temp_reason_1",
        )
        self.assertEqual(
            serializer.validated_data["stages"][1]["tags"][0]["name"],
            "Hot",
        )


class PipelineStageServiceTests(SimpleTestCase):
    def test_legacy_sub_type_fallbacks(self):
        self.assertEqual(_fallback_stage_sub_type("New Lead"), "none")
        self.assertEqual(_fallback_stage_sub_type("Loss Request"), "reason")
        self.assertEqual(_fallback_stage_sub_type("Custom Stage"), "tag")
        self.assertEqual(_fallback_stage_sub_type("Won", "closed_won"), "none")

    @patch("adm.services.settings_pipeline_service.LossReason")
    def test_sync_creates_temporary_reason_and_deactivates_removed_reasons(
        self,
        loss_reason_model,
    ):
        stage = SimpleNamespace(organization=object())
        pipeline = object()
        reason = MagicMock(id=42)
        loss_reason_model.return_value = reason

        _sync_stage_reasons(
            stage,
            pipeline,
            [{"id": "temp_reason_1", "name": "Call Back Later"}],
            user=SimpleNamespace(username="admin"),
        )

        loss_reason_model.assert_called_once_with(
            pipeline=pipeline,
            pipeline_stage=stage,
            organization=stage.organization,
            name="Call Back Later",
            is_active=True,
            created_by="admin",
        )
        reason.save.assert_called_once_with()
        loss_reason_model.objects.filter.assert_called_once_with(
            pipeline_stage=stage,
            is_active=True,
        )
        loss_reason_model.objects.filter.return_value.exclude.assert_called_once_with(
            id__in=[42]
        )
        loss_reason_model.objects.filter.return_value.exclude.return_value.update.assert_called_once_with(
            is_active=False
        )
