from django import forms
from .models import MoldSet

class MoldSetForm(forms.ModelForm):
    class Meta:
        model = MoldSet
        fields = '__all__'