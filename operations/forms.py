from django import forms
from .models import Purchase, PurchasePayment, Sale, SalePayment, SaleReturn
from catalog.models import Supplier, Customer, Product


class PurchaseForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ['supplier','purchase_date','status','discount_amount','additional_costs','notes']
        widgets = {
            'supplier': forms.Select(attrs={'class':'form-select'}),
            'purchase_date': forms.DateInput(attrs={'class':'form-control','type':'date'}),
            'status': forms.Select(attrs={'class':'form-select'}),
            'discount_amount': forms.NumberInput(attrs={'class':'form-control','step':'0.01','min':'0'}),
            'additional_costs': forms.NumberInput(attrs={'class':'form-control','step':'0.01','min':'0'}),
            'notes': forms.Textarea(attrs={'class':'form-control','rows':2}),
        }
    def __init__(self,*args,business=None,**kwargs):
        super().__init__(*args,**kwargs)
        if business:
            self.fields['supplier'].queryset = Supplier.objects.filter(business=business)


class PurchasePaymentForm(forms.ModelForm):
    class Meta:
        model = PurchasePayment
        fields = ['amount','payment_date','method','reference','note']
        widgets = {
            'amount': forms.NumberInput(attrs={'class':'form-control','step':'0.01','min':'0.01'}),
            'payment_date': forms.DateInput(attrs={'class':'form-control','type':'date'}),
            'method': forms.Select(attrs={'class':'form-select'}),
            'reference': forms.TextInput(attrs={'class':'form-control'}),
            'note': forms.Textarea(attrs={'class':'form-control','rows':2}),
        }


class SalePaymentForm(forms.ModelForm):
    class Meta:
        model = SalePayment
        fields = ['amount','method','reference','note','customer']
        widgets = {
            'amount': forms.NumberInput(attrs={'class':'form-control','step':'0.01','min':'0'}),
            'method': forms.Select(attrs={'class':'form-select'}),
            'reference': forms.TextInput(attrs={'class':'form-control'}),
            'note': forms.Textarea(attrs={'class':'form-control','rows':2}),
            'customer': forms.Select(attrs={'class':'form-select'}),
        }
    def __init__(self,*args,business=None,**kwargs):
        super().__init__(*args,**kwargs)
        if business:
            self.fields['customer'].queryset = Customer.objects.filter(business=business)
        self.fields['customer'].required = False


class SaleReturnForm(forms.ModelForm):
    class Meta:
        model = SaleReturn
        fields = ['reason','refund_amount']
        widgets = {
            'reason': forms.Textarea(attrs={'class':'form-control','rows':2}),
            'refund_amount': forms.NumberInput(attrs={'class':'form-control','step':'0.01','min':'0'}),
        }
