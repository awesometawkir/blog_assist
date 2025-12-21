from django import forms
from .models import AIConfig, MonitoringSource

class AIConfigForm(forms.ModelForm):
    class Meta:
        model = AIConfig
        fields = ['model_name', 'api_key', 'is_active']
        widgets = {
            'api_key': forms.PasswordInput(render_value=True),
        }

class MonitoringSourceForm(forms.ModelForm):
    class Meta:
        model = MonitoringSource
        fields = ['name', 'source_type', 'url_or_handle']
