from django import forms
from .models import Business, BusinessSetting


class BusinessForm(forms.ModelForm):
    class Meta:
        model = Business
        fields = ['name', 'logo', 'address', 'phone', 'email', 'currency', 'timezone', 'date_format',
                  'receipt_header', 'receipt_footer', 'tax_enabled', 'tax_rate', 'tax_name', 'low_stock_threshold_default']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'logo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'currency': forms.TextInput(attrs={'class': 'form-control'}),
            'timezone': forms.TextInput(attrs={'class': 'form-control'}),
            'date_format': forms.TextInput(attrs={'class': 'form-control'}),
            'receipt_header': forms.TextInput(attrs={'class': 'form-control'}),
            'receipt_footer': forms.TextInput(attrs={'class': 'form-control'}),
            'tax_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'tax_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'tax_name': forms.TextInput(attrs={'class': 'form-control'}),
            'low_stock_threshold_default': forms.NumberInput(attrs={'class': 'form-control'}),
        }


class BusinessSettingForm(forms.ModelForm):
    class Meta:
        model = BusinessSetting
        fields = ['allow_negative_stock', 'receipt_show_logo', 'notification_low_stock', 'notification_out_of_stock',
                  'notification_unpaid', 'notification_expense_spike']
        widgets = {f: forms.CheckboxInput(attrs={'class': 'form-check-input'}) for f in fields}
