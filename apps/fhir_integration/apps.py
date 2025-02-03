from django.apps import AppConfig


class FhirIntegrationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.fhir_integration'
    verbose_name = 'FHIR Integration'
