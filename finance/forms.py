from django import forms
from .models import Expense, ExpenseCategory

class ExpenseCategoryForm(forms.ModelForm):
    class Meta:
        model = ExpenseCategory
        fields = ['name']
        widgets = {'name': forms.TextInput(attrs={'class':'form-control'})}

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['category','description','amount','expense_date','payment_method','receipt','notes']
        widgets = {
            'category': forms.Select(attrs={'class':'form-select'}),
            'description': forms.TextInput(attrs={'class':'form-control'}),
            'amount': forms.NumberInput(attrs={'class':'form-control','step':'0.01','min':'0'}),
            'expense_date': forms.DateInput(attrs={'class':'form-control','type':'date'}),
            'payment_method': forms.Select(attrs={'class':'form-select'}),
            'receipt': forms.ClearableFileInput(attrs={'class':'form-control'}),
            'notes': forms.Textarea(attrs={'class':'form-control','rows':2}),
        }
    def __init__(self,*args,business=None,**kwargs):
        super().__init__(*args,**kwargs)
        if business:
            self.fields['category'].queryset = ExpenseCategory.objects.filter(business=business)
        self.fields['category'].required = False
