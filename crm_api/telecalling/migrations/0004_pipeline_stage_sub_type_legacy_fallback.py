from django.db import migrations, models


def make_existing_stage_types_legacy(apps, schema_editor):
    PipelineStage = apps.get_model("telecalling", "PipelineStage")
    PipelineStage.objects.filter(sub_type="none").update(sub_type=None)


def restore_none_stage_types(apps, schema_editor):
    PipelineStage = apps.get_model("telecalling", "PipelineStage")
    PipelineStage.objects.filter(sub_type__isnull=True).update(sub_type="none")


class Migration(migrations.Migration):

    dependencies = [
        ("telecalling", "0003_lossreason_pipeline_stage_pipelinestage_sub_type_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="pipelinestage",
            name="sub_type",
            field=models.CharField(
                blank=True,
                choices=[("tag", "Tag"), ("reason", "Reason"), ("none", "None")],
                default="none",
                max_length=20,
                null=True,
            ),
        ),
        migrations.RunPython(
            make_existing_stage_types_legacy,
            restore_none_stage_types,
        ),
    ]
