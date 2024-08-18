import json
from django import forms
from .models import MoldSet

class MoldSetForm(forms.ModelForm):
    class Meta:
        model = MoldSet
        fields = ['name', 'code', 'warning_threshold', 'person_in_charge', 'location']

    partitions = forms.CharField(widget=forms.HiddenInput(), required=False)  # 用于存储分区JSON数据

    def clean_partitions(self):
        partitions = self.cleaned_data['partitions']
        if partitions:
            return json.loads(partitions)
        return {}