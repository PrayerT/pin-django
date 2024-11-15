from django import forms

class ShelfSetupForm(forms.Form):
    rows = forms.IntegerField(min_value=1, label="排数")
    rows_per_line = forms.IntegerField(min_value=1, label="每排行数")
    cols_per_line = forms.IntegerField(min_value=1, label="每排列数")
