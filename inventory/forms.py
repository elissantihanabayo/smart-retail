from django import forms
from .models import StockAdjustment
from catalog.models import Product

class StockAdjustmentForm(forms.ModelForm):
    class Meta:
        model = StockAdjustment
        fields = ['product','reason','quantity_change','note']
        widgets = {
            'product': forms.Select(attrs={'class':'form-select'}),
            'reason': forms.Select(attrs={'class':'form-select'}),
            'quantity_change': forms.NumberInput(attrs={'class':'form-control','placeholder':'Use negative for loss/damage'}),
            'note': forms.Textarea(attrs={'class':'form-control','rows':2}),
        }
    def __init__(self,*args,business=None,**kwargs):
        super().__init__(*args,**kwargs)
        if business:
            self.fields['product'].queryset = Product.objects.filter(business=business, status='active')
